
# FleetTrack — Vehicle Fuel and Maintenance Management System

A Python-based web application for managing fleet vehicles, monitoring fuel consumption, scheduling maintenance, and analyzing operational expenses.

- **Case Study:** CS-17
- **Course:** ELEC4 — Python Case Study Project
- **Institution:** Pangasinan State University

**Live System:** https://cs-17-fleettrack.onrender.com/

**Repository:** https://github.com/delallarteangelo/CS-17-FleetTrack

![Python](https://img.shields.io/badge/Python-3.14.7-blue)
![Framework](https://img.shields.io/badge/Framework-Flask-green)
![Database](https://img.shields.io/badge/Database-SQLite-blue)
![Tests](https://img.shields.io/badge/Tests-211%20Passed-brightgreen)

## 2. Problem Statement, Objectives and Intended Users

### Problem Statement

Managing fleet vehicles through manual records and spreadsheets can result in inaccurate expense calculations, missed maintenance schedules, inconsistent fuel records, and difficulty monitoring vehicle performance.

FleetTrack provides a centralized system that organizes vehicle information, fuel transactions, maintenance activities, and expense analytics.

### General Objective

To develop a reliable, secure, and user-friendly fleet management system using Python and Flask.

### Specific Objectives

- Centralize vehicle and employee records.
- Monitor fuel consumption and expenses.
- Record gas station information for fuel transactions.
- Compare the latest recorded fuel prices by gas station and fuel type to identify potential cost savings.
- Calculate fuel efficiency and efficiency variation.
- Manage preventive maintenance schedules.
- Maintain completed maintenance records.
- Generate operational and financial reports.
- Implement role-based access control.
- Automate expense processing through a documented data pipeline.
- Integrate Philippine public holiday information.
- Provide responsive interfaces for desktop and mobile users.
- Verify system behavior through automated testing.

### Intended Users

| User Role | Responsibilities |
|---|---|
| Fleet Owner | Manage vehicles, employees, assignments, expenses, reports and pipeline execution. |
| Driver | Access assigned vehicles and manage authorized fuel records. |
| Mechanic | Manage maintenance schedules and completed maintenance activities. |

## 3. System Features

| Feature | Description |
|---|---|
| Authentication | Secure login using hashed passwords and session-based authentication. |
| User Management | Owner-managed employee accounts and account activation. |
| Vehicle Management | Vehicle registration, information updates and status monitoring. |
| Vehicle Assignment | Assign vehicles to authorized drivers. |
| Fuel Management | Record fuel purchases, odometer readings, liters and expenses. || Fuel Management | Record fuel purchases, gas stations, odometer readings, liters, prices per liter and expenses. |
| Gas Station Comparison | Compare the latest recorded fuel prices by station and fuel type, identify the cheapest recorded station and calculate potential savings per liter. || Maintenance Scheduling | Schedule preventive maintenance by date or mileage. |
| Maintenance Records | Record completed services and actual maintenance costs. |
| Reports and Analytics | View expenses, fuel efficiency and vehicle performance. |
| Holiday Advisory | Identify maintenance dates that coincide with Philippine public holidays. |
| Processing Pipeline | Validate, clean, process, store and serve expense analytics. |
| RESTful API | Provide authorized JSON endpoints for system resources. |
| Audit Logs | Record selected administrative and operational activities. |
| Architecture Page | Explain system layers, processing stages and runtime workflows. |
| Compare Page | Present AI-generated and engineered implementations. |

### Gas Station Price Comparison

The gas station comparison feature was added as a post-defense enhancement following the panel's recommendation.

- Requires gas station information for new and edited fuel transactions.
- Supports predefined gas station suggestions and custom station or branch names.
- Displays gas station information in fuel transaction records.
- Supports searching fuel records by gas station.
- Compares the latest recorded price per station and fuel type.
- Highlights the cheapest recorded gas station.
- Displays recorded transaction dates and potential savings per liter.
- Supports responsive desktop and mobile dashboard layouts.

Historical fuel records without gas station information are preserved and displayed as "Not specified." These records are excluded from gas station price comparisons.

Prices are based on recorded fuel transactions, not live gas station prices. Potential savings represent the difference between the highest and lowest latest recorded prices for the same fuel type.

#### Gas Station Input

The fuel transaction form provides suggested gas station names while allowing custom station and branch information.

![Gas Station Input](docs/screenshots/gas-station-input.png)

#### Fuel Transaction History

The fuel transaction table displays gas station information alongside fuel quantities, prices, and total costs. Historical records without station information are labeled Not specified.

![Gas Station Fuel Logs](docs/screenshots/gas-station-fuel-logs.png)

#### Dashboard Price Comparison

The Fleet Owner dashboard identifies the cheapest recorded gas station, ranks recorded fuel prices by fuel type, and displays potential savings per liter.

![Gas Station Price Comparison](docs/screenshots/gas-station-comparison.png)

#### Responsive Mobile Layout

The comparison panel adapts to smaller screens while maintaining readable prices, station rankings, and potential savings information.

![Mobile Gas Station Comparison](docs/screenshots/gas-station-mobile.png)

All screenshots were captured from the local development environment on December 15, 2026. Displayed prices are demonstration transaction values rather than verified live pump prices.

### Engineered Desktop Interface

![Engineered Desktop](docs/screenshots/engineered/desktop.png)

### Engineered Mobile Interface

![Engineered Mobile](docs/screenshots/engineered/mobile.png)

### Fuel Management Form

![Fuel Form](docs/screenshots/engineered/form-desktop.png)

### Mobile Fuel Form

![Mobile Fuel Form](docs/screenshots/engineered/form-mobile.png)

## 4. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Local Runtime | Python 3.14.7 |
| Backend Framework | Flask 3.1.3 |
| Database | SQLite |
| Database Interface | Python sqlite3 |
| Frontend | HTML5, CSS3 and JavaScript |
| Template Engine | Jinja2 |
| Charts | Matplotlib |
| Numerical Processing | NumPy |
| Authentication | Flask Sessions and Werkzeug |
| CSRF Protection | Flask-WTF |
| External HTTP Requests | Requests |
| Environment Configuration | python-dotenv |
| Testing | Python unittest and unittest.mock |
| Production WSGI Server | Gunicorn |
| Version Control | Git and GitHub |
| Hosting | Render |

### Installed Python Modules

The following versions were verified in the local virtual environment.

| Module | Version |
|---|---|
| blinker | 1.9.0 |
| certifi | 2026.11.20 |
| charset-normalizer | 3.5.3 |
| click | 8.5.1 |
| contourpy | 1.4.0 |
| cycler | 0.12.1 |
| Flask | 3.1.3 |
| Flask-WTF | 1.3.0 |
| fonttools | 4.69.1 |
| gunicorn | 27.0.1 |
| idna | 3.21 |
| itsdangerous | 2.2.0 |
| Jinja2 | 3.1.6 |
| kiwisolver | 1.5.1 |
| MarkupSafe | 3.0.4 |
| matplotlib | 3.11.2 |
| numpy | 2.5.5 |
| packaging | 26.4 |
| pillow | 13.0.0 |
| pyparsing | 3.3.3 |
| python-dateutil | 4.0.0 |
| python-dotenv | 1.2.4 |
| requests | 2.34.2 |
| tzdata | 2026.6 |
| urllib3 | 2.8.0 |
| Werkzeug | 3.1.9 |
| WTForms | 3.3.2 |

Package installer: pip 26.2.1.

Dependencies are listed in [requirements.txt](requirements.txt).

The backend, business logic, data processing and automated tests are implemented in Python. Node.js is not required.

## 5. System Architecture

FleetTrack separates presentation, routing, business logic, data processing and database operations.

```mermaid
flowchart TD
    U[Fleet Owner / Driver / Mechanic]
    H[Render Hosting]
    F[HTML / CSS / JavaScript / Jinja2]
    R[Flask Routes and REST API]
    S[Models and Services]
    P[Data Processing Pipeline]
    D[(SQLite Database)]
    E[Nager.Date External API]

    U -->|HTTPS| H
    H --> F
    F -->|HTTP Requests / JSON| R
    R --> S
    R --> P
    S -->|SQL Queries| D
    P -->|Processed Results and Logs| D
    S -->|HTTPS / JSON| E
    P --> R
```

### Architecture Resources

- [Live Architecture Page](https://cs-17-fleettrack.onrender.com/architecture/expanded)
- [Original Architecture Page](https://cs-17-fleettrack.onrender.com/architecture)
- [Architecture Documentation](docs/architecture.html)
- [Expanded Architecture Documentation](docs/architecture-expanded.html)

The architecture documentation includes system layers, deployment workflow, processing stages, runtime workflows, security considerations and responsive light/dark presentation.

## 6. Data Processing Pipeline

FleetTrack implements six processing stages for fuel and maintenance expense analytics.

```mermaid
flowchart TD
    A[Acquire: Read SQLite Records]
    B[Validate: Check Required Fields and Values]
    C[Clean: Normalize Records]
    D[Process: Calculate Expense Analytics]
    E[Store: Save Results]
    F[Serve: REST API and Visualization]
    G[(SQLite)]
    H[Pipeline Dashboard]
    M[Execution Monitor]
    X[Validation Rejections and Errors]

    G --> A
    A --> B
    B -->|Valid Records| C
    B -->|Rejected Records| X
    C --> D
    D --> E
    E --> G
    E --> F
    F --> H
    A -.-> M
    B -.-> M
    C -.-> M
    D -.-> M
    E -.-> M
    F -.-> M
    X --> M
    M --> G
```

### Pipeline Stages

| Stage | Input | Processing | Output |
|---|---|---|---|
| Acquire | Database records | Retrieve fuel and maintenance transactions, including gas station information. | Raw expense records. |
| Validate | Raw records | Check identifiers, dates, numeric values, vehicle references and gas station information. | Valid records and rejection details. |
| Clean | Valid records | Normalize formats, monetary values and gas station names. | Consistent expense records. |
| Process | Clean records | Calculate totals and expense breakdowns. | Verified analytics. |
| Store | Processed analytics | Persist results and execution history. | SQLite results and JSON execution reports. |
| Serve | Stored analytics | Prepare data for authorized API access and visualization. | Dashboard-ready results. |

### Gas Station Data Handling

The pipeline retrieves gas station information from fuel transactions, validates station names and normalizes unnecessary whitespace.

Historical records without gas station information remain valid and are preserved during processing.

Gas station price comparison is handled separately through the FuelLog model, which provides consistent comparison results for the fleet owner dashboard and RESTful API. The existing expense aggregation logic remains unchanged.

### Execute the Pipeline

```bash
python -m pipeline.run
```

### Verified Local Execution

Date: December 15, 2026.

| Metric | Result |
|---|---:|
| Successful stages | 6 |
| Failed stages | 0 |
| Fuel records | 103 |
| Maintenance records | 40 |
| Processed records | 143 |
| Rejected records | 0 |
| Fuel records with gas station information | 3 |
| Historical fuel records without gas station information | 100 |
| Total fuel consumption | 4,747.02 L |
| Fuel expenses | PHP 285,267.42 |
| Maintenance expenses | PHP 126,090.04 |
| Combined expenses | PHP 411,357.46 |
| Verified totals | True |

A verified execution completed in 12.901 milliseconds.

Execution times vary depending on the environment.

### Persistent Storage

The first verified execution produced:

| Table | Records |
|---|---:|
| pipeline_runs | 1 |
| pipeline_stage_logs | 6 |
| pipeline_results | 1 |

Subsequent executions create additional history records.

![Pipeline Execution](docs/screenshots/pipeline-results.png)

### Additional Resources

- [Pipeline Documentation](docs/pipeline.md)
- [Execution Evidence](docs/final-pipeline-run.txt)
- [Live Pipeline Page](https://cs-17-fleettrack.onrender.com/pipeline)

## 7. Python Course Topics Mapping

| Course Topic | File / Function | Application |
|---|---|---|
| Variables and data types | models/reports.py — get_fuel_performance() | Numeric expense and efficiency calculations. |
| Comments | models/reports.py, config.py | Explain implementation and configuration. |
| Input and output | scripts/create_owner.py — create_owner() | Receive administrative account information. |
| Strings and string methods | routes/auth.py | Process login information. |
| Addition, subtraction and division | models/reports.py — get_fuel_performance() | Calculate distances, costs and efficiency. |
| Multiplication | models/fuel.py — FuelLog.create() | Calculate fuel expenses. |
| Floor division | models/expenses.py — total_expenses_decimal() | Divide recursive calculations into smaller ranges. |
| Modulo | scripts/seed.py — seed_database() | Generate varied sample records. |
| Exponentiation | models/reports.py — get_fuel_performance() | Calculate variance and standard deviation using ** 2 and ** 0.5. |
| if, if-else and if-elif-else | routes/auth.py, routes/users.py | Apply authentication and role-based rules. |
| for and continue | scripts/seed.py — seed_database() | Generate records and skip existing entries. |
| while and break | services/holidays.py — check() | Search for the next suitable business day. |
| Lists, tuples and dictionaries | models/reports.py — get_summary(), get_monthly_expense_breakdown() | Organize reports and structured results. |
| Sets | routes/maintenance.py — maintenance_list() | Membership checks and filtering. |
| Functions | pipeline/acquire.py through pipeline/serve.py | Separate processing responsibilities. |
| Modules and packages | models/, routes/, services/, pipeline/ | Organize application components. |
| File input/output | database/db.py — init_db(), pipeline/store.py | Read SQL schema and write execution reports. |
| Custom exceptions | models/expenses.py — ExpenseError; services/holidays.py — HolidayError | Handle domain-specific errors. |
| try, except and else | models/expenses.py — FleetExpense.__init__() | Validate monetary values. |
| finally | routes/reports.py — encode_chart() | Ensure chart resources are released. |
| Classes and objects | models/expenses.py — FleetExpense | Represent domain expenses. |
| Constructors and instance variables | models/expenses.py — FleetExpense.__init__() | Initialize expense objects. |
| Protected attributes | models/expenses.py — FleetExpense._amount | Provide controlled subclass access. |
| Private attributes | models/expenses.py — FleetExpense.__amount | Encapsulate expense amounts. |
| Inheritance | models/expenses.py — FuelExpense, MaintenanceExpense | Extend the common expense class. |
| Method overriding | models/expenses.py — calculate_cost() | Implement subclass-specific behavior. |
| Polymorphism | models/expenses.py — total_expenses() | Process different expense types through one interface. |
| Recursion | models/expenses.py — total_expenses_decimal() | Calculate expense totals using balanced recursive subdivision. |
| Git and GitHub | Project repository | Feature branches, commits and pull requests. |

See [Python Syllabus Documentation](docs/python-syllabus.md).

### Fuel Efficiency Variation

The report model calculates population standard deviation using exponentiation.

The calculation was independently compared against Python's statistics.pstdev() using 80 qualifying efficiency readings.

| Verification | Result |
|---|---:|
| Expected standard deviation | 1.83 km/L |
| Actual standard deviation | 1.83 km/L |
| Additional automated tests | 5 passed |

## 8. RESTful API

FleetTrack provides JSON APIs using session authentication and role-based authorization.

The versioned API is available under `/api/v2`. Existing `/api` endpoints are retained for compatibility.

### Versioned Endpoints

Role abbreviations:

- O: Fleet Owner
- D: Driver
- M: Mechanic

| Method | Endpoint | Description | Request Body | Sample Response Data | Role |
|---|---|---|---|---|---|
| GET | /api/v2/health | Service health | None | Health status | Public |
| GET | /api/v2/vehicles | List authorized vehicles | None | Vehicle collection | O, D, M |
| GET | /api/v2/vehicles/{id} | Vehicle details | None | Vehicle object | O, D, M |
| GET | /api/v2/fuel-logs | List fuel transactions | None | Fuel collection with gas station information | O, D |
| GET | /api/v2/fuel-logs/{id} | Fuel transaction details | None | Fuel record with gas station information | O, D |
| GET | /api/v2/fuel-stations/comparison | Compare recorded fuel prices by station and fuel type | None | Ranked gas station prices and transaction dates | O |
| GET | /api/v2/maintenance-schedules | List schedules | None | Schedule collection | O, M |
| GET | /api/v2/maintenance-schedules/{id} | Schedule details | None | Schedule object | O, M |
| GET | /api/v2/maintenance-records | List completed services | None | Maintenance collection | O, M |
| GET | /api/v2/maintenance-records/{id} | Service details | None | Maintenance object | O, M |
| GET | /api/v2/reports/summary | Expense summary | None | Expense totals | O |
| GET | /api/v2/reports/monthly | Monthly analytics | None | Monthly breakdown | O |
| GET | /api/v2/reports/vehicles | Vehicle analytics | None | Vehicle breakdown | O |
| GET | /api/v2/pipeline/latest | Latest execution | None | Run status and stages | O |
| GET | /api/v2/pipeline/results | Processed analytics | None | Verified results | O |
| POST | /api/v2/pipeline/run | Execute pipeline | None; CSRF token required | Execution result | O |
| GET | /api/v2/holidays/details/{year} | Holiday information | None | Holiday data | O, M |

Driver access is restricted to authorized vehicles and applicable fuel records.

### Legacy and Operational Endpoints

| Method | Endpoint | Description | Request Body | Response | Role |
|---|---|---|---|---|---|
| GET | /api/vehicles | List vehicles | None | Vehicle records | O, D, M |
| POST | /api/vehicles | Create vehicle | Vehicle information | Created vehicle result | O |
| GET | /api/vehicles/{id} | Retrieve vehicle | None | Vehicle information | O, D, M |
| PUT | /api/vehicles/{id} | Update vehicle | Updated vehicle information | Update result | O |
| DELETE | /api/vehicles/{id} | Delete vehicle | None | Deletion result | O |
| GET | /api/fuel-logs | Retrieve fuel logs | None | Fuel records | O, D |
| POST | /api/fuel-logs | Create fuel log | Vehicle, date, odometer, liters, price and gas station | Creation result | O, D |
| GET | /api/maintenance | Retrieve schedules | None | Maintenance records | O, M |
| POST | /api/maintenance | Create schedule | Vehicle and maintenance details | Creation result | O, M |
| GET | /api/reports | Retrieve reports | None | Report data | O |
| GET | /api/holidays/{year} | Retrieve holidays | None | Holiday records | O, M |
| GET | /api/holidays/check | Check a date | None | Holiday advisory | O, M |
| GET | /api/pipeline/latest | Retrieve execution | None | Execution data | O |
| GET | /api/pipeline/results | Retrieve analytics | None | Analytics data | O |
| POST | /api/pipeline/run | Execute pipeline | None; CSRF token required | Execution result | O |

See the API documentation for exact payload fields and additional endpoints.

### Gas Station Comparison API

Endpoint: `GET /api/v2/fuel-stations/comparison`

Access: Authenticated Fleet Owners only.

The endpoint returns the latest recorded price for each gas station and fuel type, ordered by fuel type and ascending price.

Example response using local demonstration records:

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

#### Gas Station Field Validation

- Field name: `gas_station`
- Data type: String
- Required for new fuel transactions.
- Maximum length: 100 characters.
- Empty and whitespace-only values are rejected.
- Unnecessary whitespace is normalized.
- Historical records may contain null values.
- Records without gas station information are excluded from price comparisons.

The `total_stations` field represents the number of station and fuel-type combinations returned.

The endpoint returns HTTP 401 for unauthenticated requests and HTTP 403 for unauthorized user roles.

The comparison uses stored fuel transaction prices rather than live gas station prices.

### Example Versioned Success Response

```json
{
  "success": true,
  "message": "Request successful.",
  "data": {}
}
```

The data object depends on the requested resource.

### Example Error Response

```json
{
  "success": false,
  "message": "Resource not found.",
  "error": {
    "code": "RESOURCE_NOT_FOUND"
  }
}
```

### HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Invalid input |
| 401 | Authentication required |
| 403 | Access forbidden |
| 404 | Resource not found |
| 405 | Method not allowed |
| 409 | Resource or execution conflict |
| 500 | Internal server error |
| 503 | Service unavailable |

### API Security

- Session-based authentication.
- Role-based authorization.
- Driver-specific resource restrictions.
- CSRF protection for state-changing requests.
- Server-side input validation.
- Structured error responses in the versioned API.
- No-store caching policy for protected responses.

### API Resources

- [Legacy API Documentation](docs/api.md)
- [Versioned API Documentation](docs/api-v2.md)
- [Live Health Endpoint](https://cs-17-fleettrack.onrender.com/api/v2/health)

## 9. External API Integration

FleetTrack integrates Nager.Date to retrieve Philippine public holidays.

| Property | Details |
|---|---|
| API Name | Nager.Date |
| Website | https://date.nager.at/ |
| Endpoint | https://date.nager.at/api/v3/PublicHolidays/{year}/PH |
| Purpose | Maintenance holiday advisories |
| API Key | Not required |
| HTTP Client | Python Requests |
| Connection Timeout | 3 seconds |
| Read Timeout | 5 seconds |
| Cache | SQLite |
| Cache Duration | 24 hours |

### Integration Workflow

```mermaid
flowchart TD
    A[Maintenance Advisory Request]
    B{Fresh Cache Available?}
    C[Return Cached Holidays]
    D[Request Nager.Date]
    E{Valid Response?}
    F[Validate and Store Cache]
    G{Previous Cache Available?}
    H[Return Stale Cache with Advisory]
    I[Show Friendly Unavailable Message]
    J[Display Maintenance Advisory]

    A --> B
    B -->|Yes| C
    B -->|No| D
    D --> E
    E -->|Yes| F
    E -->|No| G
    G -->|Yes| H
    G -->|No| I
    C --> J
    F --> J
    H --> J
    I --> J
```

### Reliability

- Requests use explicit timeouts.
- External responses are validated.
- Cached information reduces repeated requests.
- Previously cached information may be used during provider outages.
- Friendly failure messages are displayed when information is unavailable.
- Automated tests mock external HTTP requests.

Holiday advisories are informational and do not automatically reschedule maintenance.

### Payment Integration

Not applicable.

FleetTrack records operational expenses but does not collect money or process online payments.

See [External API Documentation](docs/external-api.md).

## 10. Installation and Local Execution

### Prerequisites

- Python 3.11 or newer.
- Git.
- A terminal or PowerShell.
- A modern web browser.

The verified local environment uses Python 3.14.7.

### Step 1: Clone the Repository

```powershell
git clone https://github.com/delallarteangelo/CS-17-FleetTrack.git
cd CS-17-FleetTrack
```

### Step 2: Create a Virtual Environment

```powershell
py -m venv .venv
```

### Step 3: Activate the Environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
python -m pip install -r requirements.txt
python -m pip list
python -m pip check
```

### Step 5: Configure Environment Variables

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Generate a secure secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Replace the placeholder SECRET_KEY in .env with the generated value.

Use COOKIE_SECURE=False for local HTTP development.

Do not commit the .env file.

### Step 6: Initialize and Seed the Database

```bash
python -m scripts.seed
```

Follow the prompts when additional demonstration owner accounts are created.

### Step 7: Execute Automated Tests

```bash
python -m unittest discover -s tests -v
```

### Step 8: Run the Processing Pipeline

```bash
python -m pipeline.run
```

### Step 9: Start the Flask Server

```bash
python -m flask --app app run --host 127.0.0.1 --port 5001
```

Open:

http://127.0.0.1:5001/

## 11. Environment Variables

| Variable | Required | Description |
|---|---|---|
| SECRET_KEY | Yes | Secret used to protect sessions and CSRF tokens. |
| COOKIE_SECURE | No | Controls whether session cookies require HTTPS. |
| DATABASE_PATH | No | Overrides the default SQLite database location. |

### Local Configuration

- SECRET_KEY: Generate a unique random secret.
- COOKIE_SECURE: False.
- DATABASE_PATH: Optional; defaults to database/fleettrack.db.

### Production Configuration

- Use a separate production secret.
- Set COOKIE_SECURE=True when using HTTPS.
- Configure a database location appropriate for the hosting environment.

See [.env.example](.env.example).

## 12. Database Setup and Sample Data

FleetTrack uses SQLite with foreign key enforcement, relational tables and schema migrations.

### Database Relationships

```mermaid
erDiagram
    USERS ||--o{ VEHICLE_ASSIGNMENTS : receives
    VEHICLES ||--o{ VEHICLE_ASSIGNMENTS : assigned
    VEHICLES ||--o{ FUEL_LOGS : records
    VEHICLES ||--o{ MAINTENANCE_SCHEDULES : requires
    VEHICLES ||--o{ MAINTENANCE_RECORDS : receives
    MAINTENANCE_SCHEDULES ||--o{ MAINTENANCE_RECORDS : generates
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ FUEL_LOGS : creates
    PIPELINE_RUNS ||--o{ PIPELINE_STAGE_LOGS : contains
    PIPELINE_RUNS ||--o| PIPELINE_RESULTS : produces
```

The holiday_cache table stores external holiday information independently.

### Gas Station Schema Enhancement

The fuel_logs table includes a gas_station column introduced through a backward-compatible database migration.

| Column | Data Type | Constraint |
|---|---|---|
| gas_station | TEXT | Nullable for historical records |

Existing databases are automatically updated during application initialization.

New and edited fuel transactions require a valid gas station name containing no more than 100 characters.

Historical records remain unchanged and are excluded from gas station price comparisons until station information is provided.

### Database Resources

- [Database Schema](database/schema.sql)
- [Database Initialization](database/db.py)
- [Database Migrations](database/migrations.py)
- [Seed Script](scripts/seed.py)

### Sample User Accounts

Verified local database counts:

| User Role | Sample Accounts |
|---|---:|
| Fleet Owner | 20 |
| Driver | 20 |
| Mechanic | 20 |
| Total | 60 |

### Main Table Records

| Table | Original Seed Dataset | Current Local Records |
|---|---:|---:|
| users | 60 | 60 |
| vehicles | 20 | 20 |
| fuel_logs | 100 | 103 |
| maintenance_schedules | 40 | 40 |
| maintenance_records | 40 | 40 |
| vehicle_assignments | 20 | 20 |
| audit_logs | 79 | 87 |
| **Total** | **359** | **370** |

The current local database contains 100 historical fuel records and three demonstration fuel transactions with gas station information.

Pipeline history and external API cache records are generated through system operations and are excluded from the business-record counts.

### Repeatable Seed Script

```bash
python -m scripts.seed
```

The seed script creates fictional demonstration records, hashes passwords and preserves matching existing records.

Two consecutive local executions produced identical sample record counts.

Additional owner accounts are created only through local demonstration seeding. Normal application account creation remains owner-controlled.

### Gas Station Seed Verification

The updated seed script assigns fictional gas station names to generated fuel transactions.

An isolated database test was successfully completed on December 15, 2026.

| Verification | Result |
|---|---:|
| Fleet owners | 20 |
| Drivers | 20 |
| Mechanics | 20 |
| Vehicles | 20 |
| Fuel logs | 100 |
| Fuel logs with gas station information | 100 |
| Distinct gas station brands | 10 |
| Maintenance schedules | 40 |
| Maintenance records | 40 |
| Vehicle assignments | 20 |
| Audit logs | 79 |
| Total business records | 359 |
| Database integrity | OK |
| Foreign key violations | 0 |

The isolated test confirmed that gas station price comparisons work with generated records without modifying the original project database.

Generated station names and prices are synthetic demonstration data and do not represent actual market prices.

### Demonstration Accounts

| Role | Local Demo Email |
|---|---|
| Fleet Owner | owner@example.com |
| Additional Fleet Owner | fleet_owner01@example.com |
| Driver | driver01@example.com |
| Mechanic | mechanic01@example.com |

Use the local seed credentials or obtain temporary demonstration credentials from the project team.

Production credentials must not be published in the repository.

### Database Integrity Verification

| Check | Result |
|---|---|
| SQLite integrity check | OK |
| Foreign key violations | 0 |
| Repeatable sample data generation | Passed |

The original sample dataset was verified on December 11, 2026. Gas station migration, isolated seed testing and restoration of the original database were verified on December 15, 2026.

Deployed database counts must be verified separately.

## 13. Automated Testing

FleetTrack uses Python's built-in unittest framework.

### Run All Tests

```bash
python -m unittest discover -s tests -v
```

### Test Coverage Areas

- Authentication and authorization.
- User management and role restrictions.
- Vehicle management and assignments.
- Fuel input validation and calculations.
- Gas station input validation and whitespace normalization.
- Gas station information persistence.
- Latest recorded fuel price comparison.
- Separate gas station rankings by fuel type.
- Case-insensitive gas station grouping.
- Equal-price handling and empty comparison results.
- Historical fuel record compatibility.
- Gas station API authentication and authorization.
- Gas station data acquisition, validation and cleaning.
- Maintenance schedules and service records.
- Database integrity.
- Expense classes and recursive calculations.
- Fuel efficiency variation.
- Pipeline stages and execution persistence.
- REST API responses and error handling.
- Mocked external API requests and caching.
- Search, filtering, sorting and pagination.
- AI Slop versus engineered feature behavior.
- Application integration and navigation.

### Verified Results

Date: December 15, 2026.

| Metric | Result |
|---|---:|
| Previous automated tests | 193 |
| Additional gas station-related tests | 18 |
| Total tests | 211 |
| Passed | 211 |
| Failed | 0 |
| Test pass rate | 100% |
| Recorded execution time | 19.801 seconds |

The pass rate describes the executed tests, not source code coverage.

![Automated Test Results](docs/screenshots/test-results.png)

### Manual Feature Verification

| Test Scenario | Result |
|---|---|
| Record fuel transactions with gas station information | Passed |
| Display gas station names in fuel records | Passed |
| Edit gas station information | Passed |
| Search fuel records by gas station | Passed |
| Identify the cheapest recorded gas station | Passed |
| Update dashboard after editing fuel records | Passed |
| Display comparison on a mobile dashboard | Passed |
| Preserve historical fuel records | Passed |
| Generate gas station information through isolated seeding | Passed |
| Restore the original database | Passed |
| SQLite database integrity | Passed |
| Foreign key integrity | Passed |

All results were verified in the local development environment. Production deployment verification is performed separately.

### Testing Evidence

- [Complete Test Output](docs/test-results.txt)
- [Testing Documentation](docs/testing.md)
- [Automated Tests](tests/)

## 14. Deployment

### Hosting Platform

Render

### Live URL

https://cs-17-fleettrack.onrender.com/

### Deployment Workflow

```mermaid
flowchart LR
    A[Local Development]
    B[Automated Testing]
    C[Git Feature Branches]
    D[GitHub Pull Requests]
    E[Main Branch]
    F[Render Build and Deployment]
    G[Live Flask Application]

    A --> B --> C --> D --> E --> F --> G
```

### Deployment Configuration Guide

1. Push the tested application to GitHub.
2. Create or configure a Render Python web service.
3. Connect the GitHub repository.
4. Select the main branch.
5. Configure the build command.
6. Configure the production start command.
7. Set the required environment variables.
8. Deploy and verify the application.

Recommended build command:

```bash
pip install -r requirements.txt
```

Recommended start command:

```bash
gunicorn app:app
```

### Hosting Limitations

Render free-tier services may experience cold starts after inactivity.

Free-tier local filesystem storage is not guaranteed to survive restarts or redeployments. This is important because FleetTrack uses SQLite.

A persistent database strategy is necessary for durable production records.

### Deployment Verification Status

- Live application URL available.
- Local automated tests passed.
- Local sample data verified.
- Local processing pipeline verified.
- Latest deployed revision and deployed sample counts require final verification.

The local seed script is intentionally restricted from running on Render.

## 15. AI Slop vs. Engineered Comparison

FleetTrack includes an AI-generated fuel logging prototype and an engineered implementation.

The prototype is retained separately for educational comparison and is not publicly deployed as a standalone application.

### Original Prototype Prompt

Create a simple vehicle fuel logging feature using Python Flask and HTML. Allow users to enter the vehicle name, transaction date, odometer reading, fuel liters, and price per liter. Automatically calculate the total fuel expense and display the records in a table. Include a simple responsive interface.

### Desktop Comparison

| AI Slop | Engineered |
|---|---|
| ![AI Slop Desktop](docs/screenshots/ai-slop/desktop.png) | ![Engineered Desktop](docs/screenshots/engineered/desktop.png) |

### Mobile Comparison

| AI Slop | Engineered |
|---|---|
| ![AI Slop Mobile](docs/screenshots/ai-slop/mobile.png) | ![Engineered Mobile](docs/screenshots/engineered/mobile.png) |

### Feature Comparison

| Criterion | AI Slop | Engineered |
|---|---|---|
| Code structure | Single-file prototype with mixed responsibilities. | Organized routes, models, services and templates. |
| Readability | Basic implementation with limited separation. | Named functions and modular responsibilities. |
| Validation | Limited input checking. | Server-side validation of required fields, numeric values and vehicle access. |
| Error handling | Invalid input may cause unhandled errors. | Controlled validation responses and exception handling. |
| Security | No authentication or role restrictions. | Authentication, authorization, hashed passwords and CSRF protection. |
| Accessibility | Basic form interface. | Improved labels, feedback and interface organization. |
| Responsiveness | Basic responsive presentation. | Dedicated desktop and mobile layouts. |
| Performance | In-memory storage with limited scalability. | Structured database operations and reusable business logic. |
| Gas station recording | Not supported. | Records gas station names and branches for fuel transactions. |
| Gas station validation | Not supported. | Required station information with length validation and whitespace normalization. |
| Fuel price comparison | Not supported. | Compares the latest recorded prices by gas station and fuel type. |
| Cost-saving analysis | Not supported. | Identifies the cheapest recorded station and potential savings per liter. |
| Historical data compatibility | No persistent database migration. | Preserves existing fuel records through backward-compatible schema migration. |
| Dashboard integration | Basic fuel recording interface. | Responsive gas station price comparison with ranked prices and transaction dates. |
| Tests | Passed 1 of 13 comparison scenarios. | Passed 13 of 13 comparison scenarios. |
| Documentation | Minimal standalone prototype. | API, architecture, pipeline and testing documentation. |

Performance differences are architectural observations rather than measured speed benchmarks.

Accessibility observations are based on interface review rather than a formal accessibility certification.

The gas station-related criteria represent post-defense enhancements implemented following the panel's recommendation.

These enhancements were verified through additional automated tests and manual feature testing. They are not included in the original 13 comparative test scenarios.

The original AI-generated prototype remains unchanged to preserve the baseline comparison.

### Comparative Test Results

| Implementation | Passed | Failed | Pass Rate |
|---|---:|---:|---:|
| AI Slop | 1 | 12 | 7.69% |
| Engineered | 13 | 0 | 100% |

The engineered implementation passed 12 additional behavioral scenarios.

### Run Comparison Tests

```bash
python -m unittest discover -s tests -p "test_fuel_comparison.py" -v
```

### Comparison Resources

- [AI Slop Prototype](ai-slop/)
- [Comparison Documentation](docs/comparison.md)
- [Fuel Comparison Documentation](docs/fuel-comparison.md)
- [Live Compare Page](https://cs-17-fleettrack.onrender.com/compare)

## 16. AI Usage Disclosure

AI assistance was used during project development to support implementation, troubleshooting, testing and documentation.

| Tool | Purpose |
|---|---|
| ChatGPT | Requirements analysis, Python implementation assistance, debugging, pipeline design, automated test development and documentation. |

AI-assisted work was reviewed and tested through local execution and automated tests.

The AI-generated prototype is preserved separately to demonstrate the difference between an initial generated solution and an engineered application.

No additional AI tools or specialized design skills are claimed without confirmation from the project members.

## 17. Contributors

| Member | GitHub Username | Project Contribution |
|---|---|---|
| Angelo V. Dela Llarte | [delallarteangelo](https://github.com/delallarteangelo) | Project leadership, core application foundation and system information. |
| Ma. Jamaica Lj J. Lago | [mjamaicalj](https://github.com/mjamaicalj) | Fleet operations, maintenance features and holiday advisory integration. |
| Jhasmine M. Aquino | [aquinojhasmine5-sudo](https://github.com/aquinojhasmine5-sudo) | Processing pipeline, REST API and application integration. |

### Feature Branches

| Branch | Contribution |
|---|---|
| feature/core-foundation | Core application foundation |
| feature/fleet-operations | Fleet operations and holiday advisory |
| feature/pipeline-api-integration | Processing pipeline and API integration |

The three feature branches were integrated into the main branch through pull requests.

---

FleetTrack — CS-17

ELEC4 Python Case Study Project

Pangasinan State University

Academic Year 2026–2027
