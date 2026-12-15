"""Stage 1: Acquire raw fleet expense records."""

import sqlite3

from database.db import get_db
from services.exceptions import PipelineError


def acquire_data():
    """Retrieve raw fuel and maintenance records from SQLite."""

    db = None
    owns_transaction = False
    try:
        db = get_db()
        owns_transaction = not db.in_transaction
        if owns_transaction:
            db.execute("BEGIN")

        fuel_rows = db.execute("""
            SELECT
                id,
                vehicle_id,
                transaction_date,
                odometer_reading,
                fuel_liters,
                price_per_liter,
                gas_station,
                total_cost
            FROM fuel_logs
            ORDER BY id
        """).fetchall()

        maintenance_rows = db.execute("""
            SELECT
                id,
                vehicle_id,
                maintenance_name,
                service_date,
                odometer_reading,
                actual_cost,
                service_provider,
                remarks
            FROM maintenance_records
            ORDER BY id
        """).fetchall()

        vehicle_rows = db.execute("""
            SELECT id
            FROM vehicles
            ORDER BY id
        """).fetchall()

        fuel_records = [
            dict(row) for row in fuel_rows
        ]

        maintenance_records = [
            dict(row) for row in maintenance_rows
        ]

        vehicle_ids = {
            row["id"] for row in vehicle_rows
        }

        if owns_transaction:
            db.commit()

        return {
            "fuel_records": fuel_records,
            "maintenance_records": maintenance_records,
            "vehicle_ids": vehicle_ids,
            "record_count": (
                len(fuel_records) +
                len(maintenance_records)
            )
        }

    except sqlite3.Error as error:
        if db is not None and owns_transaction:
            db.rollback()
        raise PipelineError(
            "Acquire",
            f"Database acquisition failed: {error}"
        ) from error
