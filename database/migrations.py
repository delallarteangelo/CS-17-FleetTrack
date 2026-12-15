
def column_exists(db, table_name, column_name):

    columns = db.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return any(
        column["name"] == column_name
        for column in columns
    )


def add_column_if_missing(
    db,
    table_name,
    column_name,
    column_definition
):

    if not column_exists(
        db,
        table_name,
        column_name
    ):

        db.execute(
            f"""
            ALTER TABLE {table_name}
            ADD COLUMN {column_name}
            {column_definition}
            """
        )


def run_migrations(db):

    with db:
        add_column_if_missing(db, "users", "session_version", "INTEGER NOT NULL DEFAULT 0")

        # USER ACCOUNT CREATOR

        add_column_if_missing(
            db,
            "users",
            "created_by",
            """
            INTEGER REFERENCES users(id)
            ON DELETE SET NULL
            """
        )


        # FUEL RECORD CREATOR

        add_column_if_missing(
            db,
            "fuel_logs",
            "created_by",
            """
            INTEGER REFERENCES users(id)
            ON DELETE SET NULL
            """
        )

        # FUEL GAS STATION

        add_column_if_missing(
            db,
            "fuel_logs",
            "gas_station",
            "TEXT"
        )

        # MAINTENANCE SCHEDULE CREATOR

        add_column_if_missing(
            db,
            "maintenance_schedules",
            "created_by",
            """
            INTEGER REFERENCES users(id)
            ON DELETE SET NULL
            """
        )


        # MAINTENANCE SERVICE COMPLETED BY

        add_column_if_missing(
            db,
            "maintenance_records",
            "completed_by",
            """
            INTEGER REFERENCES users(id)
            ON DELETE SET NULL
            """
        )


        # CREATE ADDITIONAL INDEXES

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_users_created_by
            ON users(created_by)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_fuel_created_by
            ON fuel_logs(created_by)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_maintenance_created_by
            ON maintenance_schedules(created_by)
        """)

        db.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_service_completed_by
            ON maintenance_records(completed_by)
        """)
        # Keep the recorded odometer as a high-water mark.
        for event in ('INSERT', 'UPDATE'):
            db.execute(f'''
                CREATE TRIGGER IF NOT EXISTS sync_fuel_odometer_{event.lower()}
                AFTER {event} ON fuel_logs
                BEGIN
                    UPDATE vehicles
                    SET current_odometer = NEW.odometer_reading,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = NEW.vehicle_id
                      AND current_odometer < NEW.odometer_reading;
                END
            ''')

        # Repair existing records without lowering manually recorded mileage.
        db.execute('''
            UPDATE vehicles
            SET current_odometer = MAX(current_odometer,
                COALESCE((SELECT MAX(odometer_reading) FROM fuel_logs
                          WHERE vehicle_id = vehicles.id), 0),
                COALESCE((SELECT MAX(odometer_reading) FROM maintenance_records
                          WHERE vehicle_id = vehicles.id), 0)),
                updated_at = CURRENT_TIMESTAMP
            WHERE current_odometer < MAX(
                COALESCE((SELECT MAX(odometer_reading) FROM fuel_logs
                          WHERE vehicle_id = vehicles.id), 0),
                COALESCE((SELECT MAX(odometer_reading) FROM maintenance_records
                          WHERE vehicle_id = vehicles.id), 0))
        ''')
