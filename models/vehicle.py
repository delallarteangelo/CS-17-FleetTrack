
from database.db import get_db


class Vehicle:

    ALLOWED_STATUSES = [
        "Active",
        "Inactive",
        "Under Maintenance"
    ]

    ALLOWED_FUEL_TYPES = [
        "Diesel",
        "Gasoline"
    ]

    @staticmethod
    def get_all():

        db = get_db()

        return db.execute("""
            SELECT *
            FROM vehicles
            ORDER BY id DESC
        """).fetchall()

    @staticmethod
    def get_by_id(vehicle_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM vehicles
            WHERE id = ?
        """, (vehicle_id,)).fetchone()

    @staticmethod
    def create(data):

        db = get_db()

        cursor = db.execute("""
            INSERT INTO vehicles (
                vehicle_name,
                plate_number,
                vehicle_type,
                make_model,
                year,
                fuel_type,
                current_odometer,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["vehicle_name"],
            data["plate_number"],
            data["vehicle_type"],
            data["make_model"],
            data["year"],
            data["fuel_type"],
            data["current_odometer"],
            data["status"]
        ))

        db.commit()

        return cursor.lastrowid

    @staticmethod
    def update(vehicle_id, data):

        db = get_db()

        db.execute("""
            UPDATE vehicles
            SET
                vehicle_name = ?,
                plate_number = ?,
                vehicle_type = ?,
                make_model = ?,
                year = ?,
                fuel_type = ?,
                current_odometer = ?,
                status = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            data["vehicle_name"],
            data["plate_number"],
            data["vehicle_type"],
            data["make_model"],
            data["year"],
            data["fuel_type"],
            data["current_odometer"],
            data["status"],
            vehicle_id
        ))

        db.commit()

    @staticmethod
    def delete(vehicle_id):

        db = get_db()

        db.execute("""
            DELETE FROM vehicles
            WHERE id = ?
        """, (vehicle_id,))

        db.commit()

    @staticmethod
    def count():

        db = get_db()

        result = db.execute("""
            SELECT COUNT(*) AS total
            FROM vehicles
        """).fetchone()

        return result["total"]
