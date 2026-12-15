"""Stage 2: Validate acquired fleet records."""

import math

from datetime import date
from services.exceptions import DataValidationError


def validate_id(value, field):
    """Validate positive integer identifiers."""

    if type(value) is not int or value <= 0:
        raise DataValidationError(
            f"{field} must be a positive integer."
        )


def validate_number(value, field, allow_zero=False):
    """Validate numeric values and acceptable ranges."""

    if type(value) not in (int, float):
        raise DataValidationError(
            f"{field} must be numeric."
        )

    if not math.isfinite(value):
        raise DataValidationError(
            f"{field} must be finite."
        )

    if value < 0 or (value == 0 and not allow_zero):
        raise DataValidationError(
            f"{field} has an invalid value."
        )


def validate_date(value, field):
    """Validate ISO-formatted dates."""

    if not isinstance(value, str):
        raise DataValidationError(
            f"{field} must be a date string."
        )

    try:
        parsed_date = date.fromisoformat(value)

        if parsed_date.isoformat() != value:
            raise ValueError("Non-standard date format.")

    except ValueError as error:
        raise DataValidationError(
            f"{field} must use YYYY-MM-DD format."
        ) from error


def validate_common_fields(record, vehicle_ids):
    """Validate fields shared by expense records."""

    validate_id(record.get("id"), "Record ID")

    validate_id(
        record.get("vehicle_id"),
        "Vehicle ID"
    )

    if record["vehicle_id"] not in vehicle_ids:
        raise DataValidationError(
            "Referenced vehicle does not exist."
        )

    validate_number(
        record.get("odometer_reading"),
        "Odometer reading",
        allow_zero=True
    )


def validate_fuel_record(record, vehicle_ids):
    """Validate an individual fuel record."""

    validate_common_fields(record, vehicle_ids)

    validate_date(
        record.get("transaction_date"),
        "Transaction date"
    )

    validate_number(
        record.get("fuel_liters"),
        "Fuel liters"
    )

    validate_number(
        record.get("price_per_liter"),
        "Price per liter"
    )

    validate_number(
        record.get("total_cost"),
        "Total fuel cost"
    )

    gas_station = record.get("gas_station")

    if gas_station is not None:

        if not isinstance(gas_station, str):
            raise DataValidationError(
                "Gas station must be text."
            )

        normalized_station = " ".join(gas_station.split())

        if not normalized_station:
            raise DataValidationError(
                "Gas station must not be empty."
            )

        if len(normalized_station) > 100:
            raise DataValidationError(
                "Gas station must not exceed 100 characters."
            )


def validate_maintenance_record(record, vehicle_ids):
    """Validate an individual maintenance record."""

    validate_common_fields(record, vehicle_ids)

    validate_date(
        record.get("service_date"),
        "Service date"
    )

    maintenance_name = record.get("maintenance_name")

    if (
        not isinstance(maintenance_name, str)
        or not maintenance_name.strip()
    ):
        raise DataValidationError(
            "Maintenance name is required."
        )

    validate_number(
        record.get("actual_cost"),
        "Actual maintenance cost",
        allow_zero=True
    )


def validate_data(data):
    """Separate valid records from rejected records."""

    valid_fuel = []
    valid_maintenance = []
    rejected_records = []

    vehicle_ids = data["vehicle_ids"]

    record_groups = [
        (
            "fuel",
            data["fuel_records"],
            validate_fuel_record,
            valid_fuel
        ),
        (
            "maintenance",
            data["maintenance_records"],
            validate_maintenance_record,
            valid_maintenance
        )
    ]

    for record_type, records, validator, valid_records in record_groups:

        seen_ids = set()

        for record in records:

            try:
                if not isinstance(record, dict):
                    raise DataValidationError(
                        "Record must be a dictionary."
                    )

                validator(record, vehicle_ids)

                if record["id"] in seen_ids:
                    raise DataValidationError(
                        "Duplicate record ID."
                    )

                seen_ids.add(record["id"])

                valid_records.append(record.copy())

            except DataValidationError as error:

                rejected_records.append({
                    "record_type": record_type,
                    "record_id": (
                        record.get("id")
                        if isinstance(record, dict)
                        else None
                    ),
                    "error": str(error)
                })

    valid_count = (
        len(valid_fuel) +
        len(valid_maintenance)
    )

    return {
        "fuel_records": valid_fuel,
        "maintenance_records": valid_maintenance,
        "rejected_records": rejected_records,
        "input_count": data["record_count"],
        "valid_count": valid_count,
        "rejected_count": len(rejected_records),
        "record_count": valid_count
    }
