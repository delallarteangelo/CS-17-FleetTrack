import math
import sqlite3
from functools import wraps
from flask import Blueprint, g, jsonify, request, url_for
from database.db import get_db
from models.vehicle import Vehicle
from models.user import User
from routes.vehicles import validate_vehicle_data

api_bp=Blueprint('api',__name__,url_prefix='/api')

def error(message,status): return jsonify(error=message),status

def access(owner=False):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            if g.get('user') is None: return error('Authentication required',401)
            if owner and g.user['role']!='fleet_owner': return error('Access denied',403)
            return fn(*args,**kwargs)
        return wrapped
    return decorator

def vehicle_payload():
    data=request.get_json(silent=True)
    if not isinstance(data,dict): raise ValueError('JSON object required')
    try: result=validate_vehicle_data(data)
    except (TypeError,AttributeError,OverflowError) as exc: raise ValueError('Invalid field type') from exc
    if not math.isfinite(result['current_odometer']): raise ValueError('Invalid odometer')
    return result

@api_bp.get('/vehicles')
@access()
def vehicles():
    return jsonify([dict(v) for v in Vehicle.get_all() if User.has_vehicle_access(g.user['id'],v['id'])])

@api_bp.get('/vehicles/<int:vehicle_id>')
@access()
def vehicle(vehicle_id):
    row=Vehicle.get_by_id(vehicle_id)
    if row is None: return error('Vehicle not found',404)
    if not User.has_vehicle_access(g.user['id'],vehicle_id): return error('Access denied',403)
    return jsonify(dict(row))

@api_bp.post('/vehicles')
@access(True)
def create_vehicle():
    try: vid=Vehicle.create(vehicle_payload())
    except ValueError as exc: return error(str(exc),400)
    except sqlite3.IntegrityError: get_db().rollback(); return error('Vehicle conflicts with existing record',409)
    return jsonify(dict(Vehicle.get_by_id(vid))),201,{'Location':url_for('api.vehicle',vehicle_id=vid)}

@api_bp.put('/vehicles/<int:vehicle_id>')
@access(True)
def update_vehicle(vehicle_id):
    if Vehicle.get_by_id(vehicle_id) is None: return error('Vehicle not found',404)
    try: Vehicle.update(vehicle_id,vehicle_payload())
    except ValueError as exc: return error(str(exc),400)
    except sqlite3.IntegrityError: get_db().rollback(); return error('Vehicle conflicts with existing record',409)
    return jsonify(dict(Vehicle.get_by_id(vehicle_id)))

@api_bp.delete('/vehicles/<int:vehicle_id>')
@access(True)
def delete_vehicle(vehicle_id):
    if Vehicle.get_by_id(vehicle_id) is None: return error('Vehicle not found',404)
    try: Vehicle.delete(vehicle_id)
    except sqlite3.IntegrityError: get_db().rollback(); return error('Vehicle has related records',409)
    return '',204


from datetime import date
from werkzeug.exceptions import HTTPException
from models.fuel import FuelLog
from models.maintenance import Maintenance
from models.reports import Report
from routes.fuel import validate_fuel_data
from routes.maintenance import validate_maintenance_data
from services.holiday_compat import holidays, check
from services.holidays import HolidayError

@api_bp.errorhandler(HTTPException)
def http_error(exc):
    return error(exc.description, exc.code)

def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError('JSON object required')
    return data

def records(model, roles):
    if g.user['role'] not in roles:
        return error('Access denied', 403)
    return jsonify([dict(r) for r in model.get_all() if User.has_vehicle_access(g.user['id'], r['vehicle_id']) and (model is not FuelLog or g.user['role'] != 'driver' or r['created_by'] == g.user['id'])])

def create_record(model, validator, roles):
    if g.user['role'] not in roles:
        return error('Access denied', 403)
    try:
        data = validator(payload())
        if any(isinstance(v, float) and not math.isfinite(v) for v in data.values()):
            raise ValueError('Numeric values must be finite')
        data['created_by'] = g.user['id']
        rid = model.create(data)
        return jsonify(dict(model.get_by_id(rid))), 201
    except (ValueError, TypeError, AttributeError, OverflowError) as exc:
        get_db().rollback()
        return error(str(exc), 400)
    except sqlite3.IntegrityError:
        get_db().rollback()
        return error('Record conflict', 409)

@api_bp.get('/fuel-logs')
@access()
def fuel_list():
    return records(FuelLog, ('fleet_owner','driver'))

@api_bp.post('/fuel-logs')
@access()
def fuel_create():
    return create_record(FuelLog, validate_fuel_data, ('fleet_owner','driver'))

@api_bp.get('/maintenance')
@access()
def maintenance_list():
    return records(Maintenance, ('fleet_owner','mechanic'))

@api_bp.post('/maintenance')
@access()
def maintenance_create():
    return create_record(Maintenance, validate_maintenance_data, ('fleet_owner','mechanic'))

@api_bp.get('/reports')
@access(True)
def reports():
    try:
        year = int(request.args.get('year', date.today().year))
        month = int(request.args['month']) if 'month' in request.args else None
        if not 1900 <= year <= 2100 or (month is not None and not 1 <= month <= 12):
            raise ValueError('Invalid year or month')
        return jsonify(Report.get_summary(year, month))
    except ValueError as exc:
        return error(str(exc),400)

@api_bp.get('/holidays/<int:year>')
@access()
def holiday_list(year):
    if g.user['role'] not in ('fleet_owner', 'mechanic'):
        return error('Access denied', 403)
    try:
        return jsonify(holidays(year))
    except ValueError as exc:
        return error(str(exc), 400)
    except HolidayError as exc:
        return error(str(exc), 503)

@api_bp.get('/holidays/check')
@access()
def holiday_check():
    if g.user['role'] not in ('fleet_owner', 'mechanic'):
        return error('Access denied', 403)
    try:
        return jsonify(check(date.fromisoformat(request.args.get('date', ''))))
    except ValueError:
        return error('Valid ISO date required', 400)
    except HolidayError as exc:
        return error(str(exc), 503)


# Pipeline endpoints retain their own envelope for the monitoring UI.
from flask import current_app
from routes.pipeline import load_execution_report, build_stage_details, load_verified_analytics
from services.api_helpers import api_success, api_error, api_role_required
from services.exceptions import PipelineError

@api_bp.errorhandler(PipelineError)
def handle_pipeline_error(exc):
    current_app.logger.error("Pipeline API error: %s", exc)
    return api_error("Pipeline results are currently unavailable.", 503, "PIPELINE_UNAVAILABLE")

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


# Additive modern read endpoints: keep the legacy array/object response contracts.
from routes import api_v2 as modern
from services.exceptions import DataValidationError

for rule, handler in (
    ('/health', modern.health_check),
    ('/fuel-logs/<int:log_id>', modern.get_fuel_log),
    ('/maintenance-schedules', modern.list_maintenance_schedules),
    ('/maintenance-schedules/<int:schedule_id>', modern.get_maintenance_schedule),
    ('/maintenance-records', modern.list_maintenance_records),
    ('/maintenance-records/<int:record_id>', modern.get_maintenance_record),
    ('/reports/summary', modern.get_report_summary),
    ('/reports/monthly', modern.get_monthly_report),
    ('/reports/vehicles', modern.get_vehicle_report_list),
):
    api_bp.add_url_rule(rule, endpoint=handler.__name__, view_func=handler, methods=['GET'])

api_bp.register_error_handler(DataValidationError, modern.handle_validation_error)
api_bp.register_error_handler(sqlite3.Error, modern.handle_database_error)

@api_bp.post('/pipeline/run')
@api_role_required('fleet_owner')
def run_pipeline_api():
    """Execute a fresh snapshot. Global CSRF protection applies."""
    from pipeline.run import run_pipeline
    try:
        result = run_pipeline()
    except (PipelineError, OSError):
        current_app.logger.exception('Pipeline API execution failed')
        return api_error('Pipeline execution is unavailable.', 503, 'PIPELINE_UNAVAILABLE')
    if result['execution']['status'] != 'success':
        return api_error('Pipeline execution failed. Review the latest execution.', 409, 'PIPELINE_FAILED')
    return api_success(data=result, message='Pipeline completed successfully.')

@api_bp.get('/holidays/details/<int:year>')
@api_role_required('fleet_owner', 'mechanic')
def holiday_details(year):
    from services.holiday_advisory import HolidayAdvisory
    result = HolidayAdvisory.get_holidays(year)
    return api_success(data=result) if result['status'] != 'unavailable' else api_error(result['message'], 503, 'HOLIDAYS_UNAVAILABLE')

# New execution and holiday-detail routes are also available on the modern prefix.
modern.api_bp.add_url_rule('/pipeline/run', view_func=run_pipeline_api, methods=['POST'])
modern.api_bp.add_url_rule('/holidays/details/<int:year>', view_func=holiday_details, methods=['GET'])
