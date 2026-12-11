import sqlite3
import math

from models.maintenance_record import MaintenanceRecord
from datetime import date, timedelta

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from database.db import get_db
from models.maintenance import Maintenance
from routes.auth import login_required, role_required, require_vehicle_access, scoped_vehicles, scoped_records
from flask import g
from models.user import User



maintenance_bp = Blueprint("maintenance", __name__)



def validate_maintenance_data(form):

    try:
        vehicle_id = int(form.get("vehicle_id", ""))
        maintenance_name = form.get("maintenance_name", "").strip()
        schedule_type = form.get("schedule_type", "")
        estimated_cost = float(form.get("estimated_cost") or 0)

    except (ValueError, TypeError):
        raise ValueError("Please enter valid maintenance information.")

    require_vehicle_access(vehicle_id)
    if vehicle_id <= 0:
        raise ValueError("Please select a vehicle.")

    if not maintenance_name:
        raise ValueError("Maintenance name is required.")

    if estimated_cost < 0:
        raise ValueError("Estimated cost cannot be negative.")

    if schedule_type not in ("mileage", "date"):
        raise ValueError("Please select a valid schedule type.")

    db = get_db()

    vehicle = db.execute("""
        SELECT *
        FROM vehicles
        WHERE id = ?
          AND status IN ('Active', 'Under Maintenance')
    """, (vehicle_id,)).fetchone()

    if vehicle is None:
        raise ValueError("Selected vehicle is not active or does not exist.")

    last_service_date = None
    last_service_odometer = None
    interval_km = None
    interval_days = None
    next_due_date = None
    next_due_odometer = None

    # MILEAGE-BASED SCHEDULE
    if schedule_type == "mileage":

        try:
            last_service_odometer = float(
                form.get("last_service_odometer", "")
            )
            interval_km = float(
                form.get("interval_km", "")
            )
        except (ValueError, TypeError):
            raise ValueError("Enter valid mileage information.")

        if last_service_odometer < 0 or interval_km <= 0:
            raise ValueError("Mileage values must be valid and positive.")

        current_odometer = vehicle["current_odometer"] or 0

        if last_service_odometer > current_odometer:
            raise ValueError(
                "Last service mileage cannot exceed the vehicle's recorded odometer."
            )

        next_due_odometer = last_service_odometer + interval_km

        # Service date is optional for mileage-based schedules.
        date_input = form.get("last_service_date", "").strip()

        if date_input:
            try:
                service_date = date.fromisoformat(date_input)
            except ValueError:
                raise ValueError("Invalid last service date.")

            if service_date > date.today():
                raise ValueError("Last service date cannot be in the future.")

            last_service_date = service_date.isoformat()

    # DATE-BASED SCHEDULE
    else:

        date_input = form.get("last_service_date", "").strip()

        if not date_input:
            raise ValueError("Last service date is required.")

        try:
            service_date = date.fromisoformat(date_input)
            interval_days = int(form.get("interval_days", ""))
        except (ValueError, TypeError):
            raise ValueError("Enter a valid service date and interval.")

        if service_date > date.today():
            raise ValueError("Last service date cannot be in the future.")

        if interval_days <= 0:
            raise ValueError("Maintenance interval must be positive.")

        last_service_date = service_date.isoformat()

        next_due_date = (
            service_date + timedelta(days=interval_days)
        ).isoformat()

    return {
        "vehicle_id": vehicle_id,
        "maintenance_name": maintenance_name,
        "schedule_type": schedule_type,
        "last_service_date": last_service_date,
        "last_service_odometer": last_service_odometer,
        "interval_km": interval_km,
        "interval_days": interval_days,
        "next_due_date": next_due_date,
        "next_due_odometer": next_due_odometer,
        "estimated_cost": estimated_cost,
        "notes": form.get("notes", "").strip()
    }


def validate_completion_data(form, schedule):

    try:

        service_date = date.fromisoformat(
            form.get("service_date", "")
        )

        odometer = float(
            form.get("odometer_reading", "")
        )

        actual_cost = float(
            form.get("actual_cost", "")
        )

    except (ValueError, TypeError):

        raise ValueError(
            "Please enter valid maintenance service information."
        )

    if service_date > date.today():

        raise ValueError(
            "Service date cannot be in the future."
        )

    if not math.isfinite(odometer) or odometer < 0:

        raise ValueError(
            "Please enter a valid odometer reading."
        )

    if not math.isfinite(actual_cost) or actual_cost < 0:

        raise ValueError(
            "Please enter a valid maintenance cost."
        )

    last_service_odometer = schedule["last_service_odometer"]

    if last_service_odometer is not None:

        if odometer < last_service_odometer:

            raise ValueError(
                "Odometer cannot be lower than "
                "the previous service reading."
            )

    if schedule["last_service_date"]:

        previous_date = date.fromisoformat(
            schedule["last_service_date"]
        )

        if service_date < previous_date:

            raise ValueError(
                "Service date cannot be earlier "
                "than the previous service date."
            )

    service_provider = form.get(
        "service_provider", ""
    ).strip()

    remarks = form.get(
        "remarks", ""
    ).strip()

    if len(service_provider) > 150:

        raise ValueError(
            "Service provider must not exceed 150 characters."
        )

    if len(remarks) > 1000:

        raise ValueError(
            "Remarks must not exceed 1000 characters."
        )

    return {
        "vehicle_id": schedule["vehicle_id"],
        "schedule_id": schedule["id"],
        "maintenance_name": schedule["maintenance_name"],
        "service_date": service_date.isoformat(),
        "odometer_reading": odometer,
        "actual_cost": actual_cost,
        "service_provider": service_provider,
        "remarks": remarks
    }


@maintenance_bp.route("/maintenance")
@role_required("fleet_owner", "mechanic")
def maintenance_list():

    schedules = scoped_records(Maintenance.get_all())

    today = date.today()

    maintenance_alerts = []

    for schedule in schedules:

        if schedule["schedule_type"] == "mileage":

            current = schedule["current_odometer"] or 0

            if current >= schedule["next_due_odometer"]:
                maintenance_alerts.append(schedule)

        elif schedule["schedule_type"] == "date":

            if schedule["next_due_date"] <= today.isoformat():
                maintenance_alerts.append(schedule)

    db = get_db()

    vehicles = db.execute("""
        SELECT *
        FROM vehicles
        WHERE status IN ('Active', 'Under Maintenance')
        ORDER BY vehicle_name
    """).fetchall()

    vehicles = scoped_vehicles(vehicles)
    # Group only schedules already authorized by scoped_records.
    mechanic = g.user["role"] == "mechanic"
    if mechanic:
        vehicles = scoped_vehicles(db.execute("SELECT * FROM vehicles ORDER BY id DESC").fetchall())
    grouped = {v["id"]: {"id": v["id"], "name": v["vehicle_name"], "plate": v["plate_number"], "type": v["vehicle_type"], "status": v["status"], "odometer": v["current_odometer"], "model": v["make_model"], "schedules": [], "overdue": 0} for v in vehicles} if mechanic else {}
    alert_ids = {item["id"] for item in maintenance_alerts}
    for schedule in schedules:
        group = grouped.setdefault(schedule["vehicle_id"], {
            "id": schedule["vehicle_id"],
            "name": schedule["vehicle_name"], "plate": schedule["plate_number"],
            "type": schedule["vehicle_type"], "schedules": [], "overdue": 0,
        })
        group["schedules"].append(schedule)
        group["overdue"] += int(schedule["id"] in alert_ids)
    vehicle_types = sorted({v["vehicle_type"] for v in vehicles if v["vehicle_type"]} | {v["type"] for v in grouped.values() if v["type"]})
    search = request.args.get("q", "").strip()
    selected_type = request.args.get("vehicle_type", "")
    selected_status = request.args.get("status", "") if mechanic else ""
    status_sort = request.args.get("status_sort", "")
    if status_sort not in ("asc", "desc"):
        status_sort = ""
    focus = request.args.get("vehicle_id", type=int)
    filtered = [v for v in grouped.values()
                if (not selected_status or v.get("status") == selected_status)
                and (not selected_type or v["type"] == selected_type)
                and search.casefold() in (v["name"] + " " + v["plate"]).casefold()]
    # Sort the whole filtered result before pagination. A group is overdue
    # if any of its services is due/overdue (the existing alert calculation).
    # Also sort each group's individual schedules using that same calculation.
    if status_sort:
        upcoming_first = status_sort == "desc"
        filtered.sort(key=lambda group: not bool(group["overdue"]), reverse=upcoming_first)
        for group in filtered:
            group["schedules"].sort(
                key=lambda schedule: schedule["id"] not in alert_ids,
                reverse=upcoming_first,
            )
    pages = max(1, (len(filtered) + 9) // 10)
    page = min(pages, max(1, request.args.get("page", 1, type=int)))
    if focus and not request.args.get("page"):
        page = next((i // 10 + 1 for i, v in enumerate(filtered) if v.get("id") == focus), page)
    return render_template(
        "maintenance.html",
        mechanic=mechanic, selected_status=selected_status, focus=focus,
        status_sort=status_sort,
        active_count=sum(v["status"] == "Active" for v in vehicles),
        servicing_count=sum(v["status"] == "Under Maintenance" for v in vehicles),
        schedules=schedules,
        groups=filtered[(page-1)*10:page*10],
        vehicle_types=vehicle_types, search=search, selected_type=selected_type,
        page=page, pages=pages, filtered_count=len(filtered),
        vehicles=vehicles,
        total_schedules=len(schedules),
        total_alerts=len(maintenance_alerts),
        alert_ids=[item["id"] for item in maintenance_alerts],
        today=today.isoformat(),
        active_page="maintenance"
    )


@maintenance_bp.route("/maintenance/add", methods=["GET", "POST"])
@role_required("fleet_owner", "mechanic")
def add_maintenance():

    db = get_db()

    vehicles = db.execute("""
        SELECT *
        FROM vehicles
        WHERE status IN ('Active', 'Under Maintenance')
        ORDER BY vehicle_name
    """).fetchall()

    if request.method == "POST":

        try:

            data = validate_maintenance_data(request.form)

            require_vehicle_access(data["vehicle_id"])
            data["created_by"] = g.user["id"]
            Maintenance.create(data)

            flash(
                "Maintenance schedule created successfully.",
                "success"
            )

            return redirect(
                url_for("maintenance.maintenance_list", vehicle_id=data["vehicle_id"])
            )

        except ValueError as error:
            flash(str(error), "error")

    vehicles = scoped_vehicles(vehicles)
    return render_template(
        "maintenance_form.html",
        vehicles=vehicles,
        schedule=None,
        page_title="Add Maintenance Schedule",
        active_page="maintenance"
    )



@maintenance_bp.route(
    "/maintenance/complete/<int:schedule_id>",
    methods=["GET", "POST"]
)
@role_required("fleet_owner", "mechanic")
def complete_maintenance(schedule_id):

    db = get_db()

    schedule = db.execute("""
        SELECT
            m.*,
            v.vehicle_name,
            v.plate_number,
            v.status AS vehicle_status,

            MAX(
                COALESCE(v.current_odometer, 0),
                COALESCE(
                    (
                        SELECT MAX(f.odometer_reading)
                        FROM fuel_logs f
                        WHERE f.vehicle_id = v.id
                    ), 0
                ),
                COALESCE(
                    (
                        SELECT MAX(mr.odometer_reading)
                        FROM maintenance_records mr
                        WHERE mr.vehicle_id = v.id
                    ), 0
                )
            ) AS current_odometer

        FROM maintenance_schedules m

        JOIN vehicles v
            ON m.vehicle_id = v.id

        WHERE m.id = ?

    """, (schedule_id,)).fetchone()

    if schedule is None:

        abort(404)

    require_vehicle_access(schedule["vehicle_id"])
    if schedule["status"] != "Active":

        flash(
            "This maintenance schedule is no longer active.",
            "error"
        )

        return redirect(
            url_for("maintenance.maintenance_list")
        )

    if g.user["role"] == "mechanic" and schedule["vehicle_status"] != "Under Maintenance":
        flash("Start maintenance for this vehicle before recording a service.", "error")
        return redirect(url_for("maintenance.maintenance_list", vehicle_id=schedule["vehicle_id"]))

    if request.method == "POST":

        try:

            data = validate_completion_data(
                request.form,
                schedule
            )

            data["completed_by"] = g.user["id"]
            data["require_servicing"] = g.user["role"] == "mechanic"
            MaintenanceRecord.create(data)

            flash(
                "Maintenance completed successfully. "
                "Service history and expenses have been recorded. "
                "The next maintenance schedule has been generated.",
                "success"
            )

            return redirect(
                url_for("maintenance.maintenance_list", vehicle_id=data["vehicle_id"])
            )

        except ValueError as error:

            flash(str(error), "error")

        except sqlite3.IntegrityError:

            flash(
                "Unable to save the maintenance record.",
                "error"
            )

    return render_template(
        "maintenance_complete.html",
        schedule=schedule,
        today=date.today().isoformat(),
        active_page="maintenance",
        page_title="Complete Maintenance"
    )



@maintenance_bp.route(
    "/maintenance/delete/<int:schedule_id>",
    methods=["POST"]
)
@role_required("fleet_owner")
def delete_maintenance(schedule_id):

    schedule = Maintenance.get_by_id(schedule_id)

    if schedule is None:
        abort(404)

    Maintenance.delete(schedule_id)

    flash(
        "Maintenance schedule deleted.",
        "success"
    )

    return redirect(
        url_for("maintenance.maintenance_list")
    )


@maintenance_bp.route("/maintenance/history")
@role_required("fleet_owner", "mechanic")
def maintenance_history():

    records = scoped_records(MaintenanceRecord.get_all())

    total_records = len(records)

    total_expense = sum(r["actual_cost"] for r in records)

    monthly_expense = (
        sum(r["actual_cost"] for r in records if r["service_date"][:7] == date.today().isoformat()[:7])
    )

    return render_template(
        "maintenance_history.html",
        records=records,
        total_records=total_records,
        total_expense=total_expense,
        monthly_expense=monthly_expense,
        active_page="maintenance",
        page_title="Maintenance History"
    )


@maintenance_bp.get('/maintenance/holiday-advisory')
@role_required('fleet_owner', 'mechanic')
def holiday_advisory_panel():
    """Standalone advisory page; existing schedule UI is untouched."""
    from services.holiday_advisory import HolidayAdvisory
    return render_template('maintenance_advisories.html', active_page='maintenance', holiday_advisory=HolidayAdvisory.get_schedule_advisories(scoped_records(Maintenance.get_all())))
