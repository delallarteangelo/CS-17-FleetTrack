from datetime import date, timedelta

from database.db import get_db


class MaintenanceRecord:

    @staticmethod
    def get_all():

        db = get_db()

        return db.execute("""
            SELECT
                mr.*,
                v.vehicle_name,
                v.plate_number
            FROM maintenance_records mr
            JOIN vehicles v
                ON mr.vehicle_id = v.id
            ORDER BY mr.service_date DESC,
                     mr.id DESC
        """).fetchall()


    @staticmethod
    def get_by_id(record_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM maintenance_records
            WHERE id = ?
        """, (record_id,)).fetchone()


    @staticmethod
    def get_by_vehicle(vehicle_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM maintenance_records
            WHERE vehicle_id = ?
            ORDER BY service_date DESC, id DESC
        """, (vehicle_id,)).fetchall()


    @staticmethod
    def create(data):

        db = get_db()

        with db:
            db.execute("BEGIN IMMEDIATE")
            if data.get("require_servicing"):
                vehicle = db.execute("SELECT status FROM vehicles WHERE id = ?", (data["vehicle_id"],)).fetchone()
                if not vehicle or vehicle["status"] != "Under Maintenance":
                    raise ValueError("Start maintenance before recording a service.")

            # RETRIEVE ACTIVE SCHEDULE

            schedule = db.execute("""
                SELECT *
                FROM maintenance_schedules
                WHERE id = ?
                  AND vehicle_id = ?
                  AND status = 'Active'
            """, (
                data["schedule_id"],
                data["vehicle_id"]
            )).fetchone()

            if schedule is None:

                raise ValueError(
                    "Maintenance schedule is invalid "
                    "or already completed."
                )


            # COMPLETE CURRENT SCHEDULE

            cursor = db.execute("""
                UPDATE maintenance_schedules
                SET status = 'Completed'
                WHERE id = ?
                  AND status = 'Active'
            """, (schedule["id"],))

            if cursor.rowcount != 1:

                raise ValueError(
                    "Maintenance schedule is already completed."
                )


            # SAVE MAINTENANCE HISTORY

            cursor = db.execute("""
                INSERT INTO maintenance_records (
                    vehicle_id,
                    schedule_id,
                    maintenance_name,
                    service_date,
                    odometer_reading,
                    actual_cost,
                    service_provider,
                    remarks, completed_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data["vehicle_id"],
                data["schedule_id"],
                data["maintenance_name"],
                data["service_date"],
                data["odometer_reading"],
                round(data["actual_cost"], 2),
                data.get("service_provider", ""),
                data.get("remarks", ""), data.get("completed_by")
            ))

            record_id = cursor.lastrowid


            # UPDATE VEHICLE ODOMETER

            db.execute("""
                UPDATE vehicles
                SET current_odometer = MAX(
                    COALESCE(current_odometer, 0),
                    ?
                )
                WHERE id = ?
            """, (
                data["odometer_reading"],
                data["vehicle_id"]
            ))


            # CALCULATE NEXT MAINTENANCE

            next_due_date = None
            next_due_odometer = None

            if schedule["schedule_type"] == "mileage":

                interval_km = schedule["interval_km"]

                if interval_km is None or interval_km <= 0:

                    raise ValueError(
                        "Invalid maintenance mileage interval."
                    )

                next_due_odometer = (
                    data["odometer_reading"] + interval_km
                )

            elif schedule["schedule_type"] == "date":

                interval_days = schedule["interval_days"]

                if interval_days is None or interval_days <= 0:

                    raise ValueError(
                        "Invalid maintenance date interval."
                    )

                service_date = date.fromisoformat(
                    data["service_date"]
                )

                next_due_date = (
                    service_date +
                    timedelta(days=interval_days)
                ).isoformat()

            else:

                raise ValueError(
                    "Invalid maintenance schedule type."
                )


            # CREATE NEXT RECURRING SCHEDULE

            db.execute("""
                INSERT INTO maintenance_schedules (
                    vehicle_id,
                    maintenance_name,
                    schedule_type,
                    last_service_date,
                    last_service_odometer,
                    interval_km,
                    interval_days,
                    next_due_date,
                    next_due_odometer,
                    estimated_cost,
                    notes,
                    status, created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                schedule["vehicle_id"],
                schedule["maintenance_name"],
                schedule["schedule_type"],
                data["service_date"],
                data["odometer_reading"],
                schedule["interval_km"],
                schedule["interval_days"],
                next_due_date,
                next_due_odometer,
                schedule["estimated_cost"],
                schedule["notes"],
                "Active", data.get("completed_by")
            ))

            if data.get("completed_by") is not None:
                from models.user import User
                User.log_activity(data["completed_by"], "COMPLETE_SERVICE", "maintenance", record_id)
            return record_id



    @staticmethod
    def count():

        db = get_db()

        result = db.execute("""
            SELECT COUNT(*) AS total
            FROM maintenance_records
        """).fetchone()

        return result["total"]


    @staticmethod
    def get_total_expense():

        db = get_db()

        result = db.execute("""
            SELECT COALESCE(
                SUM(actual_cost), 0
            ) AS total
            FROM maintenance_records
        """).fetchone()

        return result["total"]


    @staticmethod
    def get_current_month_expense():

        db = get_db()

        result = db.execute("""
            SELECT COALESCE(
                SUM(actual_cost), 0
            ) AS total
            FROM maintenance_records
            WHERE strftime('%Y-%m', service_date)
                = strftime('%Y-%m', 'now', 'localtime')
        """).fetchone()

        return result["total"]


    @staticmethod
    def get_monthly_expenses(year):

        db = get_db()

        records = db.execute("""
            SELECT
                strftime('%m', service_date) AS month,
                SUM(actual_cost) AS total
            FROM maintenance_records
            WHERE strftime('%Y', service_date) = ?
            GROUP BY strftime('%m', service_date)
            ORDER BY month
        """, (str(year),)).fetchall()

        monthly_expenses = [0.0] * 12

        for record in records:

            month_index = int(record["month"]) - 1

            monthly_expenses[month_index] = float(
                record["total"]
            )

        return monthly_expenses
