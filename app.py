
import os

from datetime import timedelta, date
from dotenv import load_dotenv

from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    session
)

from flask_wtf.csrf import CSRFProtect

load_dotenv()

from config import Config
from database.db import init_app as init_database

# Routes
from routes.auth import auth, login_required
from routes.users import users_bp
from models.user import User
from routes.vehicles import vehicles_bp
from routes.fuel import fuel_bp
from routes.maintenance import maintenance_bp
from routes.reports import reports_bp
from routes.api import api_bp
from routes.pipeline import pipeline_bp
from routes.api_v2 import api_bp as api_v2_bp
from routes.architecture import architecture_bp
from routes.compare import compare_bp

# Models
from models.vehicle import Vehicle
from models.fuel import FuelLog
from models.maintenance import Maintenance
from models.reports import Report

# Chart generation
from routes.reports import generate_expense_chart


app = Flask(__name__)

app.config.from_object(Config)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is missing from .env")

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)

csrf = CSRFProtect(app)


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

init_database(app)


# ==========================================
# BLUEPRINT REGISTRATION
# ==========================================

app.register_blueprint(auth)
app.register_blueprint(users_bp)
app.register_blueprint(vehicles_bp)
app.register_blueprint(fuel_bp)
app.register_blueprint(maintenance_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(api_bp)
app.register_blueprint(pipeline_bp)
app.register_blueprint(api_v2_bp)
app.register_blueprint(architecture_bp)
app.register_blueprint(compare_bp)

from flask import request, jsonify
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException
from services.api_helpers import api_error
@app.errorhandler(CSRFError)
def csrf_error(exc):
    if request.path.startswith("/api/v2/"):
        return api_error("Security validation failed. Refresh the page and try again.", 400, "CSRF_VALIDATION_FAILED")
    if request.path.startswith("/api/"):
        return jsonify(error=exc.description), 400
    return exc.description, 400


# ==========================================
# HOME
# ==========================================

@app.get("/architecture")
@login_required
def architecture():
    from flask import send_from_directory
    return send_from_directory(app.root_path + "/docs", "architecture.html")


@app.route("/")
def home():

    if "user_id" in session:

        return redirect(url_for("dashboard"))

    return redirect(url_for("auth.login"))


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") != "fleet_owner":
        return render_template("employee_dashboard.html", active_page="dashboard", vehicles=Vehicle.get_all() if session.get("role") == "mechanic" else User.get_assigned_vehicles(session["user_id"]))


    today = date.today()


    # ======================================
    # VEHICLE STATISTICS
    # ======================================

    total_vehicles = Vehicle.count()


    # ======================================
    # CURRENT MONTH EXPENSE SUMMARY
    # ======================================

    monthly_summary = Report.get_summary(
        today.year,
        today.month
    )

    monthly_fuel_expense = (
        monthly_summary["fuel_expense"]
    )

    monthly_maintenance_expense = (
        monthly_summary["maintenance_expense"]
    )

    monthly_combined_expense = (
        monthly_summary["combined_expense"]
    )

    monthly_maintenance_records = (
        monthly_summary["total_maintenance_records"]
    )

    monthly_fuel_transactions = (
        monthly_summary["total_transactions"]
    )

    monthly_fuel_liters = (
        monthly_summary["total_liters"]
    )


    # ======================================
    # ANNUAL EXPENSE SUMMARY
    # ======================================

    annual_summary = Report.get_summary(
        today.year
    )

    annual_fuel_expense = (
        annual_summary["fuel_expense"]
    )

    annual_maintenance_expense = (
        annual_summary["maintenance_expense"]
    )

    annual_combined_expense = (
        annual_summary["combined_expense"]
    )

    annual_maintenance_records = (
        annual_summary["total_maintenance_records"]
    )


    # ======================================
    # FUEL PERFORMANCE STATISTICS
    # ======================================

    average_efficiency = (
        FuelLog.get_average_efficiency()
    )

    total_fuel_expense = (
        FuelLog.get_total_expense()
    )

    total_fuel_logs = FuelLog.count()

    monthly_average_efficiency = (
        monthly_summary["average_efficiency"]
    )

    monthly_cost_per_km = (
        monthly_summary["cost_per_km"]
    )

    monthly_distance = (
        monthly_summary["total_distance"]
    )


    # ======================================
    # RECENT FUEL TRANSACTIONS
    # ======================================

    fuel_logs = FuelLog.get_all()

    recent_fuel_logs = fuel_logs[:5]

        # ======================================
    # GAS STATION PRICE COMPARISON
    # ======================================

    gas_station_prices = FuelLog.get_gas_station_comparison()

    gas_station_comparison = {}

    for station in gas_station_prices:

        fuel_type = station["fuel_type"]

        if fuel_type not in gas_station_comparison:
            gas_station_comparison[fuel_type] = []

        gas_station_comparison[fuel_type].append(dict(station))


    # ======================================
    # MONTHLY EXPENSE BREAKDOWN
    # ======================================

    expense_breakdown = (
        Report.get_monthly_expense_breakdown(
            today.year
        )
    )

    monthly_fuel_expenses = (
        expense_breakdown["fuel"]
    )

    monthly_maintenance_expenses = (
        expense_breakdown["maintenance"]
    )

    monthly_combined_expenses = (
        expense_breakdown["combined"]
    )

    # Preserve compatibility with the old template.

    monthly_expenses = monthly_fuel_expenses


    # ======================================
    # CHECK AVAILABLE EXPENSE DATA
    # ======================================

    has_fuel_data = any(
        expense > 0
        for expense in monthly_fuel_expenses
    )

    has_maintenance_data = any(
        expense > 0
        for expense in monthly_maintenance_expenses
    )

    has_expense_data = (
        has_fuel_data or has_maintenance_data
    )


    # ======================================
    # COMBINED EXPENSE CHART
    # ======================================

    expense_chart = (
        generate_expense_chart(
            monthly_fuel_expenses,
            monthly_maintenance_expenses
        )
        if has_expense_data
        else None
    )


    # ======================================
    # MONTHLY EXPENSE DISTRIBUTION
    # ======================================

    fuel_percentage = (
        round(
            monthly_fuel_expense
            / monthly_combined_expense * 100,
            1
        )
        if monthly_combined_expense > 0
        else 0
    )

    maintenance_percentage = (
        round(
            monthly_maintenance_expense
            / monthly_combined_expense * 100,
            1
        )
        if monthly_combined_expense > 0
        else 0
    )


    # ======================================
    # MAINTENANCE SCHEDULES
    # ======================================

    maintenance_schedules = Maintenance.get_all()

    maintenance_alerts = []

    for schedule in maintenance_schedules:

        # Mileage-based maintenance

        if schedule["schedule_type"] == "mileage":

            if (
                schedule["next_due_odometer"] is not None
                and schedule["current_odometer"] is not None
                and schedule["current_odometer"]
                >= schedule["next_due_odometer"]
            ):

                maintenance_alerts.append(schedule)

        # Date-based maintenance

        elif schedule["schedule_type"] == "date":

            if (
                schedule["next_due_date"]
                and schedule["next_due_date"]
                <= today.isoformat()
            ):

                maintenance_alerts.append(schedule)


    total_maintenance_schedules = len(
        maintenance_schedules
    )

    total_maintenance_alerts = len(
        maintenance_alerts
    )


    # ======================================
    # RENDER DASHBOARD
    # ======================================

    return render_template(
        "dashboard.html",

        active_page="dashboard",

        # Vehicle statistics

        total_vehicles=total_vehicles,

        # Current month expenses

        monthly_fuel_expense=monthly_fuel_expense,

        monthly_maintenance_expense=(
            monthly_maintenance_expense
        ),

        monthly_combined_expense=(
            monthly_combined_expense
        ),

        monthly_maintenance_records=(
            monthly_maintenance_records
        ),

        monthly_fuel_transactions=(
            monthly_fuel_transactions
        ),

        monthly_fuel_liters=monthly_fuel_liters,

        # Annual expenses

        annual_fuel_expense=annual_fuel_expense,

        annual_maintenance_expense=(
            annual_maintenance_expense
        ),

        annual_combined_expense=(
            annual_combined_expense
        ),

        annual_maintenance_records=(
            annual_maintenance_records
        ),

        # Fuel performance

        average_efficiency=average_efficiency,

        total_fuel_expense=total_fuel_expense,

        total_fuel_logs=total_fuel_logs,

        monthly_average_efficiency=(
            monthly_average_efficiency
        ),

        monthly_cost_per_km=monthly_cost_per_km,

        monthly_distance=monthly_distance,

        # Fuel records

        recent_fuel_logs=recent_fuel_logs,

        fuel_logs=fuel_logs,

        # Gas station price comparison

        gas_station_comparison=gas_station_comparison,

        # Expense chart

        monthly_expenses=monthly_expenses,

        monthly_fuel_expenses=monthly_fuel_expenses,

        monthly_maintenance_expenses=(
            monthly_maintenance_expenses
        ),

        monthly_combined_expenses=(
            monthly_combined_expenses
        ),

        expense_chart=expense_chart,

        has_fuel_data=has_fuel_data,

        has_maintenance_data=has_maintenance_data,

        has_expense_data=has_expense_data,

        # Expense distribution

        fuel_percentage=fuel_percentage,

        maintenance_percentage=maintenance_percentage,

        # Maintenance schedules

        maintenance_schedules=maintenance_schedules,

        maintenance_alerts=maintenance_alerts,

        total_maintenance_schedules=(
            total_maintenance_schedules
        ),

        total_maintenance_alerts=(
            total_maintenance_alerts
        ),

        # Date information

        today=today.isoformat(),

        current_month=today.strftime("%B"),

        current_year=today.year
    )


# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(HTTPException)
def api_http_error(error):
    if request.path.startswith('/api/v2/') or request.path == '/api/v2':
        response, status = api_error('The request could not be completed.', error.code or 500)
        for header in ('Allow', 'Retry-After', 'WWW-Authenticate'):
            for value in error.get_response().headers.getlist(header):
                response.headers.add(header, value)
        return response, status
    if request.path.startswith('/api/'):
        response = jsonify(error=error.description)
        for header in ('Allow', 'Retry-After', 'WWW-Authenticate'):
            for value in error.get_response().headers.getlist(header):
                response.headers.add(header, value)
        return response, error.code
    return error.get_response()

@app.errorhandler(403)
def forbidden(error):
    if request.path.startswith('/api/'):
        return api_http_error(error)

    return render_template(
        "placeholder.html",
        active_page="",
        page_title="Access Denied",
        page_description=(
            "You do not have permission "
            "to access this resource."
        ),
        page_icon="bi bi-shield-lock"
    ), 403


# ==========================================
# RUN APPLICATION
# ==========================================

@app.get("/compare/legacy")
@login_required
def compare_legacy_page():
    return render_template("compare_legacy.html", active_page="compare")


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
