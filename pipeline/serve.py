"""Stage 6: Retrieve and validate stored fleet analytics."""

import json
from decimal import Decimal, InvalidOperation

from pathlib import Path

from pipeline.store import RESULT_FILE
from pipeline.repository import PipelineRepository
from services.exceptions import PipelineError


def validate_results(data):
    """Validate analytics retrieved from SQLite or JSON."""

    if not isinstance(data, dict):

        raise PipelineError(
            "Serve",
            "Invalid pipeline results format."
        )

    required_fields = {
        "schema_version",
        "generated_at",
        "summary",
        "monthly_expenses",
        "vehicle_expenses",
        "record_count",
        "rejected_count",
        "rejected_records"
    }

    missing_fields = required_fields - data.keys()

    if missing_fields:

        raise PipelineError(
            "Serve",
            "Missing required fields: "
            + ", ".join(sorted(missing_fields))
        )

    if data["schema_version"] != 1:

        raise PipelineError(
            "Serve",
            "Unsupported results schema version."
        )

    summary = data["summary"]

    if not isinstance(summary, dict):

        raise PipelineError(
            "Serve",
            "Invalid analytics summary."
        )

    required_summary_fields = {
        "fuel_records",
        "maintenance_records",
        "total_records",
        "fuel_expense",
        "maintenance_expense",
        "combined_expense",
        "total_fuel_liters",
        "fuel_percentage",
        "maintenance_percentage",
        "vehicles_with_expenses",
        "totals_verified"
    }

    missing_summary_fields = (
        required_summary_fields - summary.keys()
    )

    if missing_summary_fields:

        raise PipelineError(
            "Serve",
            "Missing summary fields: "
            + ", ".join(sorted(missing_summary_fields))
        )

    for field in (
        "monthly_expenses",
        "vehicle_expenses",
        "rejected_records"
    ):

        if not isinstance(data[field], list):

            raise PipelineError(
                "Serve",
                f"Invalid format for {field}."
            )

    for field in (
        "record_count",
        "rejected_count"
    ):

        if type(data[field]) is not int or data[field] < 0:

            raise PipelineError(
                "Serve",
                f"Invalid value for {field}."
            )

    if summary["total_records"] != data["record_count"]:

        raise PipelineError(
            "Serve",
            "Stored record counts do not match."
        )

    if summary["totals_verified"] is not True:

        raise PipelineError(
            "Serve",
            "Stored expense totals are not verified."
        )

    # Recalculate key invariants rather than trusting a stored boolean alone.
    def amount(value):
        if type(value) not in (int, float):
            raise PipelineError("Serve", "Invalid monetary value.")
        number = Decimal(str(value))
        if not number.is_finite() or number < 0:
            raise PipelineError("Serve", "Invalid monetary value.")
        return number

    def count(value):
        if type(value) is not int or value < 0:
            raise PipelineError("Serve", "Invalid record count.")
        return value

    try:
        fuel = amount(summary["fuel_expense"])
        maintenance = amount(summary["maintenance_expense"])
        combined = amount(summary["combined_expense"])
        if fuel + maintenance != combined:
            raise PipelineError("Serve", "Stored totals do not balance.")
        if count(summary["fuel_records"]) + count(summary["maintenance_records"]) != data["record_count"]:
            raise PipelineError("Serve", "Expense counts do not balance.")
        if len(data["rejected_records"]) != data["rejected_count"]:
            raise PipelineError("Serve", "Rejected records do not match the count.")
        if count(summary["vehicles_with_expenses"]) != len(data["vehicle_expenses"]):
            raise PipelineError("Serve", "Vehicle count does not match grouped results.")
        amount(summary["total_fuel_liters"])
        for group in (data["monthly_expenses"], data["vehicle_expenses"]):
            group_fuel = group_maintenance = Decimal("0.00")
            group_count = 0
            for bucket in group:
                bucket_fuel = amount(bucket["fuel_expense"])
                bucket_maintenance = amount(bucket["maintenance_expense"])
                if bucket_fuel + bucket_maintenance != amount(bucket["combined_expense"]):
                    raise PipelineError("Serve", "Grouped expense totals do not balance.")
                group_fuel += bucket_fuel
                group_maintenance += bucket_maintenance
                group_count += count(bucket["record_count"])
            if (group_fuel, group_maintenance, group_count) != (fuel, maintenance, data["record_count"]):
                raise PipelineError("Serve", "Grouped analytics do not match the summary.")
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise PipelineError("Serve", "Stored analytics are malformed.") from exc

    return data


def serve_data(
    input_path=None,
    *,
    run_id=None,
    allow_running=False
):
    """Retrieve analytics from SQLite or a JSON export."""

    try:

        if run_id is not None:

            if input_path is not None:

                raise PipelineError(
                    "Serve",
                    "Specify a run ID or a file path, not both."
                )

            if not isinstance(run_id, str) or not run_id.strip():

                raise PipelineError(
                    "Serve",
                    "Invalid pipeline run ID."
                )

            try:

                data = PipelineRepository.get_results(
                    run_id,
                    allow_running=allow_running
                )

            except PipelineError as error:

                raise PipelineError(
                    "Serve",
                    f"Database retrieval failed: {error}"
                ) from error

            if data is None:

                raise PipelineError(
                    "Serve",
                    "Analytics are unavailable for this execution."
                )

            if data.get("run_id") != run_id:

                raise PipelineError(
                    "Serve",
                    "Analytics do not match the requested execution."
                )

        else:

            source = (
                Path(input_path)
                if input_path is not None
                else RESULT_FILE
            )

            if not source.is_file():

                raise PipelineError(
                    "Serve",
                    "Pipeline results are unavailable. "
                    "Run the pipeline first."
                )

            with source.open(
                mode="r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

        return validate_results(data)

    except PipelineError:
        raise

    except json.JSONDecodeError as error:

        raise PipelineError(
            "Serve",
            "Stored pipeline results contain invalid JSON."
        ) from error

    except (OSError, TypeError, ValueError) as error:

        raise PipelineError(
            "Serve",
            f"Unable to retrieve pipeline results: {error}"
        ) from error


def get_dashboard_data(input_path=None, *, run_id=None):
    """Prepare verified analytics for dashboard consumption."""

    data = serve_data(
        input_path,
        run_id=run_id
    )

    return {
        "run_id": data.get("run_id"),
        "generated_at": data["generated_at"],
        "summary": data["summary"],
        "monthly_expenses": data["monthly_expenses"],
        "vehicle_expenses": data["vehicle_expenses"],
        "record_count": data["record_count"],
        "rejected_count": data["rejected_count"],
        "status": "success"
    }