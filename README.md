# County Health Data API

This project implements a REST API that provides county health data based on ZIP codes and health measures. It was created for CS1060 Homework 4 with assistance from generative AI.

## Features

- Converts CSV files to SQLite database using `csv_to_sqlite.py`
- REST API endpoint `/county_data` that accepts POST requests
- Returns county health data in JSON format
- Proper error handling (400, 404, 418 status codes)
- SQL injection protection through parameterized queries

## Data Sources

The API uses two public datasets:
1. **RowZero Zip Code to County**: Maps ZIP codes to counties
2. **County Health Rankings & Roadmaps**: Health metrics by county

## Installation

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Generate the database:
   ```bash
   python3 csv_to_sqlite.py data.db zip_ranking.csv
   python3 csv_to_sqlite.py data.db count_health_rankings.csv
   ```

## Usage

### CSV to SQLite Converter

```bash
python3 csv_to_sqlite.py <database_name> <csv_file>
```

Example:
```bash
python3 csv_to_sqlite.py data.db zip_county.csv
python3 csv_to_sqlite.py data.db county_health_rankings.csv
```

### API Endpoint

The API provides a single endpoint: `POST /county_data`

**Request Format:**
```json
{
  "zip": "02138",
  "measure_name": "Adult obesity"
}
```

**Valid Measure Names:**
- Violent crime rate
- Unemployment
- Children in poverty
- Diabetic screening
- Mammography screening
- Preventable hospital stays
- Uninsured
- Sexually transmitted infections
- Physical inactivity
- Adult obesity
- Premature Death
- Daily fine particulate matter

**Response Format:**
```json
[
  {
    "state": "MA",
    "county": "Middlesex County",
    "state_code": "25",
    "county_code": "17",
    "year_span": "2009",
    "measure_name": "Adult obesity",
    "measure_id": "11",
    "numerator": "60771.02",
    "denominator": "263078",
    "raw_value": "0.23",
    "confidence_interval_lower_bound": "0.22",
    "confidence_interval_upper_bound": "0.24",
    "data_release_year": "2012",
    "fipscode": "25017"
  }
]
```

**Error Responses:**
- `400 Bad Request`: Missing required fields or invalid input
- `404 Not Found`: ZIP code or measure not found in data
- `418 I'm a teapot`: When `coffee=teapot` is included in request

## Testing

### Comprehensive Test Suite

The project includes a comprehensive test suite covering all functionality:

```bash
# Run all tests
python3 run_tests.py

# Or run tests directly
python3 test_suite.py
```

The test suite includes:
- **CSV to SQLite conversion tests**: Validates CSV parsing and database creation
- **Input sanitization tests**: Ensures SQL injection protection
- **API endpoint tests**: Tests all HTTP status codes and error scenarios
- **Database integrity tests**: Validates database structure and data consistency

### Integration Testing

Test a deployed API endpoint:

```bash
python3 integration_test.py https://your-api-endpoint.com/county_data
```

### Manual Testing

Test manually with curl:
```bash
curl -H 'content-type:application/json' \
  -d '{"zip": "02138", "measure_name": "Adult obesity"}' \
  https://your-api-endpoint.com/county_data
```

## Deployment

This project is configured for deployment on Vercel using the included `vercel.json` configuration file. The database file `data.db` must be included in the deployment.

## Files

### Core Application
- `csv_to_sqlite.py`: Converts CSV files to SQLite database
- `app.py`: Flask API application
- `data.db`: SQLite database (generated from CSV files)

### Configuration
- `requirements.txt`: Python dependencies
- `vercel.json`: Vercel deployment configuration
- `render.yaml`: Render deployment configuration
- `.gitignore`: Git ignore rules

### Testing
- `test_suite.py`: Comprehensive test suite
- `run_tests.py`: Test runner script
- `integration_test.py`: Integration tests for deployed API

### Documentation
- `README.md`: This file
- `link.txt`: Deployed API endpoint URL

## Attribution

This project was created with assistance from generative AI tools for CS1060 Homework 4. The core functionality includes CSV parsing, SQLite database operations, Flask API development, and deployment configuration.
