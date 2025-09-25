#!/usr/bin/env python3
"""
Test runner script for County Health Data API
Created with assistance from generative AI

This script runs the comprehensive test suite and provides clear output.
"""

import sys
import os

def main():
    """Run the test suite"""
    print("County Health Data API - Test Runner")
    print("=" * 50)
    
    # Check if data.db exists
    if not os.path.exists('data.db'):
        print("ERROR: data.db not found!")
        print("Please run the following commands first:")
        print("  python3 csv_to_sqlite.py data.db zip_ranking.csv")
        print("  python3 csv_to_sqlite.py data.db count_health_rankings.csv")
        return 1
    
    # Import and run test suite
    try:
        from test_suite import run_test_suite
        success = run_test_suite()
        return 0 if success else 1
    except ImportError as e:
        print(f"ERROR: Could not import test suite: {e}")
        print("Make sure all dependencies are installed:")
        print("  pip install flask")
        return 1
    except Exception as e:
        print(f"ERROR: Unexpected error running tests: {e}")
        return 1

if __name__ == '__main__':
    sys.exit(main())
