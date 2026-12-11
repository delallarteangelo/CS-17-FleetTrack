"""Database-backed expense analytics for FleetTrack."""

from decimal import Decimal

from database.db import get_db
from services.expenses import (
    Expense,
    MaintenanceExpense,
    calculate_total_expenses,
    calculate_recursive_total
)
from services.exceptions import DataValidationError


class RecordedFuelExpense(Expense):
    """Represents a historical fuel expense."""

    def __init__(self, vehicle_id, total_cost):
        super().__init__(vehicle_id, "Recorded Fuel Expense")

        self.__total_cost = self._validate_amount(
            total_cost,
            "Recorded fuel cost",
            allow_zero=True
        )

    def calculate_cost(self):
        return self._round_money(self.__total_cost)


class ExpenseAnalytics:
    """Provides expense analytics from actual fleet records."""

    @staticmethod
    def _build_filters(date_column, year, month, vehicle_id):
        conditions = []
        params = []

        if year is not None:
            if type(year) is not int or not 1 <= year <= 9999:
                raise DataValidationError("Invalid year.")

            conditions.append(
                f"strftime('%Y', {date_column}) = ?"
            )
            params.append(f"{year:04d}")

        if month is not None:
            if type(month) is not int or not 1 <= month <= 12:
                raise DataValidationError(
                    "Month must be between 1 and 12."
                )

            conditions.append(
                f"strftime('%m', {date_column}) = ?"
            )
            params.append(f"{month:02d}")

        if vehicle_id is not None:
            if type(vehicle_id) is not int or vehicle_id <= 0:
                raise DataValidationError(
                    "Invalid vehicle ID."
                )

            conditions.append("vehicle_id = ?")
            params.append(vehicle_id)

        where_clause = (
            " WHERE " + " AND ".join(conditions)
            if conditions else ""
        )

        return where_clause, params

    @classmethod
    def get_expenses(cls, year=None, month=None, vehicle_id=None):
        """Retrieve fuel and maintenance expense objects."""

        db = get_db()

        fuel_filter, fuel_params = cls._build_filters(
            "transaction_date",
            year,
            month,
            vehicle_id
        )

        maintenance_filter, maintenance_params = cls._build_filters(
            "service_date",
            year,
            month,
            vehicle_id
        )

        fuel_rows = db.execute(
            """
            SELECT vehicle_id, total_cost
            FROM fuel_logs
            """ + fuel_filter,
            fuel_params
        ).fetchall()

        maintenance_rows = db.execute(
            """
            SELECT vehicle_id, actual_cost, maintenance_name
            FROM maintenance_records
            """ + maintenance_filter,
            maintenance_params
        ).fetchall()

        fuel_expenses = [
            RecordedFuelExpense(
                row["vehicle_id"],
                row["total_cost"]
            )
            for row in fuel_rows
        ]

        maintenance_expenses = [
            MaintenanceExpense(
                row["vehicle_id"],
                row["actual_cost"],
                row["maintenance_name"]
            )
            for row in maintenance_rows
        ]

        return fuel_expenses, maintenance_expenses

    @classmethod
    def get_summary(cls, year=None, month=None, vehicle_id=None):
        """Calculate expense totals using OOP and recursion."""

        fuel_expenses, maintenance_expenses = cls.get_expenses(
            year,
            month,
            vehicle_id
        )

        all_expenses = fuel_expenses + maintenance_expenses

        fuel_total = calculate_total_expenses(fuel_expenses)

        maintenance_total = calculate_total_expenses(
            maintenance_expenses
        )

        combined_total = calculate_recursive_total(all_expenses)

        return {
            "fuel_records": len(fuel_expenses),
            "maintenance_records": len(maintenance_expenses),
            "total_records": len(all_expenses),
            "fuel_expense": float(fuel_total),
            "maintenance_expense": float(maintenance_total),
            "combined_expense": float(combined_total),
            "totals_verified": (
                combined_total == fuel_total + maintenance_total
            )
        }
