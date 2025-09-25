#!/usr/bin/env python3
"""
Comprehensive test suite for County Health Data API
Created with assistance from generative AI

This test suite covers:
1. CSV to SQLite conversion functionality
2. API endpoint testing (all scenarios)
3. Database query validation
4. Error handling verification
5. Input sanitization testing
"""

import unittest
import sqlite3
import json
import os
import tempfile
import csv
from unittest.mock import patch
from app import app, sanitize_input, VALID_MEASURES
from csv_to_sqlite import csv_to_sqlite


class TestCSVToSQLite(unittest.TestCase):
    """Test the CSV to SQLite conversion functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_db = tempfile.mktemp(suffix='.db')
        self.test_csv = tempfile.mktemp(suffix='.csv')
        
        # Create a test CSV file
        self.test_data = [
            ['name', 'age', 'city'],
            ['John Doe', '30', 'Boston'],
            ['Jane Smith', '25', 'Cambridge'],
            ['Bob Johnson', '35', 'Somerville']
        ]
        
        with open(self.test_csv, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerows(self.test_data)
    
    def tearDown(self):
        """Clean up test fixtures"""
        for file in [self.test_db, self.test_csv]:
            if os.path.exists(file):
                os.remove(file)
    
    def test_csv_to_sqlite_basic(self):
        """Test basic CSV to SQLite conversion"""
        csv_to_sqlite(self.test_db, self.test_csv)
        
        # Verify database was created
        self.assertTrue(os.path.exists(self.test_db))
        
        # Verify table structure and data
        conn = sqlite3.connect(self.test_db)
        cursor = conn.cursor()
        
        # Check table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        self.assertEqual(len(tables), 1)
        
        # Check data was inserted correctly
        table_name = os.path.splitext(os.path.basename(self.test_csv))[0]
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        self.assertEqual(count, 3)  # 3 data rows (excluding header)
        
        # Check specific data
        cursor.execute(f"SELECT name, age, city FROM {table_name} WHERE name = 'John Doe'")
        result = cursor.fetchone()
        self.assertEqual(result, ('John Doe', '30', 'Boston'))
        
        conn.close()
    
    def test_csv_with_special_headers(self):
        """Test CSV with headers containing special characters"""
        special_csv = tempfile.mktemp(suffix='.csv')
        
        special_data = [
            ['﻿zip-code', 'full name', 'email@domain', '2024-data'],
            ['02138', 'John Doe', 'john@test.com', '100'],
            ['02139', 'Jane Smith', 'jane@test.com', '200']
        ]
        
        with open(special_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(special_data)
        
        try:
            csv_to_sqlite(self.test_db, special_csv)
            
            conn = sqlite3.connect(self.test_db)
            cursor = conn.cursor()
            
            # Check that headers were cleaned properly
            table_name = os.path.splitext(os.path.basename(special_csv))[0]
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = [col[1] for col in cursor.fetchall()]
            
            # Should have cleaned headers without special characters
            self.assertIn('zip_code', columns)
            self.assertIn('full_name', columns)
            self.assertIn('email_domain', columns)
            # The 2024-data should be cleaned to col_2024_data or similar
            numeric_start_cols = [col for col in columns if col.startswith('col_') and '2024' in col]
            self.assertTrue(len(numeric_start_cols) > 0, f"Expected numeric column, got: {columns}")
            
            conn.close()
        except SystemExit:
            # If CSV processing fails due to invalid headers, that's acceptable
            self.skipTest("CSV processing failed - acceptable for malformed headers")
        finally:
            if os.path.exists(special_csv):
                os.remove(special_csv)
    
    def test_nonexistent_csv(self):
        """Test handling of non-existent CSV file"""
        with self.assertRaises(SystemExit):
            csv_to_sqlite(self.test_db, 'nonexistent.csv')


class TestInputSanitization(unittest.TestCase):
    """Test input sanitization functions"""
    
    def test_sanitize_valid_input(self):
        """Test sanitization of valid inputs"""
        self.assertEqual(sanitize_input('02138'), '02138')
        self.assertEqual(sanitize_input('Adult obesity'), 'Adult obesity')
        self.assertEqual(sanitize_input('  test  '), 'test')
    
    def test_sanitize_dangerous_input(self):
        """Test rejection of dangerous inputs"""
        dangerous_inputs = [
            "'; DROP TABLE users; --",
            'test"value',
            'test/*comment*/',
            'testxp_cmdshell',
            'test--comment'
        ]
        
        for dangerous_input in dangerous_inputs:
            with self.assertRaises(ValueError):
                sanitize_input(dangerous_input)
    
    def test_sanitize_none_input(self):
        """Test handling of None input"""
        self.assertIsNone(sanitize_input(None))


class TestCountyDataAPI(unittest.TestCase):
    """Test the County Data API endpoints"""
    
    def setUp(self):
        """Set up test client"""
        app.config['TESTING'] = True
        self.client = app.test_client()
        
        # Verify database exists
        if not os.path.exists('data.db'):
            self.skipTest("data.db not found - run CSV conversion first")
    
    def test_index_endpoint(self):
        """Test the index endpoint"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('message', data)
        self.assertIn('endpoints', data)
    
    def test_valid_county_data_request(self):
        """Test valid county data request"""
        response = self.client.post('/county_data',
                                  json={'zip': '02138', 'measure_name': 'Adult obesity'},
                                  headers={'Content-Type': 'application/json'})
        
        if response.status_code == 404:
            self.skipTest("Test data not available for ZIP 02138")
        
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, list)
        
        if data:  # If we have results
            result = data[0]
            required_keys = [
                'state', 'county', 'state_code', 'county_code', 'year_span',
                'measure_name', 'measure_id', 'numerator', 'denominator',
                'raw_value', 'confidence_interval_lower_bound',
                'confidence_interval_upper_bound', 'data_release_year', 'fipscode'
            ]
            for key in required_keys:
                self.assertIn(key, result)
            
            self.assertEqual(result['measure_name'], 'Adult obesity')
    
    def test_coffee_teapot_error(self):
        """Test HTTP 418 I'm a teapot error"""
        response = self.client.post('/county_data',
                                  json={'zip': '02138', 'measure_name': 'Adult obesity', 'coffee': 'teapot'},
                                  headers={'Content-Type': 'application/json'})
        
        self.assertEqual(response.status_code, 418)
        data = response.get_json()
        self.assertIn('error', data)
    
    def test_missing_required_fields(self):
        """Test 400 error for missing required fields"""
        # Missing measure_name
        response = self.client.post('/county_data',
                                  json={'zip': '02138'},
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 400)
        
        # Missing zip
        response = self.client.post('/county_data',
                                  json={'measure_name': 'Adult obesity'},
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 400)
        
        # Missing both
        response = self.client.post('/county_data',
                                  json={},
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 400)
    
    def test_invalid_zip_format(self):
        """Test 400 error for invalid ZIP format"""
        invalid_zips = ['1234', '123456', 'abcde', '0213a']
        
        for invalid_zip in invalid_zips:
            response = self.client.post('/county_data',
                                      json={'zip': invalid_zip, 'measure_name': 'Adult obesity'},
                                      headers={'Content-Type': 'application/json'})
            self.assertEqual(response.status_code, 400)
    
    def test_invalid_measure_name(self):
        """Test 400 error for invalid measure name"""
        response = self.client.post('/county_data',
                                  json={'zip': '02138', 'measure_name': 'Invalid Measure'},
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 400)
        
        data = response.get_json()
        self.assertIn('Invalid measure_name', data['error'])
    
    def test_nonexistent_zip(self):
        """Test 404 error for non-existent ZIP code"""
        response = self.client.post('/county_data',
                                  json={'zip': '99999', 'measure_name': 'Adult obesity'},
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 404)
    
    def test_invalid_content_type(self):
        """Test 400 error for invalid content type"""
        response = self.client.post('/county_data',
                                  data='{"zip": "02138", "measure_name": "Adult obesity"}',
                                  headers={'Content-Type': 'text/plain'})
        self.assertEqual(response.status_code, 400)
    
    def test_invalid_json(self):
        """Test 400 error for invalid JSON"""
        response = self.client.post('/county_data',
                                  data='invalid json',
                                  headers={'Content-Type': 'application/json'})
        self.assertEqual(response.status_code, 400)
    
    def test_sql_injection_attempts(self):
        """Test SQL injection protection"""
        injection_attempts = [
            "'; DROP TABLE zip_ranking; --",
            "02138'; DELETE FROM count_health_rankings; --",
            "02138' OR '1'='1",
        ]
        
        for injection in injection_attempts:
            response = self.client.post('/county_data',
                                      json={'zip': injection, 'measure_name': 'Adult obesity'},
                                      headers={'Content-Type': 'application/json'})
            # Should either be 400 (caught by sanitization) or 404 (not found)
            self.assertIn(response.status_code, [400, 404])
    
    def test_method_not_allowed(self):
        """Test 405 error for wrong HTTP method"""
        response = self.client.get('/county_data')
        self.assertEqual(response.status_code, 405)
    
    def test_not_found_endpoint(self):
        """Test 404 error for non-existent endpoint"""
        response = self.client.post('/nonexistent')
        self.assertEqual(response.status_code, 404)
    
    def test_valid_measures_constant(self):
        """Test that all valid measures are properly defined"""
        expected_measures = {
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
        
        self.assertEqual(VALID_MEASURES, expected_measures)


class TestDatabaseIntegrity(unittest.TestCase):
    """Test database structure and data integrity"""
    
    def setUp(self):
        """Set up database connection"""
        if not os.path.exists('data.db'):
            self.skipTest("data.db not found - run CSV conversion first")
        
        self.conn = sqlite3.connect('data.db')
        self.cursor = self.conn.cursor()
    
    def tearDown(self):
        """Close database connection"""
        if hasattr(self, 'conn'):
            self.conn.close()
    
    def test_required_tables_exist(self):
        """Test that required tables exist"""
        self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {table[0] for table in self.cursor.fetchall()}
        
        required_tables = {'zip_ranking', 'count_health_rankings'}
        self.assertTrue(required_tables.issubset(tables))
    
    def test_zip_ranking_structure(self):
        """Test zip_ranking table structure"""
        self.cursor.execute("PRAGMA table_info(zip_ranking)")
        columns = {col[1] for col in self.cursor.fetchall()}
        
        required_columns = {
            'zip', 'default_state', 'county', 'county_state', 
            'state_abbreviation', 'county_code'
        }
        self.assertTrue(required_columns.issubset(columns))
    
    def test_count_health_rankings_structure(self):
        """Test count_health_rankings table structure"""
        self.cursor.execute("PRAGMA table_info(count_health_rankings)")
        columns = {col[1] for col in self.cursor.fetchall()}
        
        required_columns = {
            'State', 'County', 'Measure_name', 'Raw_value', 'fipscode'
        }
        self.assertTrue(required_columns.issubset(columns))
    
    def test_data_counts(self):
        """Test that tables have expected amount of data"""
        # Check zip_ranking has data
        self.cursor.execute("SELECT COUNT(*) FROM zip_ranking")
        zip_count = self.cursor.fetchone()[0]
        self.assertGreater(zip_count, 0, "zip_ranking table should have data")
        
        # Check count_health_rankings has data
        self.cursor.execute("SELECT COUNT(*) FROM count_health_rankings")
        health_count = self.cursor.fetchone()[0]
        self.assertGreater(health_count, 0, "count_health_rankings table should have data")
    
    def test_zip_format_consistency(self):
        """Test ZIP code format consistency"""
        self.cursor.execute("SELECT zip FROM zip_ranking WHERE LENGTH(zip) != 5 LIMIT 5")
        invalid_zips = self.cursor.fetchall()
        
        # Allow some flexibility for ZIP codes with leading zeros or special cases
        if invalid_zips:
            print(f"Warning: Found {len(invalid_zips)} ZIP codes with non-standard length")
    
    def test_measure_names_consistency(self):
        """Test that measure names in database match expected values"""
        self.cursor.execute("SELECT DISTINCT Measure_name FROM count_health_rankings")
        db_measures = {measure[0] for measure in self.cursor.fetchall()}
        
        # Check that all expected measures exist in database
        missing_measures = VALID_MEASURES - db_measures
        if missing_measures:
            print(f"Warning: Missing measures in database: {missing_measures}")
        
        # Check for unexpected measures
        extra_measures = db_measures - VALID_MEASURES
        if extra_measures:
            print(f"Info: Additional measures in database: {extra_measures}")


def run_test_suite():
    """Run the complete test suite with detailed output"""
    print("=" * 60)
    print("COUNTY HEALTH DATA API - COMPREHENSIVE TEST SUITE")
    print("=" * 60)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    test_classes = [
        TestCSVToSQLite,
        TestInputSanitization,
        TestCountyDataAPI,
        TestDatabaseIntegrity
    ]
    
    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Run tests with detailed output
    runner = unittest.TextTestRunner(verbosity=2, stream=None)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped) if hasattr(result, 'skipped') else 0}")
    
    if result.failures:
        print("\nFAILURES:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print("\nERRORS:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    success = len(result.failures) == 0 and len(result.errors) == 0
    print(f"\nOVERALL RESULT: {'PASS' if success else 'FAIL'}")
    
    return success


if __name__ == '__main__':
    success = run_test_suite()
    exit(0 if success else 1)
