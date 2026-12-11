
from functools import wraps

from flask import g, jsonify, request

from models.user import User
from services.exceptions import DataValidationError


# ==========================================
# JSON RESPONSE HELPERS
# ==========================================

def api_success(data=None, message="Request successful.", status_code=200):
    response = jsonify({
        "success": True,
        "message": message,
        "data": data
    })

    response.headers["Cache-Control"] = "no-store"

    return response, status_code


def api_error(message, status_code=400, code=None):
    response = jsonify({
        "success": False,
        "message": message,
        "error": {
            "code": code or f"HTTP_{status_code}"
        }
    })

    response.headers["Cache-Control"] = "no-store"

    return response, status_code


# ==========================================
# AUTHENTICATION
# ==========================================

def api_login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if g.get("user") is None:
            return api_error(
                "Authentication is required.",
                401,
                "AUTHENTICATION_REQUIRED"
            )

        return view(*args, **kwargs)

    return wrapped


# ==========================================
# ROLE-BASED AUTHORIZATION
# ==========================================

def api_role_required(*allowed_roles):

    def decorator(view):

        @wraps(view)
        @api_login_required
        def wrapped(*args, **kwargs):

            if g.user["role"] not in allowed_roles:
                return api_error(
                    "You do not have permission to access this resource.",
                    403,
                    "ACCESS_DENIED"
                )

            return view(*args, **kwargs)

        return wrapped

    return decorator


# ==========================================
# PERMISSION-BASED AUTHORIZATION
# ==========================================

def api_permission_required(*permissions):

    def decorator(view):

        @wraps(view)
        @api_login_required
        def wrapped(*args, **kwargs):

            user_permissions = User.get_permissions(
                g.user["role"]
            )

            if not all(
                permission in user_permissions
                for permission in permissions
            ):
                return api_error(
                    "You do not have the required permissions.",
                    403,
                    "PERMISSION_DENIED"
                )

            return view(*args, **kwargs)

        return wrapped

    return decorator


# ==========================================
# VEHICLE ACCESS CONTROL
# ==========================================

def api_has_vehicle_access(vehicle_id):

    if g.get("user") is None:
        return False

    return User.has_vehicle_access(
        g.user["id"],
        vehicle_id
    )


def api_scope_vehicles(vehicles):

    return [
        dict(vehicle)
        for vehicle in vehicles
        if api_has_vehicle_access(vehicle["id"])
    ]


def api_scope_records(records):

    return [
        dict(record)
        for record in records
        if api_has_vehicle_access(record["vehicle_id"])
    ]


# ==========================================
# QUERY PARAMETER VALIDATION
# ==========================================

def get_integer_parameter(
    name,
    default=None,
    minimum=None,
    maximum=None
):

    values = request.args.getlist(name)

    if not values:
        return default

    if len(values) != 1:
        raise DataValidationError(
            f"{name} must be provided only once."
        )

    raw_value = values[0]

    try:
        value = int(raw_value)

    except (TypeError, ValueError):
        raise DataValidationError(
            f"{name} must be a valid integer."
        ) from None

    if minimum is not None and value < minimum:
        raise DataValidationError(
            f"{name} must be at least {minimum}."
        )

    if maximum is not None and value > maximum:
        raise DataValidationError(
            f"{name} must not exceed {maximum}."
        )

    return value


# ==========================================
# SERIALIZATION
# ==========================================

def serialize_records(records):

    return [
        dict(record)
        for record in records
    ]
