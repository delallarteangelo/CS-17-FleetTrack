
from database.db import get_db
from models.expenses import FuelExpense, MaintenanceExpense, total_expenses, monthly_combined


class Report:

    @staticmethod
    def get_summary(year, month=None, vehicle_id=None):

        db = get_db()

        conditions = [
            "strftime('%Y', transaction_date) = ?"
        ]

        params = [str(year)]

        if month:
            conditions.append(
                "strftime('%m', transaction_date) = ?"
            )
            params.append(f"{int(month):02d}")

        if vehicle_id:
            conditions.append("vehicle_id = ?")
            params.append(vehicle_id)

        where_clause = " AND ".join(conditions)

        result = db.execute(f"""
            SELECT
                COUNT(*) AS total_transactions,
                COALESCE(SUM(fuel_liters), 0) AS total_liters,
                COALESCE(SUM(total_cost), 0) AS total_expense
            FROM fuel_logs
            WHERE {where_clause}
        """, params).fetchone()

        maintenance = Report.get_maintenance_summary(
            year,
            month,
            vehicle_id
        )

        performance = Report.get_fuel_performance(
            year,
            month,
            vehicle_id
        )

        fuel_expense = round(
            result["total_expense"], 2
        )

        maintenance_expense = round(
            maintenance["maintenance_expense"], 2
        )

        combined_expense = total_expenses((
            FuelExpense(fuel_expense), MaintenanceExpense(maintenance_expense)
        ))

        return {
            "total_transactions": result["total_transactions"],
            "total_liters": round(result["total_liters"], 2),

            # Existing fuel expense field
            "total_expense": fuel_expense,

            # Expense breakdown
            "fuel_expense": fuel_expense,
            "maintenance_expense": maintenance_expense,
            "combined_expense": combined_expense,

            # Maintenance records
            "total_maintenance_records":
                maintenance["total_maintenance_records"],

            # Fuel performance and efficiency variation
            "total_distance": performance["total_distance"],
            "average_efficiency": performance["average_efficiency"],
            "cost_per_km": performance["cost_per_km"],
            "efficiency_std_dev": performance["efficiency_std_dev"]
        }


    @staticmethod
    def get_maintenance_summary(
        year,
        month=None,
        vehicle_id=None
    ):

        db = get_db()

        conditions = [
            "strftime('%Y', service_date) = ?"
        ]

        params = [str(year)]

        if month:

            conditions.append(
                "strftime('%m', service_date) = ?"
            )

            params.append(f"{int(month):02d}")

        if vehicle_id:

            conditions.append("vehicle_id = ?")

            params.append(vehicle_id)

        where_clause = " AND ".join(conditions)

        result = db.execute(f"""
            SELECT
                COUNT(*) AS total_maintenance_records,

                COALESCE(
                    SUM(actual_cost), 0
                ) AS maintenance_expense

            FROM maintenance_records

            WHERE {where_clause}

        """, params).fetchone()

        return {
            "total_maintenance_records":
                result["total_maintenance_records"],

            "maintenance_expense":
                round(result["maintenance_expense"], 2)
        }


    @staticmethod
    def get_fuel_performance(
        year,
        month=None,
        vehicle_id=None
    ):

        db = get_db()

        query = """
            SELECT
                vehicle_id,
                transaction_date,
                odometer_reading,
                fuel_liters,
                total_cost
            FROM fuel_logs
        """

        params = []

        if vehicle_id:
            query += " WHERE vehicle_id = ?"
            params.append(vehicle_id)

        query += """
            ORDER BY
                vehicle_id ASC,
                transaction_date ASC,
                id ASC
        """

        logs = db.execute(query, params).fetchall()

        total_distance = 0
        total_liters = 0
        total_cost = 0

        efficiency_readings = []
        previous_readings = {}

        for log in logs:

            vid = log["vehicle_id"]

            current_odometer = log["odometer_reading"]

            if vid in previous_readings:

                distance = (
                    current_odometer
                    - previous_readings[vid]
                )

                transaction_date = log["transaction_date"]

                matches_year = (
                    transaction_date[:4] == str(year)
                )

                matches_month = (
                    not month
                    or transaction_date[5:7]
                    == f"{int(month):02d}"
                )

                if (
                    distance > 0
                    and matches_year
                    and matches_month
                ):

                    total_distance += distance
                    total_liters += log["fuel_liters"]
                    total_cost += log["total_cost"]

                    if log["fuel_liters"] > 0:
                        efficiency_readings.append(
                            distance / log["fuel_liters"]
                        )

            previous_readings[vid] = current_odometer

        average_efficiency = (
            total_distance / total_liters
            if total_liters > 0
            else 0
        )

        cost_per_km = (
            total_cost / total_distance
            if total_distance > 0
            else 0
        )

        efficiency_std_dev = 0.0

        if efficiency_readings:
            mean_efficiency = (
                sum(efficiency_readings)
                / len(efficiency_readings)
            )

            variance = sum(
                (reading - mean_efficiency) ** 2
                for reading in efficiency_readings
            ) / len(efficiency_readings)

            efficiency_std_dev = variance ** 0.5

        return {
            "total_distance": round(total_distance, 2),
            "average_efficiency": round(average_efficiency, 2),
            "cost_per_km": round(cost_per_km, 2),
            "efficiency_std_dev": round(efficiency_std_dev, 2)
        }


    @staticmethod
    def get_monthly_expenses(year, vehicle_id=None):

        db = get_db()

        query = """
            SELECT
                CAST(
                    strftime('%m', transaction_date)
                    AS INTEGER
                ) AS month,

                COALESCE(
                    SUM(total_cost), 0
                ) AS expense

            FROM fuel_logs

            WHERE strftime('%Y', transaction_date) = ?
        """

        params = [str(year)]

        if vehicle_id:

            query += " AND vehicle_id = ?"

            params.append(vehicle_id)

        query += """
            GROUP BY month
            ORDER BY month ASC
        """

        results = db.execute(query, params).fetchall()

        monthly_data = [0.0] * 12

        for row in results:

            if row["month"] is not None:

                monthly_data[row["month"] - 1] = round(
                    row["expense"], 2
                )

        return monthly_data


    @staticmethod
    def get_monthly_maintenance_expenses(
        year,
        vehicle_id=None
    ):

        db = get_db()

        query = """
            SELECT
                CAST(
                    strftime('%m', service_date)
                    AS INTEGER
                ) AS month,

                COALESCE(
                    SUM(actual_cost), 0
                ) AS expense

            FROM maintenance_records

            WHERE strftime('%Y', service_date) = ?
        """

        params = [str(year)]

        if vehicle_id:

            query += " AND vehicle_id = ?"

            params.append(vehicle_id)

        query += """
            GROUP BY month
            ORDER BY month ASC
        """

        results = db.execute(query, params).fetchall()

        monthly_data = [0.0] * 12

        for row in results:

            if row["month"] is not None:

                monthly_data[row["month"] - 1] = round(
                    row["expense"], 2
                )

        return monthly_data


    @staticmethod
    def get_monthly_combined_expenses(
        year,
        vehicle_id=None
    ):

        fuel_expenses = Report.get_monthly_expenses(
            year,
            vehicle_id
        )

        maintenance_expenses = (
            Report.get_monthly_maintenance_expenses(
                year,
                vehicle_id
            )
        )

        return monthly_combined(fuel_expenses, maintenance_expenses)


    @staticmethod
    def get_monthly_expense_breakdown(
        year,
        vehicle_id=None
    ):

        fuel_expenses = Report.get_monthly_expenses(
            year,
            vehicle_id
        )

        maintenance_expenses = (
            Report.get_monthly_maintenance_expenses(
                year,
                vehicle_id
            )
        )

        combined_expenses = monthly_combined(fuel_expenses, maintenance_expenses)

        return {
            "fuel": fuel_expenses,
            "maintenance": maintenance_expenses,
            "combined": combined_expenses
        }


    @staticmethod
    def get_monthly_consumption(year, vehicle_id=None):

        db = get_db()

        query = """
            SELECT
                CAST(
                    strftime('%m', transaction_date)
                    AS INTEGER
                ) AS month,

                COALESCE(
                    SUM(fuel_liters), 0
                ) AS liters

            FROM fuel_logs

            WHERE strftime('%Y', transaction_date) = ?
        """

        params = [str(year)]

        if vehicle_id:

            query += " AND vehicle_id = ?"

            params.append(vehicle_id)

        query += """
            GROUP BY month
            ORDER BY month ASC
        """

        results = db.execute(query, params).fetchall()

        monthly_data = [0.0] * 12

        for row in results:

            if row["month"] is not None:

                monthly_data[row["month"] - 1] = round(
                    row["liters"], 2
                )

        return monthly_data


    @staticmethod
    def get_monthly_efficiency(year, vehicle_id=None):

        monthly_data = []

        for month in range(1, 13):

            performance = Report.get_fuel_performance(
                year,
                month,
                vehicle_id
            )

            monthly_data.append(
                performance["average_efficiency"]
            )

        return monthly_data


    @staticmethod
    def get_vehicle_reports(
        year,
        month=None,
        vehicle_id=None
    ):

        db = get_db()

        query = """
            SELECT
                id,
                vehicle_name,
                plate_number,
                status
            FROM vehicles
        """

        params = []

        if vehicle_id:

            query += " WHERE id = ?"

            params.append(vehicle_id)

        query += " ORDER BY vehicle_name ASC"

        vehicles = db.execute(query, params).fetchall()

        reports = []

        for vehicle in vehicles:

            summary = Report.get_summary(
                year,
                month,
                vehicle["id"]
            )

            reports.append({
                "vehicle_id": vehicle["id"],
                "vehicle_name": vehicle["vehicle_name"],
                "plate_number": vehicle["plate_number"],
                "status": vehicle["status"],
                **summary
            })

        return reports


    @staticmethod
    def get_available_years():

        db = get_db()

        results = db.execute("""
            SELECT
                strftime('%Y', transaction_date) AS year

            FROM fuel_logs

            WHERE transaction_date IS NOT NULL

            UNION

            SELECT
                strftime('%Y', service_date) AS year

            FROM maintenance_records

            WHERE service_date IS NOT NULL

            ORDER BY year DESC

        """).fetchall()

        return [
            int(row["year"])
            for row in results
            if row["year"]
        ]
