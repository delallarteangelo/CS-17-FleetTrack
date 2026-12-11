
from database.db import get_db


class Maintenance:


    @staticmethod
    def get_all():

        db = get_db()

        return db.execute("""
            SELECT
                m.*,
                v.vehicle_name,
                v.plate_number,
                v.vehicle_type,

                MAX(
                    COALESCE(v.current_odometer, 0),

                    COALESCE(
                        (
                            SELECT MAX(f.odometer_reading)
                            FROM fuel_logs f
                            WHERE f.vehicle_id = v.id
                        ), 0
                    ),

                    COALESCE(
                        (
                            SELECT MAX(mr.odometer_reading)
                            FROM maintenance_records mr
                            WHERE mr.vehicle_id = v.id
                        ), 0
                    )

                ) AS current_odometer

            FROM maintenance_schedules m

            JOIN vehicles v
                ON m.vehicle_id = v.id

            WHERE m.status = 'Active'

            ORDER BY m.id DESC

        """).fetchall()


    @staticmethod
    def get_by_id(schedule_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM maintenance_schedules
            WHERE id = ?
        """, (schedule_id,)).fetchone()

    @staticmethod
    def get_by_vehicle(vehicle_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM maintenance_schedules
            WHERE vehicle_id = ?
            ORDER BY id DESC
        """, (vehicle_id,)).fetchall()

    @staticmethod
    def create(data):

        db = get_db()

        cursor = db.execute("""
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
                notes, created_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["vehicle_id"],
            data["maintenance_name"],
            data["schedule_type"],
            data["last_service_date"],
            data["last_service_odometer"],
            data["interval_km"],
            data["interval_days"],
            data["next_due_date"],
            data["next_due_odometer"],
            data["estimated_cost"],
            data["notes"], data.get("created_by")
        ))

        if data.get("created_by") is not None:
            from models.user import User
            User.log_activity(data["created_by"], "CREATE_SCHEDULE", "maintenance", cursor.lastrowid)
        db.commit()

        return cursor.lastrowid

    @staticmethod
    def update_status(schedule_id, status):

        db = get_db()

        db.execute("""
            UPDATE maintenance_schedules
            SET status = ?
            WHERE id = ?
        """, (status, schedule_id))

        db.commit()

    @staticmethod
    def delete(schedule_id):

        db = get_db()

        db.execute("""
            DELETE FROM maintenance_schedules
            WHERE id = ?
        """, (schedule_id,))

        db.commit()

    @staticmethod
    def count():

        db = get_db()

        result = db.execute("""
            SELECT COUNT(*) AS total
            FROM maintenance_schedules
            WHERE status = 'Active'
        """).fetchone()

        return result["total"]
