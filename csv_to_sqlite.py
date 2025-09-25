#!/usr/bin/env python3
"""
CSV to SQLite converter script
Created with assistance from generative AI

Usage: python3 csv_to_sqlite.py <database_name> <csv_file>
"""

import sqlite3
import csv
import sys
import os


def csv_to_sqlite(db_name, csv_file):
    """
    Convert CSV file to SQLite database table
    
    Args:
        db_name (str): Name of the SQLite database file
        csv_file (str): Path to the CSV file to import
    """
    
    # Check if CSV file exists
    if not os.path.exists(csv_file):
        print(f"Error: CSV file '{csv_file}' not found")
        sys.exit(1)
    
    # Extract table name from CSV filename (without extension)
    table_name = os.path.splitext(os.path.basename(csv_file))[0]
    
    try:
        # Connect to SQLite database (creates if doesn't exist)
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()
        
        # Open and read CSV file
        with open(csv_file, 'r', encoding='utf-8') as file:
            csv_reader = csv.reader(file)
            
            # Get headers from first row
            headers = next(csv_reader)
            
            # Clean headers to be valid SQL column names
            clean_headers = []
            for header in headers:
                # Remove quotes, BOM, and replace spaces/special chars with underscores
                clean_header = header.strip('"').replace('\ufeff', '').replace(' ', '_').replace('-', '_')
                # Remove any non-alphanumeric characters except underscores
                clean_header = ''.join(c if c.isalnum() or c == '_' else '_' for c in clean_header)
                # Ensure it starts with letter or underscore
                if clean_header and not (clean_header[0].isalpha() or clean_header[0] == '_'):
                    clean_header = '_' + clean_header
                # Ensure it doesn't start with a digit after cleaning
                if clean_header and clean_header[0].isdigit():
                    clean_header = 'col_' + clean_header
                # Remove consecutive underscores
                while '__' in clean_header:
                    clean_header = clean_header.replace('__', '_')
                clean_header = clean_header.strip('_')
                if not clean_header:
                    clean_header = f'column_{len(clean_headers)}'
                clean_headers.append(clean_header)
            
            # Drop table if it exists
            cursor.execute(f'DROP TABLE IF EXISTS {table_name}')
            
            # Create table with TEXT columns (SQLite is flexible with types)
            columns_def = ', '.join([f'{header} TEXT' for header in clean_headers])
            create_table_sql = f'CREATE TABLE {table_name} ({columns_def})'
            cursor.execute(create_table_sql)
            
            # Prepare insert statement
            placeholders = ', '.join(['?' for _ in clean_headers])
            insert_sql = f'INSERT INTO {table_name} VALUES ({placeholders})'
            
            # Insert data rows
            rows_inserted = 0
            for row in csv_reader:
                # Pad row with empty strings if it has fewer columns than headers
                while len(row) < len(clean_headers):
                    row.append('')
                # Truncate row if it has more columns than headers
                row = row[:len(clean_headers)]
                
                cursor.execute(insert_sql, row)
                rows_inserted += 1
            
            # Commit changes
            conn.commit()
            print(f"Successfully imported {rows_inserted} rows from '{csv_file}' into table '{table_name}' in database '{db_name}'")
            
    except Exception as e:
        print(f"Error processing CSV file: {e}")
        sys.exit(1)
    
    finally:
        if conn:
            conn.close()


def main():
    """Main function to handle command line arguments"""
    if len(sys.argv) != 3:
        print("Usage: python3 csv_to_sqlite.py <database_name> <csv_file>")
        sys.exit(1)
    
    db_name = sys.argv[1]
    csv_file = sys.argv[2]
    
    csv_to_sqlite(db_name, csv_file)


if __name__ == "__main__":
    main()
