#!/usr/bin/env python3
"""
Integration test for deployed County Health Data API
Created with assistance from generative AI

This script tests the deployed API endpoint to ensure it works correctly.
Usage: python3 integration_test.py <api_url>
Example: python3 integration_test.py https://your-api.vercel.app/county_data
"""

import sys
import requests
import json
import time

def test_endpoint(base_url):
    """Test the deployed API endpoint"""
    print(f"Testing API endpoint: {base_url}")
    print("=" * 50)
    
    # Ensure URL ends with /county_data
    if not base_url.endswith('/county_data'):
        if base_url.endswith('/'):
            base_url += 'county_data'
        else:
            base_url += '/county_data'
    
    tests = [
        {
            'name': 'Valid Request - Adult obesity in Cambridge, MA',
            'data': {'zip': '02138', 'measure_name': 'Adult obesity'},
            'expected_status': 200
        },
        {
            'name': 'Coffee Teapot Test',
            'data': {'zip': '02138', 'measure_name': 'Adult obesity', 'coffee': 'teapot'},
            'expected_status': 418
        },
        {
            'name': 'Missing ZIP Code',
            'data': {'measure_name': 'Adult obesity'},
            'expected_status': 400
        },
        {
            'name': 'Missing Measure Name',
            'data': {'zip': '02138'},
            'expected_status': 400
        },
        {
            'name': 'Invalid ZIP Format',
            'data': {'zip': '1234', 'measure_name': 'Adult obesity'},
            'expected_status': 400
        },
        {
            'name': 'Invalid Measure Name',
            'data': {'zip': '02138', 'measure_name': 'Invalid Measure'},
            'expected_status': 400
        },
        {
            'name': 'Non-existent ZIP',
            'data': {'zip': '99999', 'measure_name': 'Adult obesity'},
            'expected_status': 404
        }
    ]
    
    passed = 0
    failed = 0
    
    for i, test in enumerate(tests, 1):
        print(f"\n{i}. {test['name']}")
        print("-" * 40)
        
        try:
            response = requests.post(
                base_url,
                json=test['data'],
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            print(f"Status Code: {response.status_code} (expected: {test['expected_status']})")
            
            if response.status_code == test['expected_status']:
                print("✅ PASS")
                passed += 1
                
                # For successful requests, show sample data
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if data and isinstance(data, list):
                            print(f"Results: {len(data)} records found")
                            if data:
                                print(f"Sample: {data[0]['county']}, {data[0]['state']} - {data[0]['raw_value']}")
                    except:
                        print("Could not parse response JSON")
            else:
                print("❌ FAIL")
                failed += 1
                print(f"Response: {response.text[:200]}")
                
        except requests.exceptions.Timeout:
            print("❌ FAIL - Request timeout")
            failed += 1
        except requests.exceptions.ConnectionError:
            print("❌ FAIL - Connection error")
            failed += 1
        except Exception as e:
            print(f"❌ FAIL - Error: {e}")
            failed += 1
        
        # Small delay between requests
        time.sleep(0.5)
    
    print("\n" + "=" * 50)
    print("INTEGRATION TEST SUMMARY")
    print("=" * 50)
    print(f"Total Tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {passed/len(tests)*100:.1f}%")
    
    if failed == 0:
        print("🎉 ALL TESTS PASSED!")
        return True
    else:
        print(f"⚠️  {failed} TESTS FAILED")
        return False

def main():
    """Main function"""
    if len(sys.argv) != 2:
        print("Usage: python3 integration_test.py <api_url>")
        print("Example: python3 integration_test.py https://your-api.vercel.app/county_data")
        return 1
    
    api_url = sys.argv[1]
    success = test_endpoint(api_url)
    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main())
