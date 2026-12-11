
import base64
import calendar
import math

from io import BytesIO
from datetime import date

import matplotlib

matplotlib.use("Agg")

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

from flask import (
    Blueprint,
    render_template,
    request
)

from database.db import get_db
from models.reports import Report
from routes.auth import login_required, role_required


reports_bp = Blueprint("reports", __name__)


# ==========================================
# CHART CONFIGURATION
# ==========================================

MONTHS = [
    "Jan", "Feb", "Mar", "Apr",
    "May", "Jun", "Jul", "Aug",
    "Sep", "Oct", "Nov", "Dec"
]

MONTH_POSITIONS = list(range(12))

BACKGROUND = "#111827"
TEXT_COLOR = "#94a3b8"
GRID_COLOR = "#253247"

BLUE = "#3b82f6"
GREEN = "#10b981"
PURPLE = "#8b5cf6"
ORANGE = "#f59e0b"


# ==========================================
# CHART STYLING
# ==========================================

def style_chart(fig, ax):

    fig.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)

    ax.tick_params(
        axis="both",
        colors=TEXT_COLOR,
        labelsize=9,
        length=0,
        pad=8
    )

    ax.grid(
        axis="y",
        color=GRID_COLOR,
        linestyle="--",
        linewidth=0.7,
        alpha=0.6
    )

    ax.set_axisbelow(True)

    for spine in ax.spines.values():

        spine.set_visible(False)

    # Always display all 12 months.

    ax.set_xticks(MONTH_POSITIONS)
    ax.set_xticklabels(MONTHS)

    ax.set_xlim(-0.6, 11.6)


# ==========================================
# AUTOMATIC Y-AXIS SCALING
# ==========================================

def scale_chart(ax, data, minimum=1):

    valid_values = [
        float(value)
        for value in data
        if value is not None
        and math.isfinite(float(value))
        and float(value) >= 0
    ]

    highest_value = max(
        valid_values,
        default=0
    )

    upper_limit = max(
        highest_value * 1.20,
        minimum
    )

    ax.set_ylim(0, upper_limit)

    ax.yaxis.set_major_locator(
        MaxNLocator(
            nbins=5,
            min_n_ticks=3
        )
    )


# ==========================================
# EMPTY CHART MESSAGE
# ==========================================

def show_empty_message(ax, message):

    ax.text(
        0.5,
        0.5,
        message,
        transform=ax.transAxes,
        horizontalalignment="center",
        verticalalignment="center",
        color=TEXT_COLOR,
        fontsize=11
    )


# ==========================================
# NUMBER FORMATTING
# ==========================================

def format_axis_number(value):

    if abs(value - round(value)) < 0.000001:

        return f"{value:,.0f}"

    return f"{value:,.2f}".rstrip("0").rstrip(".")


# ==========================================
# CONVERT CHART TO BASE64
# ==========================================

def encode_chart(fig):

    try:
        with BytesIO() as buffer:

            fig.savefig(
                buffer,
                format="png",
                dpi=200,
                bbox_inches="tight",
                pad_inches=0.15,
                facecolor=fig.get_facecolor()
            )

            buffer.seek(0)

            image = base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")
    finally:
        fig.clear()

    return image


# ==========================================
# MONTHLY EXPENSE CHART
# ==========================================

def generate_expense_chart(
    data,
    maintenance_data=None
):

    fig = Figure(figsize=(12, 3.8))

    ax = fig.subplots()

    style_chart(fig, ax)

    # Maintain compatibility with the dashboard.

    if maintenance_data is None:

        ax.bar(
            MONTH_POSITIONS,
            data,
            color=BLUE,
            width=0.55,
            zorder=3,
            label="Fuel Expenses"
        )

        all_values = list(data)

    else:

        bar_width = 0.34

        fuel_positions = [
            month - bar_width / 2
            for month in MONTH_POSITIONS
        ]

        maintenance_positions = [
            month + bar_width / 2
            for month in MONTH_POSITIONS
        ]

        ax.bar(
            fuel_positions,
            data,
            width=bar_width,
            color=BLUE,
            label="Fuel Expenses",
            zorder=3
        )

        ax.bar(
            maintenance_positions,
            maintenance_data,
            width=bar_width,
            color=ORANGE,
            label="Maintenance Expenses",
            zorder=3
        )

        all_values = (
            list(data) +
            list(maintenance_data)
        )

        ax.legend(
            loc="upper left",
            frameon=False,
            labelcolor=TEXT_COLOR,
            fontsize=9,
            ncol=2
        )

    # Set the Y-axis after plotting.

    scale_chart(
        ax,
        all_values,
        minimum=100
    )

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, position:
            f"₱{format_axis_number(value)}"
        )
    )

    if not any(value > 0 for value in all_values):

        show_empty_message(
            ax,
            "No expense records available"
        )

    fig.tight_layout(pad=1.5)

    return encode_chart(fig)


# ==========================================
# MONTHLY FUEL CONSUMPTION CHART
# ==========================================

def generate_consumption_chart(data):

    fig = Figure(figsize=(9, 3.8))

    ax = fig.subplots()

    style_chart(fig, ax)

    ax.plot(
        MONTH_POSITIONS,
        data,
        color=GREEN,
        linewidth=2.5,
        marker="o",
        markersize=5,
        zorder=3
    )

    ax.fill_between(
        MONTH_POSITIONS,
        data,
        color=GREEN,
        alpha=0.12
    )

    scale_chart(
        ax,
        data,
        minimum=10
    )

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, position:
            f"{format_axis_number(value)} L"
        )
    )

    if not any(value > 0 for value in data):

        show_empty_message(
            ax,
            "No fuel consumption records available"
        )

    fig.tight_layout(pad=1.5)

    return encode_chart(fig)


# ==========================================
# MONTHLY FUEL EFFICIENCY CHART
# ==========================================

def generate_efficiency_chart(data):

    fig = Figure(figsize=(9, 3.8))

    ax = fig.subplots()

    style_chart(fig, ax)

    # Missing efficiency values are not plotted.

    values = [
        value
        if value is not None and value > 0
        else float("nan")
        for value in data
    ]

    ax.plot(
        MONTH_POSITIONS,
        values,
        color=PURPLE,
        linewidth=2.5,
        marker="o",
        markersize=7,
        zorder=3
    )

    scale_chart(
        ax,
        values,
        minimum=5
    )

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda value, position:
            format_axis_number(value)
        )
    )

    ax.set_ylabel(
        "km/L",
        color=TEXT_COLOR,
        fontsize=9
    )

    if not any(
        value is not None and value > 0
        for value in data
    ):

        show_empty_message(
            ax,
            "Insufficient fuel efficiency data"
        )

    fig.tight_layout(pad=1.5)

    return encode_chart(fig)


# ==========================================
# REPORTS PAGE
# ==========================================

@reports_bp.route("/reports")
@role_required("fleet_owner")
def reports_page():

    db = get_db()

    today = date.today()


    # GET REPORT FILTERS

    selected_year = request.args.get(
        "year",
        today.year,
        type=int
    )

    selected_month = request.args.get(
        "month",
        0,
        type=int
    )

    selected_vehicle = request.args.get(
        "vehicle_id",
        0,
        type=int
    )


    # VALIDATE FILTERS

    if not 1900 <= selected_year <= 9999:

        selected_year = today.year

    if selected_month not in range(0, 13):

        selected_month = 0


    # GET REGISTERED VEHICLES

    vehicles = db.execute("""
        SELECT
            id,
            vehicle_name,
            plate_number,
            status
        FROM vehicles
        ORDER BY vehicle_name ASC
    """).fetchall()

    valid_vehicle_ids = [
        vehicle["id"]
        for vehicle in vehicles
    ]

    if selected_vehicle not in valid_vehicle_ids:

        selected_vehicle = 0


    # CONVERT ALL FILTERS TO NONE

    month_filter = (
        selected_month
        if selected_month > 0
        else None
    )

    vehicle_filter = (
        selected_vehicle
        if selected_vehicle > 0
        else None
    )


    # AVAILABLE REPORT YEARS

    years = Report.get_available_years()

    if today.year not in years:

        years.append(today.year)

    if selected_year not in years:

        years.append(selected_year)

    years.sort(reverse=True)


    # MONTH FILTER OPTIONS

    months = [
        {
            "value": month,
            "name": calendar.month_name[month]
        }
        for month in range(1, 13)
    ]


    # SUMMARY STATISTICS

    summary = Report.get_summary(
        selected_year,
        month_filter,
        vehicle_filter
    )


    # ANNUAL EXPENSE BREAKDOWN

    expense_breakdown = (
        Report.get_monthly_expense_breakdown(
            selected_year,
            vehicle_filter
        )
    )

    monthly_expenses = expense_breakdown["fuel"]

    monthly_fuel_expenses = expense_breakdown["fuel"]

    monthly_maintenance_expenses = (
        expense_breakdown["maintenance"]
    )

    monthly_combined_expenses = (
        expense_breakdown["combined"]
    )


    # ANNUAL FUEL CONSUMPTION

    monthly_consumption = (
        Report.get_monthly_consumption(
            selected_year,
            vehicle_filter
        )
    )


    # ANNUAL FUEL EFFICIENCY

    monthly_efficiency = (
        Report.get_monthly_efficiency(
            selected_year,
            vehicle_filter
        )
    )


    # GENERATE CHARTS

    expense_chart = generate_expense_chart(
        monthly_fuel_expenses,
        monthly_maintenance_expenses
    )

    consumption_chart = generate_consumption_chart(
        monthly_consumption
    )

    efficiency_chart = generate_efficiency_chart(
        monthly_efficiency
    )


    # EXPENSE DISTRIBUTION

    fuel_expense = summary["fuel_expense"]

    maintenance_expense = summary["maintenance_expense"]

    combined_expense = summary["combined_expense"]

    fuel_percentage = (
        round(
            fuel_expense / combined_expense * 100,
            1
        )
        if combined_expense > 0
        else 0
    )

    maintenance_percentage = (
        round(
            maintenance_expense / combined_expense * 100,
            1
        )
        if combined_expense > 0
        else 0
    )


    # VEHICLE-SPECIFIC REPORTS

    vehicle_reports = Report.get_vehicle_reports(
        selected_year,
        month_filter,
        vehicle_filter
    )


    # RENDER REPORTS PAGE

    return render_template(
        "reports.html",

        summary=summary,

        vehicles=vehicles,
        vehicle_reports=vehicle_reports,

        years=years,
        months=months,

        selected_year=selected_year,
        selected_month=selected_month,
        selected_vehicle=selected_vehicle,

        expense_chart=expense_chart,
        consumption_chart=consumption_chart,
        efficiency_chart=efficiency_chart,

        monthly_expenses=monthly_expenses,

        monthly_fuel_expenses=monthly_fuel_expenses,

        monthly_maintenance_expenses=(
            monthly_maintenance_expenses
        ),

        monthly_combined_expenses=(
            monthly_combined_expenses
        ),

        monthly_consumption=monthly_consumption,

        monthly_efficiency=monthly_efficiency,

        fuel_percentage=fuel_percentage,

        maintenance_percentage=maintenance_percentage,

        active_page="reports"
    )
