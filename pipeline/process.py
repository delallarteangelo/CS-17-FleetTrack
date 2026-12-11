"""Stage 4: Process cleaned fleet expense records."""

from collections import defaultdict
from decimal import Decimal

from services.analytics import RecordedFuelExpense
from services.expenses import (
    MaintenanceExpense,
    calculate_total_expenses,
    calculate_recursive_total
)
from services.exceptions import (
    FleetTrackError,
    PipelineError
)


def create_expense(record):
    """Convert a cleaned record into an expense object."""

    if record["record_type"] == "fuel":

        return RecordedFuelExpense(
            record["vehicle_id"],
            record["expense_amount"]
        )

    if record["record_type"] == "maintenance":

        return MaintenanceExpense(
            record["vehicle_id"],
            record["expense_amount"],
            record.get("description", "Maintenance Expense")
        )

    raise PipelineError(
        "Process",
        "Unsupported expense record type."
    )


def create_expense_bucket():
    """Create an empty expense aggregation dictionary."""

    return {
        "fuel_expense": Decimal("0.00"),
        "maintenance_expense": Decimal("0.00"),
        "combined_expense": Decimal("0.00"),
        "record_count": 0
    }


def update_expense_bucket(bucket, record_type, amount):
    """Update grouped expense statistics."""

    if record_type == "fuel":
        bucket["fuel_expense"] += amount

    else:
        bucket["maintenance_expense"] += amount

    bucket["combined_expense"] += amount
    bucket["record_count"] += 1


def serialize_bucket(bucket):
    """Convert Decimal values into JSON-compatible numbers."""

    return {
        key: float(value)
        if isinstance(value, Decimal)
        else value
        for key, value in bucket.items()
    }


def process_data(data):
    """Calculate fleet-wide, monthly and vehicle expenses."""

    try:

        fuel_expenses = []
        maintenance_expenses = []

        monthly_expenses = defaultdict(
            create_expense_bucket
        )

        vehicle_expenses = defaultdict(
            create_expense_bucket
        )

        total_liters = Decimal("0.00")

        for record in data["records"]:

            expense = create_expense(record)

            amount = expense.calculate_cost()

            record_type = record["record_type"]

            if record_type == "fuel":

                fuel_expenses.append(expense)

                total_liters += Decimal(
                    str(record["fuel_liters"])
                )

            else:

                maintenance_expenses.append(expense)

            month = record["expense_date"][:7]

            vehicle_id = record["vehicle_id"]

            update_expense_bucket(
                monthly_expenses[month],
                record_type,
                amount
            )

            update_expense_bucket(
                vehicle_expenses[vehicle_id],
                record_type,
                amount
            )

        all_expenses = (
            fuel_expenses + maintenance_expenses
        )

        fuel_total = calculate_total_expenses(
            fuel_expenses
        )

        maintenance_total = calculate_total_expenses(
            maintenance_expenses
        )

        combined_total = calculate_recursive_total(
            all_expenses
        )

        totals_verified = (
            combined_total ==
            fuel_total + maintenance_total
        )

        if not totals_verified:

            raise PipelineError(
                "Process",
                "Expense total verification failed."
            )

        fuel_percentage = (
            round(
                float(fuel_total / combined_total * 100),
                2
            )
            if combined_total > 0
            else 0.0
        )

        maintenance_percentage = (
            round(
                float(
                    maintenance_total /
                    combined_total * 100
                ),
                2
            )
            if combined_total > 0
            else 0.0
        )

        return {
            "summary": {
                "fuel_records": len(fuel_expenses),
                "maintenance_records": len(
                    maintenance_expenses
                ),
                "total_records": len(all_expenses),
                "fuel_expense": float(fuel_total),
                "maintenance_expense": float(
                    maintenance_total
                ),
                "combined_expense": float(
                    combined_total
                ),
                "total_fuel_liters": float(total_liters),
                "fuel_percentage": fuel_percentage,
                "maintenance_percentage": (
                    maintenance_percentage
                ),
                "vehicles_with_expenses": len(
                    vehicle_expenses
                ),
                "totals_verified": totals_verified
            },

            "monthly_expenses": [
                {
                    "month": month,
                    **serialize_bucket(bucket)
                }
                for month, bucket
                in sorted(monthly_expenses.items())
            ],

            "vehicle_expenses": [
                {
                    "vehicle_id": vehicle_id,
                    **serialize_bucket(bucket)
                }
                for vehicle_id, bucket
                in sorted(vehicle_expenses.items())
            ],

            "input_count": data["record_count"],
            "record_count": len(all_expenses),
            "rejected_records": data["rejected_records"],
            "rejected_count": data["rejected_count"]
        }

    except PipelineError:
        raise

    except (
        FleetTrackError,
        KeyError,
        TypeError,
        ValueError,
        ArithmeticError
    ) as error:

        raise PipelineError(
            "Process",
            f"Expense processing failed: {error}"
        ) from error
