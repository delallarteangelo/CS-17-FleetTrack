
# FleetTrack REST API Documentation

## 1. Overview

FleetTrack provides a REST API for retrieving vehicle information,
fuel logs, maintenance schedules, maintenance records, expense
reports, and data processing pipeline results.

The API is implemented using Python, Flask, and SQLite.

- API version: 2.0
- Local base URL: http://127.0.0.1:5000/api/v2
- Response format: JSON
- Authentication: Flask session-based authentication
- Currency: Philippine Peso (PHP)
- Pipeline timestamps: UTC
- Supported data retrieval method: GET

The versioned API supports read-only fleet resources plus an owner-only, CSRF-protected pipeline execution endpoint. Legacy CRUD routes remain available at `/api` (see `docs/api.md`).

## 2. Authentication and Authorization

FleetTrack uses session-based authentication.

Users must sign in through the existing login page before
accessing protected API endpoints.

The API validates the user's:

- Account identity
- Active account status
- Assigned role
- Session version
- Vehicle access permissions
- Record ownership, where applicable

An unauthenticated request returns HTTP 401.

An authenticated request without the required permissions
returns HTTP 403.

## 3. Complete Endpoint Reference

| Method | Endpoint | Description | Authorized Roles |
|---|---|---|---|
| GET | `/api/v2/health` | Check application and database availability | Public |
| GET | `/api/v2/vehicles` | Retrieve accessible vehicles | Owner, Driver, Mechanic |
| GET | `/api/v2/vehicles/{vehicle_id}` | Retrieve vehicle details | Owner, Driver, Mechanic |
| GET | `/api/v2/fuel-logs` | Retrieve accessible fuel logs with gas station information | Owner, Driver |
| GET | `/api/v2/fuel-logs/{log_id}` | Retrieve a fuel log with gas station information | Owner, Driver |
| GET | `/api/v2/fuel-stations/comparison` | Compare latest recorded gas station prices by fuel type | Owner |
| GET | `/api/v2/maintenance-schedules` | Retrieve active maintenance schedules | Owner, Mechanic |
| GET | `/api/v2/maintenance-schedules/{schedule_id}` | Retrieve maintenance schedule details | Owner, Mechanic |
| GET | `/api/v2/maintenance-records` | Retrieve maintenance history | Owner, Mechanic |
| GET | `/api/v2/maintenance-records/{record_id}` | Retrieve a maintenance record | Owner, Mechanic |
| GET | `/api/v2/reports/summary` | Retrieve verified expense and performance summaries | Owner |
| GET | `/api/v2/reports/monthly` | Retrieve annual monthly analytics | Owner |
| GET | `/api/v2/reports/vehicles` | Retrieve per-vehicle reports | Owner |
| GET | `/api/v2/pipeline/latest` | Retrieve the latest finalized pipeline execution | Owner |
| GET | `/api/v2/pipeline/results` | Retrieve verified pipeline analytics | Owner |

Additional endpoints: `POST /api/v2/pipeline/run` (owner, CSRF required) and `GET /api/v2/holidays/details/{year}` (owner or mechanic).

## 4. Role-Based Access Control

| Resource | Public | Fleet Owner | Driver | Mechanic |
|---|---|---|---|---|
| Health check | Yes | Yes | Yes | Yes |
| Vehicles | No | All | Assigned only | All |
| Fuel logs | No | All | Own logs for assigned vehicles | No |
| Maintenance schedules | No | All | No | All |
| Maintenance records | No | All | No | All |
| Expense reports | No | All | No | No |
| Pipeline execution | No | All | No | No |
| Pipeline analytics | No | All | No | No |

Access restrictions are enforced on the server.

Hiding navigation links is not considered a substitute for
authorization.

Inaccessible individual resources may return HTTP 404 to
avoid disclosing their existence.

## 5. Standard JSON Response Format

### Successful Response

```json
{
    "success": true,
    "message": "Request successful.",
    "data": {}
}
```

### Error Response

```json
{
    "success": false,
    "message": "The requested resource was not found.",
    "error": {
        "code": "RESOURCE_NOT_FOUND"
    }
}
```

API responses use the following cache control header:

```http
Cache-Control: no-store
```

## 6. Pagination

The following endpoints support pagination:

- `/api/v2/vehicles`
- `/api/v2/fuel-logs`
- `/api/v2/maintenance-schedules`
- `/api/v2/maintenance-records`
- `/api/v2/reports/vehicles`

| Parameter | Type | Default | Allowed Values |
|---|---|---|---|
| limit | Integer | 20 | 1 to 100 |
| offset | Integer | 0 | 0 to 2147483647 |

Example:

```http
GET /api/v2/vehicles?limit=10&offset=0
```

Paginated responses include:

- Resource collection
- total
- count
- limit
- offset
- has_more

Authorization and filtering are applied before pagination.

## 7. Request Parameters and Validation

### Vehicle Identifiers

Individual resource identifiers must be positive integers
within the supported SQLite integer range.

Maximum identifier:

```text
9223372036854775807
```

Invalid identifiers are rejected.

Nonmatching URL patterns return HTTP 404.

### Fuel and Maintenance Filters

The following endpoints accept an optional vehicle_id:

- `/api/v2/fuel-logs`
- `/api/v2/maintenance-schedules`
- `/api/v2/maintenance-records`

Example:

```http
GET /api/v2/fuel-logs?vehicle_id=1&limit=20
```

### Report Filters

| Parameter | Default | Allowed Values |
|---|---|---|
| year | Current year | 1900 to 9999 |
| month | 0 | 0 to 12 |
| vehicle_id | 0 | 0 to 9223372036854775807 |

A month value of 0 represents the entire year.

A vehicle_id value of 0 represents all accessible vehicles.

The monthly reports endpoint covers an entire selected year
and does not accept a nonzero month filter.

Duplicate recognized integer parameters, invalid integer
values, and out-of-range values are rejected.

## 8. Health Check API

### Endpoint

```http
GET /api/v2/health
```

Authentication is not required.

### Example Response

```json
{
    "success": true,
    "message": "FleetTrack API is operational.",
    "data": {
        "api_version": "1.0",
        "application": "FleetTrack",
        "database": "connected",
        "status": "healthy"
    }
}
```

The endpoint verifies database connectivity.

If the database is unavailable, the API returns HTTP 503.

## 9. Vehicle API

### Endpoints

```http
GET /api/v2/vehicles
GET /api/v2/vehicles/1
```

The vehicle list returns accessible vehicle information,
including vehicle identification, classification, fuel type,
odometer reading, and operational status.

Fleet owners and mechanics can retrieve all vehicles.

Drivers can retrieve only vehicles assigned to them.

The vehicle list supports pagination.

## 10. Fuel Log API

### Endpoints

```http
GET /api/v2/fuel-logs
GET /api/v2/fuel-logs/1
```

Supported list parameters:

- vehicle_id
- limit
- offset

The fuel log list includes a summary containing:

- total_transactions
- total_expense
- total_liters

Summary calculations cover the entire authorized and filtered
collection before pagination.

Drivers can access only their own fuel logs associated with
vehicles assigned to them.

Mechanics cannot access fuel log endpoints.

### Gas Station Information

Fuel log responses include the `gas_station` field.

Historical fuel transactions may return `null` when gas station information is unavailable.

Existing vehicle access restrictions and driver ownership rules remain enforced.

### Gas Station Comparison Endpoint

```http
GET /api/v2/fuel-stations/comparison
```

**Authorization:** Fleet Owner only.

**Request body:** None.

**Query parameters:** None.

The endpoint returns the latest recorded price for each gas station and fuel-type combination.

#### Comparison Rules

- Gas station names are grouped without case sensitivity.
- Fuel types are compared separately.
- The latest transaction date determines the recorded price.
- When transaction dates are identical, the highest fuel log ID determines the latest record.
- Records without gas station information are excluded.
- Records with non-positive fuel prices are excluded.
- Results are ordered by fuel type, ascending price and station name.

#### Example Successful Response

HTTP 200 OK

```json
{
  "success": true,
  "message": "Gas station comparison retrieved successfully.",
  "data": {
    "stations": [
      {
        "gas_station": "Petron - Lingayen",
        "fuel_type": "Diesel",
        "price_per_liter": 79.25,
        "transaction_date": "2026-12-15"
      },
      {
        "gas_station": "Shell",
        "fuel_type": "Diesel",
        "price_per_liter": 81.25,
        "transaction_date": "2026-12-15"
      },
      {
        "gas_station": "Caltex",
        "fuel_type": "Diesel",
        "price_per_liter": 82.60,
        "transaction_date": "2026-12-15"
      }
    ],
    "total_stations": 3,
    "price_source": "Latest recorded fuel transactions"
  }
}
```

#### Response Fields

| Field | Description |
|---|---|
| gas_station | Recorded gas station or branch name |
| fuel_type | Fuel type associated with the vehicle |
| price_per_liter | Latest recorded price per liter in Philippine pesos |
| transaction_date | Date of the selected fuel transaction |
| total_stations | Number of station and fuel-type combinations returned |
| price_source | Description of the comparison data source |

#### Response Status Codes

| Status | Description |
|---|---|
| 200 | Comparison retrieved successfully |
| 401 | Authentication required |
| 403 | User role is not authorized |
| 500 | Internal server error |

When no eligible fuel transactions exist, the endpoint returns an empty stations array and a total_stations value of zero.

#### Data Source and Limitations

The comparison uses stored fuel transactions rather than live gas station prices.

The example response contains local demonstration records and does not represent independently verified market prices.

Gas station names are entered by users. Different names for the same physical station may appear as separate comparison entries.

This endpoint was added as a post-defense enhancement and verified through local automated testing.

## 11. Maintenance API

### Maintenance Schedule Endpoints

```http
GET /api/v2/maintenance-schedules
GET /api/v2/maintenance-schedules/1
```

The schedule list returns active maintenance schedules.

Each listed schedule includes a calculated is_due indicator.

Maintenance alerts are determined using:

- Current vehicle odometer
- Next scheduled service odometer
- Current date
- Next scheduled service date

The list summary includes:

- total_schedules
- total_alerts
- total_estimated_cost

The individual schedule endpoint may also retrieve completed
or cancelled schedules.

### Maintenance History Endpoints

```http
GET /api/v2/maintenance-records
GET /api/v2/maintenance-records/1
```

Maintenance history includes completed service information,
actual service expenses, service providers, and remarks.

The list summary includes:

- total_records
- total_expense
- monthly_expense
- current_month

Both maintenance list endpoints support vehicle filtering
and pagination.

## 12. Reports API

### Expense Summary

```http
GET /api/v2/reports/summary?year=2026
```

Returns:

- Selected report filters
- Fuel expenses
- Maintenance expenses
- Combined expenses
- Fuel consumption
- Vehicle distance
- Fuel efficiency
- Cost per kilometer
- Expense distribution
- Available report years
- Expense verification status

### Monthly Reports

```http
GET /api/v2/reports/monthly?year=2026
```

Returns twelve monthly entries containing:

- Month number
- Month name
- Fuel expenses
- Maintenance expenses
- Combined expenses
- Fuel consumption
- Fuel efficiency

An annual summary is also included.

### Vehicle Reports

```http
GET /api/v2/reports/vehicles?year=2026&limit=20
```

Returns individual vehicle expense and performance reports,
pagination metadata, and a verified summary.

Report expense verification uses object-oriented expense
classes and recursive aggregation.

All report endpoints are restricted to fleet owners.

## 13. Data Processing Pipeline API

### Latest Execution

```http
GET /api/v2/pipeline/latest
```

Returns information about the latest finalized pipeline run.

The response includes:

- Execution ID
- Start and finish timestamps
- Execution duration
- Execution status
- Successful stage count
- Failed stage count
- Rejected record count
- Individual stage metrics
- Results eligibility
- Storage technology
- Timezone

The six pipeline stages are:

1. Acquire
2. Validate
3. Clean
4. Process
5. Store
6. Serve

Each stage contains its execution status, input count,
output count, rejected count, and execution duration.

Unfinished executions are excluded from the latest finalized
execution lookup.

### Verified Pipeline Results

```http
GET /api/v2/pipeline/results
```

Returns:

- Execution ID
- Analytics generation timestamp
- Schema version
- Verified expense summary
- Monthly expense analytics
- Vehicle expense analytics
- Processed record count
- Rejected record count
- Currency
- Storage technology
- Timezone

Pipeline results are retrieved from SQLite rather than
depending on exported JSON files.

The API validates the stored analytics before returning them.

Validation includes:

- Supported schema version
- Required result fields
- Matching execution identifier
- Consistent record counts
- Verified expense totals
- Valid analytics generation timestamp
- Matching execution period

If the latest finalized execution failed, older successful
analytics are not returned as current results.

Raw rejected records and internal storage details are not
included in the API response.

## 14. Frontend REST API Integration

The FleetTrack Data Pipeline page consumes the REST API using
JavaScript's native Fetch API.

Frontend route:

```text
/pipeline
```

JavaScript implementation:

```text
static/js/pipeline.js
```

Consumed endpoints (the original frontend is unchanged):

```text
/api/pipeline/latest
/api/pipeline/results
```

### Frontend Data Flow

```mermaid
flowchart TD
    A[Pipeline Website] --> B[JavaScript Fetch API]
    B --> C[Flask REST API]
    C --> D[Authentication and Authorization]
    D --> E[Pipeline Repository]
    E --> F[(SQLite Database)]
    F --> E
    E --> C
    C --> G[JSON Response]
    G --> H[Update Website Components]
```

The frontend supports:

- Automatic retrieval when the page loads
- Manual refresh without reloading the page
- Loading indicators
- Request timeout handling
- Duplicate request prevention
- Execution ID consistency checks
- One retry for concurrent execution changes
- Friendly connection error messages
- Empty execution states
- Dynamic statistics and workflow updates
- Dynamic expense distribution visualization
- Responsive desktop and mobile layouts
- Accessible status announcements

Each API request has a ten-second timeout.

The Refresh Data button retrieves stored pipeline results.
It does not execute the data processing pipeline. The original Run Pipeline button remains available for execution.

Server-rendered information remains available when JavaScript
is disabled.

## 15. HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 400 | Invalid request or validation failure |
| 401 | Authentication required |
| 403 | Access denied |
| 404 | Endpoint or resource not found |
| 405 | HTTP method not allowed |
| 409 | Latest pipeline execution failed |
| 500 | Unexpected internal server error |
| 503 | Database, pipeline, or service unavailable |

Additional application-level error formatting supports
HTTP 413, 415, and 429 when those exceptions are raised.

### Common Error Codes

| Error Code | Description |
|---|---|
| BAD_REQUEST | Invalid request |
| VALIDATION_ERROR | Input validation failed |
| AUTHENTICATION_REQUIRED | Valid authentication is required |
| ACCESS_DENIED | Insufficient role permissions |
| PERMISSION_DENIED | Required permission is missing |
| RESOURCE_NOT_FOUND | Resource or endpoint does not exist |
| VEHICLE_NOT_FOUND | Vehicle unavailable or inaccessible |
| FUEL_LOG_NOT_FOUND | Fuel log unavailable or inaccessible |
| MAINTENANCE_SCHEDULE_NOT_FOUND | Schedule unavailable or inaccessible |
| MAINTENANCE_RECORD_NOT_FOUND | Maintenance record unavailable or inaccessible |
| METHOD_NOT_ALLOWED | Unsupported HTTP method |
| CSRF_VALIDATION_FAILED | Security validation failed |
| PIPELINE_NOT_EXECUTED | No finalized execution exists |
| PIPELINE_EXECUTION_FAILED | Latest finalized execution failed |
| PIPELINE_UNAVAILABLE | Verified pipeline analytics unavailable |
| DATABASE_UNAVAILABLE | Database operation failed |
| INTERNAL_SERVER_ERROR | Unexpected server exception |

## 16. Security Measures

The REST API implements the following security measures:

- Session-based authentication
- Role-based authorization
- Active account verification
- Session version validation
- Vehicle access restrictions
- Fuel record ownership restrictions
- Parameterized database queries
- Input type and range validation
- CSRF protection
- Sanitized error responses
- No-store cache control
- Safe frontend DOM construction
- Internal exception logging

Application-level error handlers preserve important HTTP
headers, including Allow, Retry-After, and WWW-Authenticate
when supplied by the original exception.

Internal exception details are logged on the server instead
of being exposed to API consumers.

## 17. Local Testing

Start the application:

```powershell
python -m flask --app app run --host 127.0.0.1 --port 5001
```

Check the public health endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/v2/health
```

List registered API routes:

```powershell
python -m flask --app app routes | Select-String "/api/v2/"
```

Protected endpoints can be tested using an authenticated
browser session or Flask's built-in test client.

The browser Network tab can be used to verify actual
frontend Fetch API requests.

## 18. Verification Results

The following preliminary verification checks were completed
during API development.

| Test Category | Passed Checks |
|---|---:|
| API response and authorization helpers | 10 |
| Health API | 5 |
| Vehicle API | 12 |
| Fuel API | 19 |
| Maintenance API | 19 |
| Maintenance alert boundaries | 11 |
| Reports API | 23 |
| Pipeline API integration | 16 |
| Pipeline failure and recovery | 16 |
| Global API error handling | 11 |
| Security and internal error handling | 9 |
| Total | 151 |

All 151 preliminary API checks passed.

Testing covered:

- Positive requests
- Negative requests
- Boundary values
- Unauthorized access
- Invalidated sessions
- Invalid parameters
- Pagination
- Expense consistency
- Pipeline execution consistency
- Corrupted analytics
- Missing analytics
- Internal server errors
- Failure recovery
- Database integrity

Failure tests that modified pipeline data used temporary
database copies.

Database integrity checks reported no foreign key violations.

The permanent automated unittest suite is a separate
project deliverable.

### Updated Automated Test Results

The automated test suite was expanded on December 15, 2026, to support the post-defense gas station enhancement.

| Test Suite | Passed | Failed |
|---|---:|---:|
| Legacy REST API | 9 | 0 |
| Versioned REST API | 29 | 0 |
| Gas station comparison | 9 | 0 |
| Pipeline stages | 32 | 0 |
| Complete system test suite | 211 | 0 |

Gas station API verification includes:

- Successful retrieval of ranked gas station prices.
- Authentication enforcement.
- Fleet Owner authorization.
- Rejection of unauthorized Driver and Mechanic requests.
- Empty comparison response handling.
- Gas station information in fuel log list and detail responses.
- Required gas station input validation.
- Historical fuel record compatibility.

All 211 automated tests passed in the local development environment.

The individual test suites listed above are included in the complete system test suite and must not be counted separately.

### Frontend Verification

The Pipeline frontend was verified using desktop and mobile
browser layouts.

Network failure was simulated using browser Developer Tools.

The interface displayed a friendly connection error, cleared
unavailable analytics, and successfully recovered when the
connection was restored.

## 19. Verified Sample Results

The following values represent the verified local development database snapshot from December 15, 2026.

| Metric | Value |
|---|---:|
| Fuel records | 103 |
| Maintenance records | 40 |
| Total processed records | 143 |
| Rejected records | 0 |
| Successful pipeline stages | 6 |
| Fuel expenses | PHP 285,267.42 |
| Maintenance expenses | PHP 126,090.04 |
| Combined expenses | PHP 411,357.46 |
| Fuel consumption | 4,747.02 liters |
| Fuel records with gas station information | 3 |
| Historical fuel records without station information | 100 |

### Verified Gas Station Comparison

| Gas Station | Fuel Type | Recorded Price per Liter |
|---|---|---:|
| Petron - Lingayen | Diesel | PHP 79.25 |
| Shell | Diesel | PHP 81.25 |
| Caltex | Diesel | PHP 82.60 |

Cheapest recorded station: Petron - Lingayen.

Potential savings: PHP 3.35 per liter compared with the highest recorded price.

These values are demonstration results, not hardcoded API responses or verified live market prices. Actual results depend on database contents and the latest completed pipeline execution.

## 20. Source Code Organization

```text
FleetTrack/
├── app.py
├── database/
│   ├── db.py
│   └── schema.sql
├── routes/
│   ├── api.py
│   └── pipeline.py
├── services/
│   ├── api_helpers.py
│   ├── analytics.py
│   ├── expenses.py
│   └── exceptions.py
├── pipeline/
│   ├── repository.py
│   ├── run.py
│   ├── store.py
│   └── serve.py
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── app.js
│       └── pipeline.js
├── templates/
│   └── pipeline.html
└── docs/
    ├── api.md
    └── pipeline.md
```

## 21. Known Limitations

- Fleet-resource reads on `/api/v2` are read-only; existing CRUD operations are retained on `/api`, and pipeline execution is supported on both prefixes.
- Authentication depends on an existing Flask session.
- API token authentication is not implemented.
- Rate limiting is not implemented.
- Pagination currently operates on retrieved collections.
- Large datasets may require database-level pagination.
- Pipeline results represent the latest completed execution,
  rather than continuously recalculated live analytics.
- Separate pipeline API requests may observe different
  executions. The frontend checks execution consistency.
- Write requests and pipeline execution require CSRF protection; regression tests cover rejected requests without a token.
- Frontend REST API integration currently focuses on the
  Data Pipeline page.
- The updated local automated test suite contains 211 passing tests, including gas station-related tests and existing regression tests.
- Gas station comparisons use recorded fuel transactions rather than live market prices.
- Historical fuel records without gas station information are excluded from station comparisons.
- Different names for the same physical gas station may produce separate comparison entries.
- Recorded fuel prices may become outdated when newer transactions are unavailable.
- Fuel type is determined from the associated vehicle record.
- Production deployment verification remains pending.

## 22. Conclusion

FleetTrack's REST API provides a structured and secure
interface between the website, business logic, and SQLite
database.

The implementation demonstrates RESTful data retrieval,
authentication, authorization, validation, exception
handling, object-oriented analytics, database persistence,
and frontend integration.

The API supports the Vehicle Fuel and Maintenance Management
System while maintaining the existing website functionality.
