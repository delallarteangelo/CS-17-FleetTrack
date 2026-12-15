
CREATE TABLE IF NOT EXISTS users (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    full_name TEXT NOT NULL,

    email TEXT NOT NULL UNIQUE,

    password_hash TEXT NOT NULL,

    role TEXT NOT NULL
        CHECK(role IN ('fleet_owner', 'driver', 'mechanic')),

    is_active INTEGER NOT NULL DEFAULT 1
        CHECK(is_active IN (0, 1)),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

);

CREATE INDEX IF NOT EXISTS idx_users_email
ON users(email);

CREATE INDEX IF NOT EXISTS idx_users_role
ON users(role);


CREATE TABLE IF NOT EXISTS vehicles (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    vehicle_name TEXT NOT NULL,

    plate_number TEXT NOT NULL UNIQUE,

    vehicle_type TEXT NOT NULL,

    make_model TEXT NOT NULL,

    year INTEGER NOT NULL,

    fuel_type TEXT NOT NULL,

    current_odometer REAL NOT NULL DEFAULT 0,

    status TEXT NOT NULL DEFAULT 'Active'
        CHECK(status IN ('Active', 'Inactive', 'Under Maintenance')),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

);

CREATE INDEX IF NOT EXISTS idx_vehicles_plate
ON vehicles(plate_number);

CREATE INDEX IF NOT EXISTS idx_vehicles_status
ON vehicles(status);



CREATE TABLE IF NOT EXISTS fuel_logs (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    vehicle_id INTEGER NOT NULL,

    transaction_date DATE NOT NULL,

    odometer_reading REAL NOT NULL,

    fuel_liters REAL NOT NULL,

    price_per_liter REAL NOT NULL,

    gas_station TEXT,

    total_cost REAL NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (vehicle_id)
        REFERENCES vehicles(id)
);

CREATE INDEX IF NOT EXISTS idx_fuel_vehicle
ON fuel_logs(vehicle_id);

CREATE INDEX IF NOT EXISTS idx_fuel_date
ON fuel_logs(transaction_date);



CREATE TABLE IF NOT EXISTS maintenance_schedules (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    vehicle_id INTEGER NOT NULL,

    maintenance_name TEXT NOT NULL,

    schedule_type TEXT NOT NULL
        CHECK(schedule_type IN ('mileage', 'date')),

    last_service_date DATE,

    last_service_odometer REAL,

    interval_km REAL,

    interval_days INTEGER,

    next_due_date DATE,

    next_due_odometer REAL,

    estimated_cost REAL DEFAULT 0,

    notes TEXT,

    status TEXT DEFAULT 'Active'
        CHECK(status IN ('Active', 'Completed', 'Cancelled')),

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (vehicle_id)
        REFERENCES vehicles(id)
);

CREATE INDEX IF NOT EXISTS idx_maintenance_vehicle
ON maintenance_schedules(vehicle_id);

CREATE INDEX IF NOT EXISTS idx_maintenance_due_date
ON maintenance_schedules(next_due_date);


-- ==========================================
-- MAINTENANCE SERVICE HISTORY
-- ==========================================

CREATE TABLE IF NOT EXISTS maintenance_records (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    vehicle_id INTEGER NOT NULL,

    schedule_id INTEGER,

    maintenance_name TEXT NOT NULL,

    service_date DATE NOT NULL,

    odometer_reading REAL NOT NULL
        CHECK (odometer_reading >= 0),

    actual_cost REAL NOT NULL DEFAULT 0
        CHECK (actual_cost >= 0),

    service_provider TEXT,

    remarks TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (vehicle_id)
        REFERENCES vehicles(id),

    FOREIGN KEY (schedule_id)
        REFERENCES maintenance_schedules(id)
        ON DELETE SET NULL

);

CREATE INDEX IF NOT EXISTS idx_service_vehicle
ON maintenance_records(vehicle_id);

CREATE INDEX IF NOT EXISTS idx_service_date
ON maintenance_records(service_date);


-- ==========================================
-- VEHICLE USER ASSIGNMENTS
-- ==========================================

CREATE TABLE IF NOT EXISTS vehicle_assignments (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL,

    vehicle_id INTEGER NOT NULL,

    assigned_by INTEGER,

    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(user_id, vehicle_id),

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    FOREIGN KEY (vehicle_id)
        REFERENCES vehicles(id)
        ON DELETE CASCADE,

    FOREIGN KEY (assigned_by)
        REFERENCES users(id)
        ON DELETE SET NULL

);

CREATE INDEX IF NOT EXISTS idx_assignment_user
ON vehicle_assignments(user_id);

CREATE INDEX IF NOT EXISTS idx_assignment_vehicle
ON vehicle_assignments(vehicle_id);


-- ==========================================
-- USER ACTIVITY AUDIT LOGS
-- ==========================================

CREATE TABLE IF NOT EXISTS audit_logs (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER,

    action TEXT NOT NULL,

    module TEXT NOT NULL,

    target_id INTEGER,

    description TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE SET NULL

);

CREATE INDEX IF NOT EXISTS idx_audit_user
ON audit_logs(user_id);

CREATE INDEX IF NOT EXISTS idx_audit_module
ON audit_logs(module);

CREATE INDEX IF NOT EXISTS idx_audit_date
ON audit_logs(created_at);

-- ==========================================
-- PIPELINE EXECUTION HISTORY
-- ==========================================

CREATE TABLE IF NOT EXISTS pipeline_runs (

    run_id TEXT PRIMARY KEY NOT NULL,

    started_at TEXT NOT NULL,

    finished_at TEXT,

    duration_ms REAL
        CHECK(duration_ms >= 0),

    status TEXT NOT NULL DEFAULT 'running'
        CHECK(status IN ('running', 'success', 'failed')),

    total_stages INTEGER NOT NULL DEFAULT 0
        CHECK(total_stages BETWEEN 0 AND 6),

    successful_stages INTEGER NOT NULL DEFAULT 0
        CHECK(successful_stages BETWEEN 0 AND 6),

    failed_stages INTEGER NOT NULL DEFAULT 0
        CHECK(failed_stages BETWEEN 0 AND 6),

    error TEXT,

    CHECK(successful_stages + failed_stages <= total_stages)

);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_started
ON pipeline_runs(started_at);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_status
ON pipeline_runs(status);


-- ==========================================
-- PIPELINE STAGE EXECUTION LOGS
-- ==========================================

CREATE TABLE IF NOT EXISTS pipeline_stage_logs (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    run_id TEXT NOT NULL,

    stage_order INTEGER NOT NULL
        CHECK(stage_order BETWEEN 1 AND 6),

    stage_name TEXT NOT NULL
        CHECK(stage_name IN (
            'Acquire',
            'Validate',
            'Clean',
            'Process',
            'Store',
            'Serve'
        )),

    started_at TEXT NOT NULL,

    finished_at TEXT,

    input_count INTEGER NOT NULL DEFAULT 0
        CHECK(input_count >= 0),

    output_count INTEGER NOT NULL DEFAULT 0
        CHECK(output_count >= 0),

    rejected_count INTEGER NOT NULL DEFAULT 0
        CHECK(rejected_count >= 0),

    duration_ms REAL
        CHECK(duration_ms >= 0),

    status TEXT NOT NULL
        CHECK(status IN ('running', 'success', 'failed')),

    error TEXT,

    UNIQUE(run_id, stage_order),

    UNIQUE(run_id, stage_name),

    FOREIGN KEY (run_id)
        REFERENCES pipeline_runs(run_id)
        ON DELETE CASCADE

);

CREATE INDEX IF NOT EXISTS idx_pipeline_stage_run
ON pipeline_stage_logs(run_id);


-- ==========================================
-- PIPELINE PROCESSED ANALYTICS
-- ==========================================

CREATE TABLE IF NOT EXISTS pipeline_results (

    run_id TEXT PRIMARY KEY NOT NULL,

    generated_at TEXT NOT NULL,

    schema_version INTEGER NOT NULL DEFAULT 1
        CHECK(schema_version >= 1),

    record_count INTEGER NOT NULL DEFAULT 0
        CHECK(record_count >= 0),

    rejected_count INTEGER NOT NULL DEFAULT 0
        CHECK(rejected_count >= 0),

    fuel_expense REAL NOT NULL DEFAULT 0
        CHECK(fuel_expense >= 0),

    maintenance_expense REAL NOT NULL DEFAULT 0
        CHECK(maintenance_expense >= 0),

    combined_expense REAL NOT NULL DEFAULT 0
        CHECK(combined_expense >= 0),

    totals_verified INTEGER NOT NULL DEFAULT 0
        CHECK(totals_verified IN (0, 1)),

    analytics_json TEXT NOT NULL,

    FOREIGN KEY (run_id)
        REFERENCES pipeline_runs(run_id)
        ON DELETE CASCADE

);


-- ==========================================
-- EXTERNAL PUBLIC HOLIDAY CACHE
-- ==========================================

CREATE TABLE IF NOT EXISTS holiday_cache (

    country_code TEXT NOT NULL
        CHECK(country_code = 'PH'),

    holiday_year INTEGER NOT NULL
        CHECK(holiday_year BETWEEN 1900 AND 2100),

    provider TEXT NOT NULL DEFAULT 'Nager.Date',

    holidays_json TEXT NOT NULL
        CHECK(length(holidays_json) > 0),

    record_count INTEGER NOT NULL
        CHECK(record_count > 0),

    fetched_at TEXT NOT NULL,

    expires_at TEXT NOT NULL,

    schema_version INTEGER NOT NULL DEFAULT 1
        CHECK(schema_version >= 1),

    PRIMARY KEY (country_code, holiday_year),

    CHECK(expires_at > fetched_at)

);

CREATE INDEX IF NOT EXISTS idx_holiday_cache_expiration
ON holiday_cache(expires_at);
