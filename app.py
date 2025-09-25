#!/usr/bin/env python3
"""
County Health Data API
Created with assistance from generative AI

This API provides county health data based on ZIP codes and measure names.
"""

import sqlite3
import json
import os
from flask import Flask, request, jsonify

app = Flask(__name__)

# Valid measure names as specified in the requirements
VALID_MEASURES = {
    'Violent crime rate',
    'Unemployment', 
    'Children in poverty',
    'Diabetic screening',
    'Mammography screening',
    'Preventable hospital stays',
    'Uninsured',
    'Sexually transmitted infections',
    'Physical inactivity',
    'Adult obesity',
    'Premature Death',
    'Daily fine particulate matter'
}

def get_db_connection():
    """Get database connection"""
    db_path = os.path.join(os.path.dirname(__file__), 'data.db')
    if not os.path.exists(db_path):
        raise FileNotFoundError("Database file not found")
    return sqlite3.connect(db_path)

def sanitize_input(value):
    """Sanitize input to prevent SQL injection"""
    if value is None:
        return None
    # Convert to string and strip whitespace
    value = str(value).strip()
    # Remove any potential SQL injection characters
    dangerous_chars = ["'", '"', ';', '--', '/*', '*/', 'xp_', 'sp_']
    for char in dangerous_chars:
        if char in value:
            raise ValueError(f"Invalid character sequence: {char}")
    return value

@app.route('/county_data', methods=['POST'])
def county_data():
    """
    Get county health data based on ZIP code and measure name
    
    Expected JSON payload:
    {
        "zip": "02138",
        "measure_name": "Adult obesity",
        "coffee": "teapot"  # optional - returns 418 if present
    }
    """
    try:
        # Check content type
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 400
        
        try:
            data = request.get_json()
            if data is None:
                return jsonify({"error": "Invalid JSON"}), 400
        except Exception:
            return jsonify({"error": "Invalid JSON"}), 400
        
        # Check for coffee=teapot (HTTP 418 I'm a teapot)
        if data.get('coffee') == 'teapot':
            return jsonify({"error": "I'm a teapot"}), 418
        
        # Validate required fields
        zip_code = data.get('zip')
        measure_name = data.get('measure_name')
        
        if not zip_code or not measure_name:
            return jsonify({"error": "Both 'zip' and 'measure_name' are required"}), 400
        
        # Sanitize inputs
        try:
            zip_code = sanitize_input(zip_code)
            measure_name = sanitize_input(measure_name)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        
        # Validate ZIP code format (5 digits)
        if not (zip_code.isdigit() and len(zip_code) == 5):
            return jsonify({"error": "ZIP code must be exactly 5 digits"}), 400
        
        # Validate measure name
        if measure_name not in VALID_MEASURES:
            return jsonify({"error": f"Invalid measure_name. Must be one of: {list(VALID_MEASURES)}"}), 400
        
        # Query the database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Use parameterized queries to prevent SQL injection
        # First, get the county information from ZIP code
        cursor.execute("""
            SELECT DISTINCT county, state_abbreviation, county_code
            FROM zip_ranking 
            WHERE zip = ?
        """, (zip_code,))
        
        zip_results = cursor.fetchall()
        
        if not zip_results:
            return jsonify({"error": "ZIP code not found"}), 404
        
        # Get health data for all counties associated with this ZIP code
        results = []
        for county_name, state_abbr, county_code in zip_results:
            cursor.execute("""
                SELECT State, County, State_code, County_code, Year_span, 
                       Measure_name, Measure_id, Numerator, Denominator, 
                       Raw_value, Confidence_Interval_Lower_Bound, 
                       Confidence_Interval_Upper_Bound, Data_Release_Year, fipscode
                FROM count_health_rankings 
                WHERE Measure_name = ? AND County = ? AND State = ?
            """, (measure_name, county_name, state_abbr))
            
            health_results = cursor.fetchall()
            
            for row in health_results:
                results.append({
                    "state": row[0],
                    "county": row[1], 
                    "state_code": row[2],
                    "county_code": row[3],
                    "year_span": row[4],
                    "measure_name": row[5],
                    "measure_id": row[6],
                    "numerator": row[7],
                    "denominator": row[8],
                    "raw_value": row[9],
                    "confidence_interval_lower_bound": row[10],
                    "confidence_interval_upper_bound": row[11],
                    "data_release_year": row[12],
                    "fipscode": row[13]
                })
        
        conn.close()
        
        if not results:
            return jsonify({"error": "No data found for the given ZIP code and measure"}), 404
        
        return jsonify(results)
        
    except sqlite3.Error as e:
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500

@app.route('/', methods=['GET'])
def index():
    """Basic index route"""
    return jsonify({
        "message": "County Health Data API",
        "endpoints": {
            "/county_data": "POST - Get county health data by ZIP code and measure name"
        }
    })

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors"""
    return jsonify({"error": "Method not allowed"}), 405

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
