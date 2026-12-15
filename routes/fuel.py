
import sqlite3
from datetime import date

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
from models.fuel import FuelLog
from routes.auth import login_required, role_required, require_vehicle_access, scoped_vehicles, scoped_records
from flask import g
from models.user import User


fuel_bp = Blueprint("fuel", __name__)





def validate_fuel_data(form, log_id=None):

    try:
        vehicle_id = int(form.get("vehicle_id", ""))
        odometer = float(form.get("odometer_reading", ""))
        liters = float(form.get("fuel_liters", ""))
        price = float(form.get("price_per_liter", ""))
        transaction_date = date.fromisoformat(
            form.get("transaction_date", "")
        )

    except (ValueError, TypeError):
        raise ValueError(
            "Please enter valid fuel transaction information."
        )

    require_vehicle_access(vehicle_id)
    if not all(__import__("math").isfinite(x) for x in (odometer, liters, price, liters * price)):
        raise ValueError("Enter finite fuel values.")
    if vehicle_id <= 0:
        raise ValueError("Please select a valid vehicle.")

    if odometer < 0:
        raise ValueError("Odometer reading cannot be negative.")

    if liters <= 0:
        raise ValueError(
            "Fuel quantity must be greater than zero."
        )

    if price <= 0:
        raise ValueError(
            "Price per liter must be greater than zero."
        )

    # VALIDATE GAS STATION
    gas_station = form.get("gas_station", "")

    if not isinstance(gas_station, str):
        raise ValueError("Please enter a valid gas station.")

    gas_station = " ".join(gas_station.split())

    if not gas_station:
        raise ValueError(
            "Please enter the gas station name."
        )

    if len(gas_station) > 100:
        raise ValueError(
            "Gas station name must not exceed 100 characters."
        )

    db = get_db()

    vehicle = db.execute("""
        SELECT *
        FROM vehicles
        WHERE id = ?
    """, (vehicle_id,)).fetchone()

    if vehicle is None:
        raise ValueError("Selected vehicle does not exist.")

    if vehicle["status"] != "Active":
        raise ValueError(
            "Only active vehicles can receive fuel logs."
        )

    date_string = transaction_date.isoformat()

    # ADDING A NEW FUEL LOG
    if log_id is None:

        current_odometer = float(vehicle["current_odometer"] or 0)
        if odometer <= current_odometer:
            raise ValueError(
                f"Odometer must be greater than the vehicle current "
                f"odometer ({current_odometer:,.1f} km)."
            )

        previous = db.execute("""
            SELECT odometer_reading
            FROM fuel_logs
            WHERE vehicle_id = ?
              AND transaction_date <= ?
            ORDER BY transaction_date DESC, id DESC
            LIMIT 1
        """, (
            vehicle_id,
            date_string
        )).fetchone()

        next_reading = db.execute("""
            SELECT odometer_reading
            FROM fuel_logs
            WHERE vehicle_id = ?
              AND transaction_date > ?
            ORDER BY transaction_date ASC, id ASC
            LIMIT 1
        """, (
            vehicle_id,
            date_string
        )).fetchone()

    # EDITING AN EXISTING FUEL LOG
    else:

        previous = db.execute("""
            SELECT odometer_reading
            FROM fuel_logs
            WHERE vehicle_id = ?
              AND (
                  transaction_date < ?
                  OR (
                      transaction_date = ?
                      AND id < ?
                  )
              )
              AND id != ?
            ORDER BY transaction_date DESC, id DESC
            LIMIT 1
        """, (
            vehicle_id,
            date_string,
            date_string,
            log_id,
            log_id
        )).fetchone()

        next_reading = db.execute("""
            SELECT odometer_reading
            FROM fuel_logs
            WHERE vehicle_id = ?
              AND (
                  transaction_date > ?
                  OR (
                      transaction_date = ?
                      AND id > ?
                  )
              )
              AND id != ?
            ORDER BY transaction_date ASC, id ASC
            LIMIT 1
        """, (
            vehicle_id,
            date_string,
            date_string,
            log_id,
            log_id
        )).fetchone()

    # VALIDATE PREVIOUS ODOMETER
    if previous is not None:

        if odometer < previous["odometer_reading"]:
            raise ValueError(
                "Odometer cannot be lower than "
                "the previous reading."
            )

    else:

        existing_logs = db.execute("""
            SELECT COUNT(*) AS total
            FROM fuel_logs
            WHERE vehicle_id = ?
              AND id != ?
        """, (
            vehicle_id,
            log_id if log_id is not None else -1
        )).fetchone()

        if existing_logs["total"] == 0:

            current_odometer = (
                vehicle["current_odometer"] or 0
            )

            if odometer < current_odometer:
                raise ValueError(
                    "Odometer cannot be lower than "
                    "the vehicle's recorded mileage."
                )

    # VALIDATE NEXT ODOMETER
    if next_reading is not None:

        if odometer > next_reading["odometer_reading"]:
            raise ValueError(
                "Odometer cannot exceed "
                "the next recorded reading."
            )

    return {
        "vehicle_id": vehicle_id,
        "transaction_date": date_string,
        "odometer_reading": odometer,
        "fuel_liters": liters,
        "price_per_liter": price,
        "gas_station": gas_station
    }



@fuel_bp.route("/fuel")
@role_required("fleet_owner", "driver")
def fuel_list():

    logs = scoped_records(FuelLog.get_all())
    if g.user["role"] == "driver":
        logs = [r for r in logs if r["created_by"] == g.user["id"]]

    db = get_db()

    total_expense = sum(r["total_cost"] for r in logs)
    total_logs = len(logs)

    vehicles = db.execute("""
        SELECT *
        FROM vehicles
        ORDER BY vehicle_name
    """).fetchall()

    vehicles = scoped_vehicles(vehicles)
    return render_template(
        "fuel.html",
        logs=logs,
        vehicles=vehicles,
        total_expense=total_expense,
        total_logs=total_logs,
        active_page="fuel"
    )


@fuel_bp.route("/fuel/add", methods=["GET", "POST"])
@role_required("fleet_owner", "driver")
def add_fuel():

    db = get_db()

    vehicles = db.execute("""
        SELECT *
        FROM vehicles
        WHERE status = 'Active'
        ORDER BY vehicle_name
    """).fetchall()

    vehicles = scoped_vehicles(vehicles)

    if not vehicles:
        flash(
            "Register an active vehicle before adding fuel logs.",
            "error"
        )
        return redirect(url_for("fuel.fuel_list"))

    if request.method == "POST":

        try:

            data = validate_fuel_data(request.form)

            require_vehicle_access(data["vehicle_id"])
            data["created_by"] = g.user["id"]
            FuelLog.create(data)

            flash(
                "Fuel transaction recorded successfully.",
                "success"
            )

            return redirect(url_for("fuel.fuel_list"))

        except ValueError as error:
            flash(str(error), "error")

        except sqlite3.IntegrityError:
            flash("Unable to save this fuel transaction.", "error")

    vehicles = scoped_vehicles(vehicles)
    return render_template(
        "fuel_form.html",
        vehicles=vehicles,
        log=None,
        page_title="Add Fuel Log",
        active_page="fuel"
    )


@fuel_bp.route(
    "/fuel/edit/<int:log_id>",
    methods=["GET", "POST"]
)
@role_required("fleet_owner", "driver")
def edit_fuel(log_id):

    log = FuelLog.get_by_id(log_id)

    if log is None:
        abort(404)
    require_vehicle_access(log["vehicle_id"])
    if g.user["role"] == "driver" and log["created_by"] != g.user["id"]:
        abort(403)

    db = get_db()

    vehicles = db.execute("""
        SELECT *
        FROM vehicles
        WHERE status = 'Active' OR id = ?
        ORDER BY vehicle_name
    """, (log["vehicle_id"],)).fetchall()

    if request.method == "POST":

        try:

            data = validate_fuel_data(
                request.form,
                log_id=log_id
            )

            require_vehicle_access(data["vehicle_id"])
            FuelLog.update(log_id, data)

            flash(
                "Fuel transaction updated successfully.",
                "success"
            )

            return redirect(url_for("fuel.fuel_list"))

        except ValueError as error:
            flash(str(error), "error")

        except sqlite3.IntegrityError:
            flash("Unable to update this fuel transaction.", "error")

    vehicles = scoped_vehicles(vehicles)
    return render_template(
        "fuel_form.html",
        vehicles=vehicles,
        log=log,
        page_title="Edit Fuel Log",
        active_page="fuel"
    )


@fuel_bp.route(
    "/fuel/delete/<int:log_id>",
    methods=["POST"]
)
@role_required("fleet_owner")
def delete_fuel(log_id):

    log = FuelLog.get_by_id(log_id)

    if log is None:
        abort(404)

    FuelLog.delete(log_id)

    flash(
        "Fuel transaction deleted successfully.",
        "success"
    )

    return redirect(url_for("fuel.fuel_list"))
