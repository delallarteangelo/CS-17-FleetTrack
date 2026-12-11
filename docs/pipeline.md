
# FleetTrack Data Processing Pipeline

## 1. Overview

FleetTrack implements a six-stage data processing pipeline that transforms vehicle fuel transactions and maintenance records into verified financial analytics.

The pipeline is implemented in Python and integrated with Flask and SQLite. It supports command-line execution, persistent execution history, stage-level monitoring, error handling, JSON exports, and a web-based monitoring dashboard.

### Objectives

- Retrieve existing fleet expense records.
- Validate data integrity before processing.
- Normalize inconsistent data formats.
- Calculate accurate financial analytics.
- Persist processed results and execution logs.
- Provide verified analytics for visualization.

## 2. Pipeline Architecture

```mermaid
flowchart TD
    DB[(FleetTrack SQLite Database)]

    A["1. Acquire"]
    B["2. Validate"]
    C["3. Clean"]
    D["4. Process"]
    E["5. Store"]
    F["6. Serve"]

    R[(Pipeline Results)]
    L[(Execution and Stage Logs)]
    J[JSON Exports]
    W[Pipeline Dashboard]
    M[Pipeline Monitor]
    X[Failure Handling]

    DB --> A
    A --> B
    B --> C
    C --> D
    D --> E
    E --> R
    E --> J
    R --> F
    F --> W

    M -. Monitors .-> A
    M -. Monitors .-> B
    M -. Monitors .-> C
    M -. Monitors .-> D
    M -. Monitors .-> E
    M -. Monitors .-> F

    M --> L
    M -->|Execution failure| X
    X -->|Record failure| L
    X -->|Remove failed analytics| R

    classDef source fill:#334155,color:#fff,stroke:#64748b
    classDef stage fill:#1d4ed8,color:#fff,stroke:#60a5fa
    classDef storage fill:#166534,color:#fff,stroke:#4ade80
    classDef output fill:#6d28d9,color:#fff,stroke:#a78bfa
    classDef failure fill:#991b1b,color:#fff,stroke:#f87171

    class DB source
    class A,B,C,D,E,F stage
    class R,L,J storage
    class W,M output
    class X failure
```

## 3. Pipeline Stage Responsibilities

| Stage | Python Module | Input | Output |
| --- | --- | --- | --- |
| Acquire | `pipeline/acquire.py` | SQLite fleet records | Raw fuel and maintenance records |
| Validate | `pipeline/validate.py` | Raw records | Valid records and rejection details |
| Clean | `pipeline/clean.py` | Valid records | Standardized expense records |
| Process | `pipeline/process.py` | Standardized records | Financial analytics |
| Store | `pipeline/store.py` | Processed analytics | SQLite results and JSON exports |
| Serve | `pipeline/serve.py` | Stored analytics | Verified analytics for consumption |

### 3.1 Acquire

The Acquire stage retrieves data from the existing SQLite database.

Data sources:

- `fuel_logs`
- `maintenance_records`
- `vehicles`

Database rows are converted into Python dictionaries. Vehicle identifiers are collected into a set for efficient membership validation.

The stage also calculates the total number of acquired expense records.

### 3.2 Validate

The Validate stage checks the integrity of acquired records.

Validation rules include:

- Record identifiers must be positive integers.
- Vehicle identifiers must reference existing vehicles.
- Transaction and service dates must use valid ISO date formats.
- Numeric values must be finite.
- Odometer readings must be non-negative.
- Fuel quantities, prices, and total costs must be positive.
- Maintenance costs must be non-negative.
- Maintenance names must not be empty.
- Duplicate record identifiers within each record category are rejected.

Invalid records are excluded from subsequent processing.

Rejection details include the record category, record identifier, and validation error.

### 3.3 Clean

The Clean stage converts valid fuel and maintenance records into a consistent expense structure.

Cleaning operations include:

- Removing unnecessary whitespace.
- Normalizing optional text fields.
- Standardizing expense dates and descriptions.
- Converting numeric values into consistent formats.
- Rounding monetary amounts to two decimal places.
- Sorting records by date, vehicle, category, and identifier.

The original fleet database records are not modified during cleaning.

### 3.4 Process

The Process stage transforms standardized records into financial analytics.

Calculated analytics include:

- Total fuel expenses.
- Total maintenance expenses.
- Combined fleet expenses.
- Total fuel consumption.
- Expense distribution percentages.
- Monthly expense summaries.
- Vehicle-level expense summaries.
- Processed record counts.

Python's Decimal type is used during monetary calculations to reduce floating-point rounding errors.

Expense calculations use object-oriented programming and polymorphism through the shared `services.expenses.Expense` abstraction with `RecordedFuelExpense` and `MaintenanceExpense` implementations; the original `models.expenses` classes remain available to existing reports.

Combined expenses are calculated recursively and compared against iterative expense totals.

A mismatch causes the processing stage to fail.

### 3.5 Store

The Store stage persists processed analytics in SQLite and generates a JSON export.

Before storage, the stage checks:

- Required analytics fields.
- Record count validity.
- Summary consistency.
- Verified expense totals.

Each database-backed execution has a unique run identifier.

JSON files are written using temporary files and atomic file replacement to reduce the risk of partially written exports.

SQLite is the primary source of pipeline analytics. JSON files are retained as secondary exports.

### 3.6 Serve

The Serve stage retrieves and validates stored analytics.

Database retrieval uses the exact pipeline run identifier.

Validation includes:

- Supported schema version.
- Required analytics fields.
- Required summary fields.
- Record count consistency.
- Verified expense totals.
- Matching execution identifier.

Unfinished executions are restricted from normal dashboard retrieval.

The internal pipeline runner can explicitly retrieve running analytics to verify the Store stage before finalization.

JSON retrieval remains available for backward compatibility.

The owner-only REST endpoints `GET /api/pipeline/latest` and `GET /api/pipeline/results` expose finalized executions and verified analytics. Both return JSON and use session authorization.

## 4. Object-Oriented Programming

The pipeline integrates reusable expense-processing classes.

| Class | Responsibility |
| --- | --- |
| `FleetExpense` | Shared abstract base class for recorded expenses |
| `FuelExpense` | Represents a recorded fuel expense |
| `MaintenanceExpense` | Represents a recorded maintenance expense |
| `PipelineMonitor` | Tracks execution and stage metrics |
| `PipelineRepository` | Manages pipeline database persistence |

Object-oriented concepts demonstrated include:

- Abstraction
- Encapsulation
- Inheritance
- Polymorphism
- Protected attributes
- Private attributes
- Abstract methods
- Properties

### Recursive Processing

The `calculate_recursive_total()` function calculates combined expenses using a divide-and-conquer recursive approach.

The recursive calculation includes base cases for empty collections and individual expense objects.

Recursive results are compared with iterative calculations to verify consistency.

## 5. Database Persistence

The pipeline uses three dedicated SQLite tables.

| Table | Purpose |
| --- | --- |
| `pipeline_runs` | Stores execution identifiers, timestamps, duration, status, and errors |
| `pipeline_stage_logs` | Stores individual stage metrics and execution results |
| `pipeline_results` | Stores processed analytics associated with an execution |

Each execution can have multiple stage logs and one analytics snapshot.

Foreign key constraints associate stage logs and analytics with their corresponding execution.

Successful executions retain their analytics.

Failed executions retain their execution history and stage logs, while their incomplete SQLite analytics are removed.

Previous successful executions remain available for historical retrieval.

## 6. File Handling

The pipeline also generates JSON files.

| File | Purpose |
| --- | --- |
| `pipeline/output/latest_results.json` | Latest exported analytics |
| `pipeline/output/latest_execution.json` | Latest exported execution report |
| `pipeline/output/history/<run_id>.json` | Historical execution report |

File handling demonstrates:

- Reading files.
- Writing files.
- JSON serialization and deserialization.
- UTF-8 encoding.
- Directory creation.
- Temporary file management.
- Atomic file replacement.
- Exception handling.
- Resource cleanup.

Generated pipeline output files are excluded from Git version control.

## 7. Pipeline Monitoring

The PipelineMonitor class records execution-level and stage-level information.

### Execution Metrics

- Unique execution identifier.
- Execution start and finish timestamps.
- Total execution duration.
- Execution status.
- Successful stage count.
- Failed stage count.
- Execution error information.

### Stage Metrics

- Stage name.
- Input record count.
- Output record count.
- Rejected record count.
- Start and finish timestamps.
- Execution duration in milliseconds.
- Stage status.
- Error information.

Execution timestamps are recorded in UTC.

Stage execution durations are measured using Python's performance counter.

## 8. Exception Handling

The pipeline uses custom exceptions defined in `services/exceptions.py`.

Relevant exception classes include:

- `FleetTrackError`
- `DataValidationError`
- `InvalidExpenseError`
- `PipelineError`

When an execution stage fails:

1. The monitor records the stage failure.
2. Remaining stages are not executed.
3. The execution is finalized as failed.
4. Execution logs are persisted.
5. Incomplete SQLite analytics are removed.
6. Previous successful analytics remain available.

The command-line runner returns a nonzero exit code when execution fails.

## 9. Command-Line Execution

Run the following command from the FleetTrack project root with the Python virtual environment activated:

```bash
python -m pipeline.run
```

The command executes all six pipeline stages sequentially.

The terminal displays:

- Execution identifier.
- Execution status.
- Stage input and output counts.
- Rejected record counts.
- Stage execution durations.
- Financial analytics.
- Expense verification results.

### Exit Codes

| Exit Code | Meaning |
| --- | --- |
| 0 | Successful execution |
| 1 | Failed execution or execution error |

In Windows PowerShell, the exit code can be checked using:

```powershell
$LASTEXITCODE
```

## 10. Pipeline Dashboard

The Pipeline dashboard is available at:

```text
/pipeline
```

The dashboard is restricted to authorized fleet owners.

It displays:

- Latest finalized execution status.
- Six-stage pipeline workflow.
- Processed record count.
- Successful stage count.
- Rejected record count.
- Stage execution metrics.
- Financial analytics.
- Expense distribution visualization.
- Execution identifier and timestamps.
- Failure information when applicable.

The dashboard renders SQLite-backed information on the server and refreshes it through the two owner-only REST endpoints. An owner can run the pipeline using the CSRF-protected Run Pipeline button, or execute `python -m pipeline.run`. The page is available through System Information > Data Pipeline in the sidebar for fleet owners, or directly at `/pipeline`.

It does not depend on the latest JSON export files.

The interface supports desktop and mobile layouts.

## 11. Verification

See `docs/test-results.txt` and `docs/merge-notes.md` for the actual merged-project test and execution results. The active database is from FleetTrack (5), so donor execution metrics are not reused.

## 12. Testing

Run `python -m unittest discover -s tests -v`. Tests use temporary SQLite databases and temporary JSON output directories, leaving the submitted records intact.

## 13. Known Limitations

- The run is synchronous; simultaneous runs and abrupt process termination have not been fully tested.
- SQLite and filesystem exports do not share a single atomic transaction. SQLite is authoritative; JSON exports are secondary.
- Execution timestamps are in UTC.
- External service availability, hosted deployment and GitHub history are not independently verified.

## 14. Source Code Organization

```text
pipeline/
    __init__.py
    acquire.py
    validate.py
    clean.py
    process.py
    store.py
    serve.py
    monitor.py
    repository.py
    run.py
    output/
        latest_results.json
        latest_execution.json
        history/

services/
    exceptions.py
    expenses.py
    analytics.py

database/
    schema.sql
    db.py
    migrations.py

routes/
    pipeline.py

templates/
    pipeline.html

docs/
    pipeline.md
```

## 15. Conclusion

The FleetTrack data processing pipeline provides a structured approach to acquiring, validating, cleaning, processing, storing, and serving fleet expense information.

The implementation combines Python programming concepts, object-oriented design, recursive calculations, database persistence, file handling, exception management, and execution monitoring.

The pipeline supports repeatable financial analysis while preserving historical executions and handling controlled processing failures.

## Final daw patch integration

The owner-only `POST /api/pipeline/run` (also `/api/v2/pipeline/run`) executes the same pipeline as the browser form and CLI. Send a valid session cookie and CSRF header. A successful response contains the execution and analytics. Acquisition retains a transactionally consistent source snapshot; Serve rechecks monetary and record-count invariants rather than trusting `totals_verified` alone. `PIPELINE_OUTPUT_DIR` remains available for test isolation.

Verified snapshot: 141 expense records (100 fuel and 41 completed maintenance), 0 rejected, six successful stages, fuel PHP 279,173.17, maintenance PHP 127,684.28, combined PHP 406,857.45.
