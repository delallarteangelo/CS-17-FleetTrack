
import sqlite3
from datetime import date
import calendar
from decimal import Decimal

from flask import Blueprint, current_app, g

from database.db import get_db
from models.vehicle import Vehicle
from models.fuel import FuelLog
from models.maintenance import Maintenance
from models.maintenance_record import MaintenanceRecord
from models.reports import Report
from services.analytics import ExpenseAnalytics
from routes.pipeline import (
    load_execution_report,
    build_stage_details,
    load_verified_analytics
)

from services.api_helpers import (
    api_success,
    api_error,
    api_role_required,
    api_has_vehicle_access,
    api_scope_vehicles,
    api_scope_records,
    get_integer_parameter
)

from services.exceptions import (
    DataValidationError,
    PipelineError
)


# ==========================================
# REST API BLUEPRINT
# ==========================================

api_bp = Blueprint(
    "api_v2",
    __name__,
    url_prefix="/api/v2"
)


# ==========================================
# API ERROR HANDLERS
# ==========================================

@api_bp.errorhandler(DataValidationError)
def handle_validation_error(error):

    return api_error(
        str(error),
        400,
        "VALIDATION_ERROR"
    )


@api_bp.errorhandler(PipelineError)
def handle_pipeline_error(error):

    current_app.logger.error(
        "Pipeline API error: %s",
        error
    )

    return api_error(
        "Pipeline results are currently unavailable.",
        503,
        "PIPELINE_UNAVAILABLE"
    )


@api_bp.errorhandler(sqlite3.Error)
def handle_database_error(error):

    current_app.logger.error(
        "Database API error: %s",
        error
    )

    return api_error(
        "The database is currently unavailable.",
        503,
        "DATABASE_UNAVAILABLE"
    )


@api_bp.errorhandler(403)
def handle_forbidden(error):

    return api_error(
        "You do not have permission to access this resource.",
        403,
        "ACCESS_DENIED"
    )


@api_bp.errorhandler(404)
def handle_not_found(error):

    return api_error(
        "The requested resource was not found.",
        404,
        "RESOURCE_NOT_FOUND"
    )


@api_bp.errorhandler(500)
def handle_internal_error(error):

    return api_error(
        "An unexpected server error occurred.",
        500,
        "INTERNAL_SERVER_ERROR"
    )


# ==========================================
# SYSTEM HEALTH CHECK
# ==========================================

@api_bp.route("/health", methods=["GET"])
def health_check():

    db = get_db()

    db.execute("SELECT 1").fetchone()

    return api_success(
        data={
            "application": "FleetTrack",
            "status": "healthy",
            "database": "connected",
            "api_version": "2.0"
        },
        message="FleetTrack API is operational."
    )


# ==========================================
# VEHICLE REST API
# ==========================================

@api_bp.route("/vehicles", methods=["GET"])
@api_role_required("fleet_owner", "driver", "mechanic")
def list_vehicles():

    limit = get_integer_parameter(
        "limit",
        default=20,
        minimum=1,
        maximum=100
    )

    offset = get_integer_parameter(
        "offset",
        default=0,
        minimum=0,
        maximum=2147483647
    )

    vehicles = api_scope_vehicles(
        Vehicle.get_all()
    )

    total = len(vehicles)

    paginated_vehicles = vehicles[
        offset:offset + limit
    ]

    return api_success(
        data={
            "vehicles": paginated_vehicles,
            "total": total,
            "count": len(paginated_vehicles),
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total
        },
        message="Vehicles retrieved successfully."
    )


@api_bp.route(
    "/vehicles/<int:vehicle_id>",
    methods=["GET"]
)
@api_role_required("fleet_owner", "driver", "mechanic")
def get_vehicle(vehicle_id):

    if vehicle_id < 1 or vehicle_id > 9223372036854775807:
        raise DataValidationError(
            "Invalid vehicle ID."
        )

    vehicle = Vehicle.get_by_id(vehicle_id)

    if vehicle is None or not api_has_vehicle_access(vehicle_id):

        return api_error(
            "Vehicle not found.",
            404,
            "VEHICLE_NOT_FOUND"
        )

    return api_success(
        data=dict(vehicle),
        message="Vehicle retrieved successfully."
    )


# ==========================================
# FUEL REST API
# ==========================================

@api_bp.route("/fuel-logs", methods=["GET"])
@api_role_required("fleet_owner", "driver")
def list_fuel_logs():

    limit = get_integer_parameter(
        "limit",
        default=20,
        minimum=1,
        maximum=100
    )

    offset = get_integer_parameter(
        "offset",
        default=0,
        minimum=0,
        maximum=2147483647
    )

    vehicle_id = get_integer_parameter(
        "vehicle_id",
        default=None,
        minimum=1,
        maximum=9223372036854775807
    )

    # Validate access to the requested vehicle.

    if vehicle_id is not None:

        if not api_has_vehicle_access(vehicle_id):

            return api_error(
                "Vehicle not found.",
                404,
                "VEHICLE_NOT_FOUND"
            )

    # Retrieve only accessible records.

    logs = api_scope_records(
        FuelLog.get_all()
    )

    # Drivers can only view their own transactions.

    if g.user["role"] == "driver":

        logs = [
            log for log in logs
            if log["created_by"] == g.user["id"]
        ]

    # Apply optional vehicle filtering.

    if vehicle_id is not None:

        logs = [
            log for log in logs
            if log["vehicle_id"] == vehicle_id
        ]

    # Calculate totals before pagination.

    total = len(logs)

    total_expense = round(
        sum(log["total_cost"] for log in logs),
        2
    )

    total_liters = round(
        sum(log["fuel_liters"] for log in logs),
        2
    )

    paginated_logs = logs[
        offset:offset + limit
    ]

    return api_success(
        data={
            "fuel_logs": paginated_logs,
            "total": total,
            "count": len(paginated_logs),
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
            "vehicle_id": vehicle_id,
            "summary": {
                "total_transactions": total,
                "total_expense": total_expense,
                "total_liters": total_liters
            }
        },
        message="Fuel logs retrieved successfully."
    )


@api_bp.route(
    "/fuel-logs/<int:log_id>",
    methods=["GET"]
)
@api_role_required("fleet_owner", "driver")
def get_fuel_log(log_id):

    if log_id < 1 or log_id > 9223372036854775807:

        raise DataValidationError(
            "Invalid fuel log ID."
        )

    log = FuelLog.get_by_id(log_id)

    if log is None:

        return api_error(
            "Fuel log not found.",
            404,
            "FUEL_LOG_NOT_FOUND"
        )

    if not api_has_vehicle_access(log["vehicle_id"]):

        return api_error(
            "Fuel log not found.",
            404,
            "FUEL_LOG_NOT_FOUND"
        )

    if (
        g.user["role"] == "driver"
        and log["created_by"] != g.user["id"]
    ):

        return api_error(
            "Fuel log not found.",
            404,
            "FUEL_LOG_NOT_FOUND"
        )

    return api_success(
        data=dict(log),
        message="Fuel log retrieved successfully."
    )

# ==========================================
# GAS STATION COMPARISON API
# ==========================================

@api_bp.route(
    "/fuel-stations/comparison",
    methods=["GET"]
)
@api_role_required("fleet_owner")
def get_gas_station_comparison():

    stations = FuelLog.get_gas_station_comparison()

    return api_success(
        data={
            "stations": [dict(station) for station in stations],
            "total_stations": len(stations),
            "price_source": "Latest recorded fuel transactions"
        },
        message="Gas station comparison retrieved successfully."
    )

# ==========================================
# MAINTENANCE API HELPERS
# ==========================================

def get_maintenance_parameters():

    limit = get_integer_parameter(
        "limit",
        default=20,
        minimum=1,
        maximum=100
    )

    offset = get_integer_parameter(
        "offset",
        default=0,
        minimum=0,
        maximum=2147483647
    )

    vehicle_id = get_integer_parameter(
        "vehicle_id",
        default=None,
        minimum=1,
        maximum=9223372036854775807
    )

    return limit, offset, vehicle_id


def is_maintenance_due(schedule, today):

    if schedule["status"] != "Active":
        return False

    if schedule["schedule_type"] == "mileage":

        next_due = schedule["next_due_odometer"]

        return (
            next_due is not None
            and (schedule["current_odometer"] or 0) >= next_due
        )

    if schedule["schedule_type"] == "date":

        next_due = schedule["next_due_date"]

        return (
            next_due is not None
            and next_due <= today
        )

    return False


def maintenance_expense_total(records, field):

    total = sum(
        (
            Decimal(str(record[field]))
            for record in records
        ),
        Decimal("0.00")
    )

    return float(total.quantize(Decimal("0.01")))


# ==========================================
# MAINTENANCE SCHEDULE REST API
# ==========================================

@api_bp.route(
    "/maintenance-schedules",
    methods=["GET"]
)
@api_role_required("fleet_owner", "mechanic")
def list_maintenance_schedules():

    limit, offset, vehicle_id = get_maintenance_parameters()

    if vehicle_id is not None:

        if not api_has_vehicle_access(vehicle_id):

            return api_error(
                "Vehicle not found.",
                404,
                "VEHICLE_NOT_FOUND"
            )

    schedules = api_scope_records(
        Maintenance.get_all()
    )

    if vehicle_id is not None:

        schedules = [
            schedule for schedule in schedules
            if schedule["vehicle_id"] == vehicle_id
        ]

    today = date.today().isoformat()

    for schedule in schedules:

        schedule["is_due"] = is_maintenance_due(
            schedule,
            today
        )

    total = len(schedules)

    total_alerts = sum(
        1 for schedule in schedules
        if schedule["is_due"]
    )

    total_estimated_cost = maintenance_expense_total(
        schedules,
        "estimated_cost"
    )

    paginated_schedules = schedules[
        offset:offset + limit
    ]

    return api_success(
        data={
            "schedules": paginated_schedules,
            "total": total,
            "count": len(paginated_schedules),
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
            "vehicle_id": vehicle_id,
            "summary": {
                "total_schedules": total,
                "total_alerts": total_alerts,
                "total_estimated_cost": total_estimated_cost
            },
            "as_of_date": today
        },
        message="Maintenance schedules retrieved successfully."
    )


@api_bp.route(
    "/maintenance-schedules/<int:schedule_id>",
    methods=["GET"]
)
@api_role_required("fleet_owner", "mechanic")
def get_maintenance_schedule(schedule_id):

    if schedule_id < 1 or schedule_id > 9223372036854775807:

        raise DataValidationError(
            "Invalid maintenance schedule ID."
        )

    schedule = Maintenance.get_by_id(schedule_id)

    if (
        schedule is None
        or not api_has_vehicle_access(schedule["vehicle_id"])
    ):

        return api_error(
            "Maintenance schedule not found.",
            404,
            "MAINTENANCE_SCHEDULE_NOT_FOUND"
        )

    return api_success(
        data=dict(schedule),
        message="Maintenance schedule retrieved successfully."
    )


# ==========================================
# MAINTENANCE RECORD REST API
# ==========================================

@api_bp.route(
    "/maintenance-records",
    methods=["GET"]
)
@api_role_required("fleet_owner", "mechanic")
def list_maintenance_records():

    limit, offset, vehicle_id = get_maintenance_parameters()

    if vehicle_id is not None:

        if not api_has_vehicle_access(vehicle_id):

            return api_error(
                "Vehicle not found.",
                404,
                "VEHICLE_NOT_FOUND"
            )

    records = api_scope_records(
        MaintenanceRecord.get_all()
    )

    if vehicle_id is not None:

        records = [
            record for record in records
            if record["vehicle_id"] == vehicle_id
        ]

    total = len(records)

    total_expense = maintenance_expense_total(
        records,
        "actual_cost"
    )

    current_month = date.today().isoformat()[:7]

    monthly_records = [
        record for record in records
        if record["service_date"][:7] == current_month
    ]

    monthly_expense = maintenance_expense_total(
        monthly_records,
        "actual_cost"
    )

    paginated_records = records[
        offset:offset + limit
    ]

    return api_success(
        data={
            "maintenance_records": paginated_records,
            "total": total,
            "count": len(paginated_records),
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
            "vehicle_id": vehicle_id,
            "summary": {
                "total_records": total,
                "total_expense": total_expense,
                "monthly_expense": monthly_expense,
                "current_month": current_month
            }
        },
        message="Maintenance records retrieved successfully."
    )


@api_bp.route(
    "/maintenance-records/<int:record_id>",
    methods=["GET"]
)
@api_role_required("fleet_owner", "mechanic")
def get_maintenance_record(record_id):

    if record_id < 1 or record_id > 9223372036854775807:

        raise DataValidationError(
            "Invalid maintenance record ID."
        )

    record = MaintenanceRecord.get_by_id(record_id)

    if (
        record is None
        or not api_has_vehicle_access(record["vehicle_id"])
    ):

        return api_error(
            "Maintenance record not found.",
            404,
            "MAINTENANCE_RECORD_NOT_FOUND"
        )

    return api_success(
        data=dict(record),
        message="Maintenance record retrieved successfully."
    )


# ==========================================
# REPORT API HELPERS
# ==========================================

def get_report_parameters():

    year = get_integer_parameter(
        "year",
        default=date.today().year,
        minimum=1900,
        maximum=9999
    )

    month = get_integer_parameter(
        "month",
        default=0,
        minimum=0,
        maximum=12
    )

    vehicle_id = get_integer_parameter(
        "vehicle_id",
        default=0,
        minimum=0,
        maximum=9223372036854775807
    )

    return (
        year,
        month if month > 0 else None,
        vehicle_id if vehicle_id > 0 else None
    )


def build_report_filters(year, month, vehicle_id):

    return {
        "year": year,
        "month": month,
        "vehicle_id": vehicle_id
    }


def get_verified_report_summary(
    year,
    month=None,
    vehicle_id=None
):

    summary = Report.get_summary(
        year,
        month,
        vehicle_id
    )

    expenses = ExpenseAnalytics.get_summary(
        year=year,
        month=month,
        vehicle_id=vehicle_id
    )

    summary.update({
        "total_expense": expenses["fuel_expense"],
        "fuel_expense": expenses["fuel_expense"],
        "maintenance_expense": expenses["maintenance_expense"],
        "combined_expense": expenses["combined_expense"],
        "fuel_records": expenses["fuel_records"],
        "maintenance_records": expenses["maintenance_records"],
        "total_records": expenses["total_records"],
        "totals_verified": expenses["totals_verified"]
    })

    return summary


# ==========================================
# REPORT SUMMARY REST API
# ==========================================

@api_bp.route(
    "/reports/summary",
    methods=["GET"]
)
@api_role_required("fleet_owner")
def get_report_summary():

    year, month, vehicle_id = get_report_parameters()

    if vehicle_id is not None:

        if not api_has_vehicle_access(vehicle_id):

            return api_error(
                "Vehicle not found.",
                404,
                "VEHICLE_NOT_FOUND"
            )

    summary = get_verified_report_summary(
        year,
        month,
        vehicle_id
    )

    combined = summary["combined_expense"]

    fuel_percentage = (
        round(
            summary["fuel_expense"] / combined * 100,
            2
        )
        if combined > 0 else 0
    )

    maintenance_percentage = (
        round(
            summary["maintenance_expense"] / combined * 100,
            2
        )
        if combined > 0 else 0
    )

    available_years = sorted(
        set(
            Report.get_available_years()
            + [date.today().year, year]
        ),
        reverse=True
    )

    return api_success(
        data={
            "filters": build_report_filters(
                year,
                month,
                vehicle_id
            ),
            "summary": summary,
            "expense_distribution": {
                "fuel_percentage": fuel_percentage,
                "maintenance_percentage": maintenance_percentage
            },
            "available_years": available_years,
            "currency": "PHP"
        },
        message="Report summary retrieved successfully."
    )


# ==========================================
# MONTHLY REPORT REST API
# ==========================================

@api_bp.route(
    "/reports/monthly",
    methods=["GET"]
)
@api_role_required("fleet_owner")
def get_monthly_report():

    year, month, vehicle_id = get_report_parameters()

    if month is not None:

        raise DataValidationError(
            "Monthly reports cover the entire selected year. "
            "Omit the month parameter or use month=0."
        )

    if vehicle_id is not None:

        if not api_has_vehicle_access(vehicle_id):

            return api_error(
                "Vehicle not found.",
                404,
                "VEHICLE_NOT_FOUND"
            )

    breakdown = Report.get_monthly_expense_breakdown(
        year,
        vehicle_id
    )

    consumption = Report.get_monthly_consumption(
        year,
        vehicle_id
    )

    efficiency = Report.get_monthly_efficiency(
        year,
        vehicle_id
    )

    monthly_reports = []

    for index in range(12):

        monthly_reports.append({
            "month": index + 1,
            "month_name": calendar.month_name[index + 1],
            "fuel_expense": breakdown["fuel"][index],
            "maintenance_expense": breakdown["maintenance"][index],
            "combined_expense": breakdown["combined"][index],
            "fuel_liters": consumption[index],
            "fuel_efficiency": efficiency[index]
        })

    annual_summary = get_verified_report_summary(
        year,
        None,
        vehicle_id
    )

    return api_success(
        data={
            "filters": build_report_filters(
                year,
                None,
                vehicle_id
            ),
            "monthly_reports": monthly_reports,
            "annual_summary": annual_summary,
            "total_months": len(monthly_reports),
            "currency": "PHP",
            "units": {
                "fuel_liters": "L",
                "fuel_efficiency": "km/L"
            }
        },
        message="Monthly reports retrieved successfully."
    )


# ==========================================
# VEHICLE REPORT REST API
# ==========================================

@api_bp.route(
    "/reports/vehicles",
    methods=["GET"]
)
@api_role_required("fleet_owner")
def get_vehicle_report_list():

    year, month, vehicle_id = get_report_parameters()

    limit = get_integer_parameter(
        "limit",
        default=20,
        minimum=1,
        maximum=100
    )

    offset = get_integer_parameter(
        "offset",
        default=0,
        minimum=0,
        maximum=2147483647
    )

    if vehicle_id is not None:

        if not api_has_vehicle_access(vehicle_id):

            return api_error(
                "Vehicle not found.",
                404,
                "VEHICLE_NOT_FOUND"
            )

    reports = Report.get_vehicle_reports(
        year,
        month,
        vehicle_id
    )

    total = len(reports)

    paginated_reports = reports[
        offset:offset + limit
    ]

    summary = get_verified_report_summary(
        year,
        month,
        vehicle_id
    )

    return api_success(
        data={
            "filters": build_report_filters(
                year,
                month,
                vehicle_id
            ),
            "vehicle_reports": paginated_reports,
            "summary": summary,
            "total": total,
            "count": len(paginated_reports),
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
            "currency": "PHP"
        },
        message="Vehicle reports retrieved successfully."
    )


# ==========================================
# PIPELINE EXECUTION REST API
# ==========================================

@api_bp.route(
    "/pipeline/latest",
    methods=["GET"]
)
@api_role_required("fleet_owner")
def get_latest_pipeline_execution():
    """Retrieve the latest finalized pipeline execution."""

    execution = load_execution_report()

    if execution is None:

        return api_error(
            "No finalized pipeline execution found. "
            "Run the pipeline first.",
            404,
            "PIPELINE_NOT_EXECUTED"
        )

    stages = build_stage_details(execution)

    rejected_count = next(
        (
            stage["rejected_count"]
            for stage in stages
            if stage["name"] == "Validate"
        ),
        0
    )

    execution_details = {
        "run_id": execution["run_id"],
        "started_at": execution["started_at"],
        "finished_at": execution["finished_at"],
        "duration_ms": execution["duration_ms"],
        "status": execution["status"],
        "total_stages": execution["total_stages"],
        "successful_stages": execution["successful_stages"],
        "failed_stages": execution["failed_stages"],
        "rejected_count": rejected_count,
        "error": (
            "Pipeline execution failed."
            if execution["status"] == "failed"
            else None
        )
    }

    # Avoid exposing internal exception details.

    for stage in stages:

        if stage.get("error"):

            stage["error"] = (
                f"{stage['name']} stage failed."
            )

    return api_success(
        data={
            "execution": execution_details,
            "stages": stages,
            "expected_stages": 6,
            "results_eligible": (
                execution["status"] == "success"
            ),
            "storage": "SQLite",
            "timezone": "UTC"
        },
        message="Pipeline execution retrieved successfully."
    )


# ==========================================
# PIPELINE ANALYTICS REST API
# ==========================================

@api_bp.route(
    "/pipeline/results",
    methods=["GET"]
)
@api_role_required("fleet_owner")
def get_pipeline_results():
    """Retrieve verified analytics from the latest execution."""

    execution = load_execution_report()

    if execution is None:

        return api_error(
            "No finalized pipeline execution found. "
            "Run the pipeline first.",
            404,
            "PIPELINE_NOT_EXECUTED"
        )

    if execution["status"] != "success":

        return api_error(
            "The latest pipeline execution failed. "
            "Run the pipeline again to generate verified results.",
            409,
            "PIPELINE_EXECUTION_FAILED"
        )

    try:

        analytics = load_verified_analytics(
            execution
        )

        if analytics is None:

            raise PipelineError(
                "Serve",
                "Verified analytics are unavailable."
            )

    except (ValueError, TypeError, KeyError) as error:

        raise PipelineError(
            "Serve",
            "Stored analytics could not be verified."
        ) from error

    return api_success(
        data={
            "run_id": execution["run_id"],
            "generated_at": analytics["generated_at"],
            "schema_version": analytics["schema_version"],
            "summary": analytics["summary"],
            "monthly_expenses": analytics["monthly_expenses"],
            "vehicle_expenses": analytics["vehicle_expenses"],
            "record_count": analytics["record_count"],
            "rejected_count": analytics["rejected_count"],
            "status": "success",
            "currency": "PHP",
            "storage": "SQLite",
            "timezone": "UTC"
        },
        message="Verified pipeline analytics retrieved successfully."
    )
