"""Stage 3: Clean and normalize validated fleet records."""

from decimal import Decimal, ROUND_HALF_UP

from services.exceptions import PipelineError


def normalize_text(value):
    """Remove unnecessary whitespace from text."""

    if value is None:
        return ""

    return " ".join(str(value).split())


def normalize_money(value):
    """Normalize monetary values to two decimal places."""

    return float(
        Decimal(str(value)).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )


def clean_fuel_record(record):
    """Convert a fuel record into a standardized structure."""

    return {
        "record_id": record["id"],
        "record_type": "fuel",
        "vehicle_id": record["vehicle_id"],
        "expense_date": record["transaction_date"],
        "description": "Fuel Expense",
        "odometer_reading": float(
            record["odometer_reading"]
        ),
        "fuel_liters": float(
            record["fuel_liters"]
        ),
        "price_per_liter": float(
            record["price_per_liter"]
        ),
        "gas_station": normalize_text(
            record.get("gas_station")
        ) or None,
        "expense_amount": normalize_money(
            record["total_cost"]
        )
    }


def clean_maintenance_record(record):
    """Convert maintenance into a standardized structure."""

    return {
        "record_id": record["id"],
        "record_type": "maintenance",
        "vehicle_id": record["vehicle_id"],
        "expense_date": record["service_date"],
        "description": normalize_text(
            record["maintenance_name"]
        ),
        "odometer_reading": float(
            record["odometer_reading"]
        ),
        "expense_amount": normalize_money(
            record["actual_cost"]
        ),
        "service_provider": normalize_text(
            record.get("service_provider")
        ),
        "remarks": normalize_text(
            record.get("remarks")
        )
    }


def clean_data(data):
    """Normalize and combine all validated expense records."""

    try:
        cleaned_fuel = [
            clean_fuel_record(record)
            for record in data["fuel_records"]
        ]

        cleaned_maintenance = [
            clean_maintenance_record(record)
            for record in data["maintenance_records"]
        ]

        combined_records = (
            cleaned_fuel + cleaned_maintenance
        )

        combined_records.sort(
            key=lambda record: (
                record["expense_date"],
                record["vehicle_id"],
                record["record_type"],
                record["record_id"]
            )
        )

        return {
            "records": combined_records,
            "fuel_count": len(cleaned_fuel),
            "maintenance_count": len(cleaned_maintenance),
            "input_count": data["record_count"],
            "record_count": len(combined_records),
            "rejected_records": data["rejected_records"],
            "rejected_count": data["rejected_count"]
        }

    except (KeyError, TypeError, ValueError, ArithmeticError) as error:
        raise PipelineError(
            "Clean",
            f"Data cleaning failed: {error}"
        ) from error
