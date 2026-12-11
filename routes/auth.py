import hmac
import sqlite3

from functools import wraps

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort
)

from models.user import User
from database.db import get_db
from flask import g





auth = Blueprint("auth", __name__)

@auth.before_app_request
def load_user():
    g.user = None
    if "user_id" not in session:
        return
    user = get_db().execute("SELECT id, full_name, email, role, is_active, session_version FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if not user or not user["is_active"] or user["role"] not in User.ALLOWED_ROLES or session.get("session_version") != user["session_version"] or session.get("role") != user["role"]:
        session.clear()
        return
    g.user = user
    session.update(full_name=user["full_name"], email=user["email"], role=user["role"])

def require_vehicle_access(vehicle_id):
    if g.user is None or not User.has_vehicle_access(g.user["id"], vehicle_id):
        abort(403)

def scoped_vehicles(vehicles):
    return [v for v in vehicles if User.has_vehicle_access(g.user["id"], v["id"])]

def scoped_records(records):
    return [r for r in records if User.has_vehicle_access(g.user["id"], r["vehicle_id"])]

def permission_required(*permissions):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not all(p in User.get_permissions(g.user["role"]) for p in permissions):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator

@auth.app_context_processor
def permissions_context():
    permissions = User.get_permissions(g.user["role"]) if g.get("user") else set()
    return {"can": lambda p: p in permissions, "can_any": lambda *p: any(x in permissions for x in p)}



def login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if g.get("user") is None:
            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):

    def decorator(view):

        @wraps(view)
        @login_required
        def wrapped_view(*args, **kwargs):

            if session.get("role") not in allowed_roles:
                abort(403)

            return view(*args, **kwargs)

        return wrapped_view

    return decorator


def owner_setup_available():
    return not get_db().execute(
        "SELECT 1 FROM users LIMIT 1"
    ).fetchone()


@auth.route("/register", methods=["GET", "POST"])
def register():
    if not owner_setup_available():
        abort(403)
    if request.method == "POST":
        try:
            password = request.form.get("password", "")
            if password != request.form.get("confirm_password", ""):
                raise ValueError("Passwords do not match.")
            User.create(request.form.get("full_name", ""), request.form.get("email", ""), password, "fleet_owner")
        except (ValueError, PermissionError) as exc:
            flash(str(exc), "error")
        except sqlite3.IntegrityError:
            flash("Account could not be created. Please check your email.", "error")
        else:
            flash("Fleet Owner account created. Please sign in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:

            flash(
                "Please enter your email and password.",
                "error"
            )

            return render_template("login.html", owner_setup_available=owner_setup_available())

        user = User.authenticate(email, password)

        if user is None:

            flash(
                "Invalid credentials or inactive account.",
                "error"
            )

            return render_template("login.html", owner_setup_available=owner_setup_available())

        session.clear()

        session.permanent = True

        session["user_id"] = user["id"]
        session["full_name"] = user["full_name"]
        session["email"] = user["email"]
        session["role"] = user["role"]
        session["session_version"] = user["session_version"]
        with get_db():
            User.log_activity(user["id"], "LOGIN", "authentication")

        flash("Welcome to FleetTrack!", "success")

        return redirect(url_for("dashboard"))

    return render_template("login.html", owner_setup_available=owner_setup_available())


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    with get_db():
        User.log_activity(g.user["id"], "LOGOUT", "authentication")
    session.clear()

    flash("You have successfully logged out.", "success")

    return redirect(url_for("auth.login"))


@auth.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    import sqlite3
    from werkzeug.security import check_password_hash, generate_password_hash
    if request.method == 'POST':
        db = get_db()
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                user = db.execute('SELECT * FROM users WHERE id = ?', (g.user['id'],)).fetchone()
                if not user or not user['is_active'] or user['session_version'] != session.get('session_version'):
                    raise ValueError('Session expired. Please log in again.')
                if not check_password_hash(user['password_hash'], request.form.get('current_password', '')):
                    raise ValueError('Current password is incorrect.')
                action = request.form.get('action')
                if action == 'profile':
                    name, email = User.validate_information(
                        request.form.get('full_name', '') if user['role'] == 'fleet_owner' else user['full_name'],
                        request.form.get('email', ''), user['role'])
                    if db.execute('SELECT id FROM users WHERE lower(email) = ? AND id != ?', (email, user['id'])).fetchone():
                        raise ValueError('Email is already in use.')
                    if user['role'] == 'fleet_owner':
                        db.execute('UPDATE users SET full_name = ?, email = ?, session_version = session_version + 1 WHERE id = ?', (name, email, user['id']))
                    else:
                        db.execute('UPDATE users SET email = ?, session_version = session_version + 1 WHERE id = ?', (email, user['id']))
                elif action == 'password':
                    password = request.form.get('new_password', '')
                    User.validate_password(password)
                    if password != request.form.get('confirm_password', ''):
                        raise ValueError('Passwords do not match.')
                    db.execute('UPDATE users SET password_hash = ?, session_version = session_version + 1 WHERE id = ?', (generate_password_hash(password), user['id']))
                else:
                    raise ValueError('Invalid action.')
                User.log_activity(user['id'], 'UPDATE_PROFILE' if action == 'profile' else 'CHANGE_PASSWORD', 'authentication', user['id'])
        except ValueError as exc:
            flash(str(exc), 'error')
        except sqlite3.IntegrityError:
            flash('Unable to save account changes. Email may already be in use.', 'error')
        else:
            session.clear()
            flash('Account updated. Please log in again.', 'success')
            return redirect(url_for('auth.login'))
        return redirect(url_for('auth.settings'))
    return render_template('settings.html', account=g.user, active_page='settings')
