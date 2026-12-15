
from database.db import get_db


class FuelLog:



    @staticmethod
    def get_all():

        db = get_db()

        return db.execute("""
            SELECT
                fuel_logs.*,
                vehicles.vehicle_name,
                vehicles.plate_number
            FROM fuel_logs
            JOIN vehicles
                ON fuel_logs.vehicle_id = vehicles.id
            ORDER BY fuel_logs.transaction_date DESC,
                     fuel_logs.id DESC
        """).fetchall()

    @staticmethod
    def get_by_id(log_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM fuel_logs
            WHERE id = ?
        """, (log_id,)).fetchone()

    @staticmethod
    def get_by_vehicle(vehicle_id):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM fuel_logs
            WHERE vehicle_id = ?
            ORDER BY transaction_date ASC, id ASC
        """, (vehicle_id,)).fetchall()

    @staticmethod
    def get_latest_odometer(vehicle_id):

        db = get_db()

        return db.execute("""
            SELECT odometer_reading
            FROM fuel_logs
            WHERE vehicle_id = ?
            ORDER BY transaction_date DESC, id DESC
            LIMIT 1
        """, (vehicle_id,)).fetchone()

    @staticmethod
    def get_previous_log(vehicle_id, transaction_date):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM fuel_logs
            WHERE vehicle_id = ?
              AND transaction_date < ?
            ORDER BY transaction_date DESC, id DESC
            LIMIT 1
        """, (vehicle_id, transaction_date)).fetchone()

    @staticmethod
    def create(data):

        db = get_db()

        total_cost = round(
            data["fuel_liters"] * data["price_per_liter"],
            2
        )

        # Lock writes while rechecking mileage to prevent stale submissions.
        with db:
            db.execute("BEGIN IMMEDIATE")

            vehicle = db.execute(
                "SELECT current_odometer, status FROM vehicles WHERE id = ?",
                (data["vehicle_id"],)
            ).fetchone()

            if vehicle is None or vehicle["status"] != "Active":
                raise ValueError("Select an active vehicle.")

            if data["odometer_reading"] <= vehicle["current_odometer"]:
                raise ValueError(
                    f"Odometer must be greater than "
                    f"{vehicle['current_odometer']:,.1f} km."
                )

            cursor = db.execute("""
                INSERT INTO fuel_logs (
                    vehicle_id,
                    transaction_date,
                    odometer_reading,
                    fuel_liters,
                    price_per_liter,
                    gas_station,
                    total_cost,
                    created_by
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data["vehicle_id"],
                data["transaction_date"],
                data["odometer_reading"],
                data["fuel_liters"],
                data["price_per_liter"],
                data.get("gas_station"),
                total_cost,
                data.get("created_by")
            ))

            if data.get("created_by") is not None:
                from models.user import User

                User.log_activity(
                    data["created_by"],
                    "CREATE_FUEL",
                    "fuel",
                    cursor.lastrowid
                )

        return cursor.lastrowid

    @staticmethod
    def update(log_id, data):

        db = get_db()

        total_cost = round(
            data["fuel_liters"] * data["price_per_liter"],
            2
        )

        existing_log = FuelLog.get_by_id(log_id)

        if existing_log is None:
            raise ValueError("Fuel log not found.")

        gas_station = data.get(
            "gas_station",
            existing_log["gas_station"]
        )

        db.execute("""
            UPDATE fuel_logs
            SET
                vehicle_id = ?,
                transaction_date = ?,
                odometer_reading = ?,
                fuel_liters = ?,
                price_per_liter = ?,
                gas_station = ?,
                total_cost = ?
            WHERE id = ?
        """, (
            data["vehicle_id"],
            data["transaction_date"],
            data["odometer_reading"],
            data["fuel_liters"],
            data["price_per_liter"],
            gas_station,
            total_cost,
            log_id
        ))

        db.commit()

    @staticmethod
    def delete(log_id):

        db = get_db()

        db.execute("""
            DELETE FROM fuel_logs
            WHERE id = ?
        """, (log_id,))

        db.commit()

    @staticmethod
    def count():

        db = get_db()

        result = db.execute("""
            SELECT COUNT(*) AS total
            FROM fuel_logs
        """).fetchone()

        return result["total"]

    @staticmethod
    def get_total_expense():

        db = get_db()

        result = db.execute("""
            SELECT COALESCE(SUM(total_cost), 0) AS total
            FROM fuel_logs
        """).fetchone()

        return result["total"]

    @staticmethod
    def get_monthly_expenses():

        db = get_db()

        return db.execute("""
            SELECT
                strftime('%Y-%m', transaction_date) AS month,
                SUM(total_cost) AS total_expense
            FROM fuel_logs
            GROUP BY strftime('%Y-%m', transaction_date)
            ORDER BY month DESC
        """).fetchall()


    @staticmethod
    def get_current_month_expense():

        from datetime import datetime

        db = get_db()

        current_month = datetime.now().strftime("%Y-%m")

        result = db.execute("""
            SELECT COALESCE(SUM(total_cost), 0) AS total
            FROM fuel_logs
            WHERE strftime('%Y-%m', transaction_date) = ?
        """, (current_month,)).fetchone()

        return result["total"]



    @staticmethod
    def calculate_efficiency(current_odometer, previous_odometer,
                             fuel_liters):

        if previous_odometer is None or fuel_liters <= 0:
            return None

        distance = current_odometer - previous_odometer

        if distance <= 0:
            return None

        return round(distance / fuel_liters, 2)

    @staticmethod
    def calculate_cost_per_km(total_cost, current_odometer,
                              previous_odometer):

        if previous_odometer is None:
            return None

        distance = current_odometer - previous_odometer

        if distance <= 0:
            return None

        return round(total_cost / distance, 2)


    @staticmethod
    def get_average_efficiency():

        db = get_db()

        logs = db.execute("""
            SELECT
                vehicle_id,
                transaction_date,
                odometer_reading,
                fuel_liters,
                id
            FROM fuel_logs
            ORDER BY vehicle_id, transaction_date, id
        """).fetchall()

        previous_readings = {}

        total_distance = 0
        total_liters = 0

        for log in logs:

            vehicle_id = log["vehicle_id"]
            odometer = log["odometer_reading"]
            liters = log["fuel_liters"]

            if vehicle_id in previous_readings:

                previous_odometer = previous_readings[vehicle_id]

                distance = odometer - previous_odometer

                if distance > 0 and liters > 0:

                    total_distance += distance
                    total_liters += liters

            previous_readings[vehicle_id] = odometer

        if total_liters == 0:
            return 0

        return round(total_distance / total_liters, 2)

    @staticmethod
    def get_gas_station_comparison():

        db = get_db()

        return db.execute("""
            WITH ranked_prices AS (
                SELECT
                    TRIM(fuel_logs.gas_station) AS gas_station,
                    vehicles.fuel_type,
                    fuel_logs.price_per_liter,
                    fuel_logs.transaction_date,
                    ROW_NUMBER() OVER (
                        PARTITION BY
                            LOWER(TRIM(fuel_logs.gas_station)),
                            vehicles.fuel_type
                        ORDER BY
                            fuel_logs.transaction_date DESC,
                            fuel_logs.id DESC
                    ) AS row_num
                FROM fuel_logs
                JOIN vehicles
                    ON fuel_logs.vehicle_id = vehicles.id
                WHERE fuel_logs.gas_station IS NOT NULL
                  AND TRIM(fuel_logs.gas_station) != ''
                  AND fuel_logs.price_per_liter > 0
            )
            SELECT
                gas_station,
                fuel_type,
                price_per_liter,
                transaction_date
            FROM ranked_prices
            WHERE row_num = 1
            ORDER BY
                fuel_type ASC,
                price_per_liter ASC,
                gas_station ASC
        """).fetchall()