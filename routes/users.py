import sqlite3
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, g
from models.user import User
from models.vehicle import Vehicle
from database.db import get_db
from routes.auth import role_required

users_bp = Blueprint('users', __name__)

@users_bp.route('/users')
@role_required('fleet_owner')
def user_list():
    per_page = 10
    selected_role = request.args.get('role', '')
    if selected_role not in User.ALLOWED_ROLES:
        selected_role = ''
    search = request.args.get('q', '').strip()
    stats = User.get_statistics()
    total = User.count_filtered(role=selected_role, search=search)
    pages = max(1, (total + per_page - 1) // per_page)
    page = min(pages, max(1, request.args.get('page', 1, type=int)))
    offset = (page - 1) * per_page
    users = User.get_all(role=selected_role, search=search, limit=per_page, offset=offset)
    return render_template(
        'users.html', users=users, stats=stats, active_page='users',
        selected_role=selected_role, search=search, filtered_total=total,
        page=page, pages=pages,
        first_user=offset + 1 if total else 0,
        last_user=min(offset + per_page, total),
        page_numbers=range(max(1, page - 2), min(pages, page + 2) + 1),
    )

@users_bp.route('/users/add', methods=['GET','POST'])
@users_bp.route('/users/<int:user_id>', methods=['GET','POST'])
@role_required('fleet_owner')
def manage_user(user_id=None):
    user = User.get_by_id(user_id) if user_id is not None else None
    if user_id is not None and not user: abort(404)
    if user and user['role'] == 'fleet_owner': abort(403)
    if request.method == 'POST':
        try:
            actor = g.user['id']
            action = request.form.get('action')
            if user is None:
                user_id = User.create(request.form.get('full_name',''), request.form.get('email',''), request.form.get('password',''), request.form.get('role',''), actor)
            elif action == 'update':
                User.update(user_id, request.form.get('full_name',''), request.form.get('email',''), request.form.get('role',''), actor)
            elif action == 'password':
                User.reset_password(user_id, request.form.get('password',''), actor)
            elif action == 'status':
                User.set_active(user_id, int(request.form.get('is_active','')), actor)
            elif action == 'assign':
                User.assign_vehicle(user_id, int(request.form.get('vehicle_id','')), actor)
            elif action == 'unassign':
                User.unassign_vehicle(user_id, int(request.form.get('vehicle_id','')), actor)
            else: abort(400)
            flash('Account updated successfully.', 'success')
            return redirect(url_for('users.manage_user', user_id=user_id))
        except PermissionError: abort(403)
        except (ValueError, sqlite3.IntegrityError) as error:
            flash(str(error) if isinstance(error, ValueError) else 'Unable to save account.', 'error')
    assigned = get_db().execute("SELECT v.* FROM vehicles v JOIN vehicle_assignments a ON a.vehicle_id=v.id WHERE a.user_id=? ORDER BY v.vehicle_name", (user_id,)).fetchall() if user and user["role"] == "driver" else []
    return render_template('user_form.html', user=user, assigned=assigned, vehicles=Vehicle.get_all(), active_page='users')

@users_bp.route('/users/audit')
@role_required('fleet_owner')
def audit():
    return render_template('audit.html', logs=User.get_audit_logs(), active_page='users')
