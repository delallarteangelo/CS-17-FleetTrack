
import sqlite3

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from models.vehicle import Vehicle
from routes.auth import login_required, role_required, require_vehicle_access, scoped_vehicles, scoped_records
from flask import g
from database.db import get_db
from routes.auth import permission_required
from models.user import User


vehicles_bp = Blueprint("vehicles", __name__)


def validate_vehicle_data(form):

    data = {
        "vehicle_name": form.get("vehicle_name", "").strip(),
        "plate_number": form.get("plate_number", "").strip().upper(),
        "vehicle_type": form.get("vehicle_type", "").strip(),
        "make_model": form.get("make_model", "").strip(),
        "fuel_type": form.get("fuel_type", "").strip(),
        "status": form.get("status", "").strip()
    }

    if not all([
        data["vehicle_name"],
        data["plate_number"],
        data["vehicle_type"],
        data["make_model"]
    ]):
        raise ValueError("Please complete all required fields.")

    if data["fuel_type"] not in Vehicle.ALLOWED_FUEL_TYPES:
        raise ValueError("Invalid fuel type.")

    if data["status"] not in Vehicle.ALLOWED_STATUSES:
        raise ValueError("Invalid vehicle status.")

    try:
        data["year"] = int(form.get("year", ""))
        data["current_odometer"] = float(
            form.get("current_odometer", "")
        )
    except ValueError:
        raise ValueError("Year and odometer must be valid numbers.")

    if data["year"] < 1900 or data["year"] > 2100:
        raise ValueError("Please enter a valid manufacturing year.")

    if data["current_odometer"] < 0:
        raise ValueError("Odometer cannot be negative.")

    return data


@vehicles_bp.route("/vehicles")
@login_required
def vehicle_list():

    if g.user["role"] == "mechanic":
        return redirect(url_for("maintenance.maintenance_list"))

    vehicles = scoped_vehicles(Vehicle.get_all())

    return render_template(
        "vehicles.html",
        vehicles=vehicles,
        active_page="vehicles"
    )


@vehicles_bp.route("/vehicles/add", methods=["GET", "POST"])
@role_required("fleet_owner")
def add_vehicle():

    if request.method == "POST":

        try:

            data = validate_vehicle_data(request.form)

            Vehicle.create(data)

            flash("Vehicle added successfully.", "success")

            return redirect(url_for("vehicles.vehicle_list"))

        except ValueError as error:

            flash(str(error), "error")

        except sqlite3.IntegrityError:

            flash(
                "The plate number is already registered.",
                "error"
            )

    return render_template(
        "vehicle_form.html",
        active_page="vehicles",
        page_title="Add Vehicle",
        vehicle=None
    )


@vehicles_bp.route(
    "/vehicles/edit/<int:vehicle_id>",
    methods=["GET", "POST"]
)
@role_required("fleet_owner")
def edit_vehicle(vehicle_id):

    vehicle = Vehicle.get_by_id(vehicle_id)

    if vehicle is None:
        abort(404)

    if request.method == "POST":

        try:

            data = validate_vehicle_data(request.form)

            Vehicle.update(vehicle_id, data)

            flash("Vehicle updated successfully.", "success")

            return redirect(url_for("vehicles.vehicle_list"))

        except ValueError as error:

            flash(str(error), "error")

        except sqlite3.IntegrityError:

            flash(
                "The plate number is already assigned to another vehicle.",
                "error"
            )

    return render_template(
        "vehicle_form.html",
        active_page="vehicles",
        page_title="Edit Vehicle",
        vehicle=vehicle
    )


@vehicles_bp.route(
    "/vehicles/delete/<int:vehicle_id>",
    methods=["POST"]
)
@role_required("fleet_owner")
def delete_vehicle(vehicle_id):

    vehicle = Vehicle.get_by_id(vehicle_id)

    if vehicle is None:
        abort(404)

    Vehicle.delete(vehicle_id)

    flash("Vehicle deleted successfully.", "success")

    return redirect(url_for("vehicles.vehicle_list"))


@vehicles_bp.route("/vehicles/status/<int:vehicle_id>", methods=["POST"])
@permission_required("vehicles.change_status")
def change_status(vehicle_id):
    require_vehicle_access(vehicle_id)
    status = request.form.get("status", "")
    allowed = ("Active", "Under Maintenance") if g.user["role"] == "mechanic" else Vehicle.ALLOWED_STATUSES
    if status not in allowed:
        abort(403)
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")
        vehicle = Vehicle.get_by_id(vehicle_id)
        if vehicle is None:
            abort(404)
        if g.user["role"] == "mechanic" and vehicle["status"] == "Inactive":
            abort(403)
        if vehicle["status"] != status:
            db.execute("UPDATE vehicles SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (status, vehicle_id))
            User.log_activity(g.user["id"], "CHANGE_VEHICLE_STATUS", "vehicles", vehicle_id, f"{vehicle['status']} -> {status}")
    flash("Vehicle status updated successfully.", "success")
    if g.user["role"] == "mechanic":
        return redirect(url_for("maintenance.maintenance_list", vehicle_id=vehicle_id))
    return redirect(url_for("vehicles.vehicle_list"))
