
import re

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database.db import get_db


class User:

    ALLOWED_ROLES = {
        "fleet_owner",
        "driver",
        "mechanic"
    }

    EMPLOYEE_ROLES = {
        "driver",
        "mechanic"
    }


    # ==========================================
    # VALIDATION
    # ==========================================

    @staticmethod
    def validate_information(full_name, email, role):

        full_name = full_name.strip()
        email = email.strip().lower()

        if not full_name:
            raise ValueError("Name is required.")

        if len(full_name) > 150:
            raise ValueError(
                "Name must not exceed 150 characters."
            )

        if not email:
            raise ValueError("Email is required.")

        if len(email) > 254 or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            raise ValueError(
                "Please enter a valid email address."
            )

        if role not in User.ALLOWED_ROLES:
            raise ValueError("Invalid user role.")

        return full_name, email


    @staticmethod
    def validate_password(password):

        if len(password) < 8:
            raise ValueError(
                "Password must contain at least 8 characters."
            )

        if len(password) > 128:
            raise ValueError(
                "Password must not exceed 128 characters."
            )


    # ==========================================
    # AUTHORIZATION HELPERS
    # ==========================================

    @staticmethod
    def require_fleet_owner(db, actor_id):

        actor = db.execute("""
            SELECT id, role, is_active
            FROM users
            WHERE id = ?
        """, (actor_id,)).fetchone()

        if (
            actor is None
            or not actor["is_active"]
            or actor["role"] != "fleet_owner"
        ):
            raise PermissionError(
                "Fleet Owner access is required."
            )

        return actor


    @staticmethod
    def require_employee(db, user_id):

        user = db.execute("""
            SELECT id, full_name, role, is_active
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        if user is None:
            raise ValueError("User account not found.")

        if user["role"] not in User.EMPLOYEE_ROLES:
            raise PermissionError(
                "Fleet Owner accounts are protected."
            )

        return user


    # ==========================================
    # CREATE USER
    # ==========================================

    @staticmethod
    def create(
        full_name,
        email,
        password,
        role,
        created_by=None
    ):

        full_name, email = User.validate_information(
            full_name,
            email,
            role
        )

        User.validate_password(password)

        db = get_db()

        password_hash = generate_password_hash(password)

        with db:

            db.execute("BEGIN IMMEDIATE")

            if created_by is not None:

                User.require_fleet_owner(
                    db,
                    created_by
                )

                if role not in User.EMPLOYEE_ROLES:
                    raise PermissionError(
                        "Only Driver and Mechanic accounts "
                        "can be created through User Management."
                    )

            else:

                # Initial Fleet Owner setup only.

                existing_user = db.execute("""
                    SELECT id
                    FROM users
                    LIMIT 1
                """).fetchone()

                if existing_user or role != "fleet_owner":
                    raise PermissionError(
                        "An authorized Fleet Owner is required "
                        "to create additional accounts."
                    )

            existing_email = db.execute("""
                SELECT id
                FROM users
                WHERE lower(email) = ?
            """, (email,)).fetchone()

            if existing_email:
                raise ValueError(
                    "This email address is already registered."
                )

            cursor = db.execute("""
                INSERT INTO users (
                    full_name,
                    email,
                    password_hash,
                    role,
                    is_active,
                    created_by
                )
                VALUES (?, ?, ?, ?, 1, ?)
            """, (
                full_name,
                email,
                password_hash,
                role,
                created_by
            ))

            user_id = cursor.lastrowid

            User.log_activity(
                created_by or user_id,
                "CREATE_USER",
                "users",
                user_id,
                f"Created {role} account: {full_name}"
            )

        return user_id


    # ==========================================
    # FIND USER BY EMAIL
    # ==========================================

    @staticmethod
    def find_by_email(email):

        db = get_db()

        return db.execute("""
            SELECT *
            FROM users
            WHERE email = ?
        """, (
            email.strip().lower(),
        )).fetchone()


    # ==========================================
    # AUTHENTICATION
    # ==========================================

    @staticmethod
    def authenticate(email, password):

        if len(password) > 128:
            return None

        user = User.find_by_email(email)

        if user is None:
            return None

        if not user["is_active"]:
            return None

        if check_password_hash(
            user["password_hash"],
            password
        ):
            return user

        return None


    # ==========================================
    # GET USER BY ID
    # ==========================================

    @staticmethod
    def get_by_id(user_id):

        db = get_db()

        return db.execute("""
            SELECT
                id,
                full_name,
                email,
                role,
                is_active,
                created_at,
                created_by
            FROM users
            WHERE id = ?
        """, (
            user_id,
        )).fetchone()


    # ==========================================
    # GET ALL USERS
    # ==========================================

    @staticmethod
    def _list_filters(role="", search=""):
        """Build shared, parameterized filters for the count and page query."""
        conditions = []
        params = []
        if role in User.ALLOWED_ROLES:
            conditions.append("u.role = ?")
            params.append(role)
        search = search.strip()
        if search:
            # Literal, case-insensitive substring matching (no SQL wildcards).
            conditions.append("(instr(lower(u.full_name), lower(?)) > 0 OR instr(lower(u.email), lower(?)) > 0)")
            params.extend((search, search))
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        return where, params

    @staticmethod
    def count_filtered(role="", search=""):
        where, params = User._list_filters(role, search)
        return get_db().execute(
            "SELECT COUNT(*) FROM users u" + where, params
        ).fetchone()[0]

    @staticmethod
    def get_all(role="", search="", limit=None, offset=0):
        """Filter all users before paging, retaining the original owner-first order."""
        db = get_db()
        where, params = User._list_filters(role, search)
        query = """
            SELECT
                u.id,
                u.full_name,
                u.email,
                u.role,
                u.is_active,
                u.created_at,
                u.created_by,
                (
                    SELECT COUNT(*)
                    FROM vehicle_assignments va
                    WHERE va.user_id = u.id
                ) AS assigned_vehicle_count
            FROM users u
        """ + where + """
            ORDER BY CASE u.role
                WHEN 'fleet_owner' THEN 1
                WHEN 'driver' THEN 2
                WHEN 'mechanic' THEN 3
            END, u.full_name ASC, u.id ASC
        """
        if limit is not None:
            query += " LIMIT ? OFFSET ?"
            params.extend((limit, offset))
        return db.execute(query, params).fetchall()


    # ==========================================
    # GET USERS BY ROLE
    # ==========================================

    @staticmethod
    def get_by_role(role, active_only=False):

        if role not in User.ALLOWED_ROLES:
            raise ValueError("Invalid user role.")

        db = get_db()

        query = """
            SELECT
                id,
                full_name,
                email,
                role,
                is_active,
                created_at
            FROM users
            WHERE role = ?
        """

        if active_only:
            query += " AND is_active = 1"

        query += " ORDER BY full_name ASC"

        return db.execute(
            query,
            (role,)
        ).fetchall()


    # ==========================================
    # UPDATE EMPLOYEE ACCOUNT
    # ==========================================

    @staticmethod
    def update(
        user_id,
        full_name,
        email,
        role,
        updated_by
    ):

        full_name, email = User.validate_information(
            full_name,
            email,
            role
        )

        if role not in User.EMPLOYEE_ROLES:
            raise PermissionError(
                "Employees cannot be promoted to Fleet Owner."
            )

        db = get_db()

        with db:

            User.require_fleet_owner(
                db,
                updated_by
            )

            user = User.require_employee(
                db,
                user_id
            )

            duplicate = db.execute("""
                SELECT id
                FROM users
                WHERE email = ?
                AND id != ?
            """, (
                email,
                user_id
            )).fetchone()

            if duplicate:
                raise ValueError(
                    "This email address is already registered."
                )

            db.execute("""
                UPDATE users
                SET
                    full_name = ?,
                    email = ?,
                    role = ?, session_version = session_version + 1
                WHERE id = ?
            """, (
                full_name,
                email,
                role,
                user_id
            ))

            # Remove old assignments when a role changes.
            # The owner must explicitly assign vehicles again.

            if user["role"] != role:

                db.execute("""
                    DELETE FROM vehicle_assignments
                    WHERE user_id = ?
                """, (user_id,))

            User.log_activity(
                updated_by,
                "UPDATE_USER",
                "users",
                user_id,
                f"Updated employee account: {full_name}"
            )

        return True


    # ==========================================
    # RESET EMPLOYEE PASSWORD
    # ==========================================

    @staticmethod
    def reset_password(
        user_id,
        new_password,
        reset_by
    ):

        User.validate_password(new_password)

        db = get_db()

        password_hash = generate_password_hash(
            new_password
        )

        with db:

            User.require_fleet_owner(
                db,
                reset_by
            )

            User.require_employee(
                db,
                user_id
            )

            db.execute("""
                UPDATE users
                SET password_hash = ?, session_version = session_version + 1
                WHERE id = ?
            """, (
                password_hash,
                user_id
            ))

            User.log_activity(
                reset_by,
                "RESET_PASSWORD",
                "users",
                user_id,
                "Employee password reset."
            )

        return True


    # ==========================================
    # ACTIVATE / DEACTIVATE ACCOUNT
    # ==========================================

    @staticmethod
    def set_active(
        user_id,
        is_active,
        changed_by
    ):

        if is_active not in (0, 1):
            raise ValueError(
                "Invalid account status."
            )

        db = get_db()

        with db:

            User.require_fleet_owner(
                db,
                changed_by
            )

            User.require_employee(
                db,
                user_id
            )

            db.execute("""
                UPDATE users
                SET is_active = ?, session_version = session_version + 1
                WHERE id = ?
            """, (
                is_active,
                user_id
            ))

            action = (
                "ACTIVATE_USER"
                if is_active
                else "DEACTIVATE_USER"
            )

            User.log_activity(
                changed_by,
                action,
                "users",
                user_id,
                "Employee account status changed."
            )

        return True


    # ==========================================
    # USER STATISTICS
    # ==========================================

    @staticmethod
    def get_statistics():

        db = get_db()

        return db.execute("""
            SELECT

                COUNT(*) AS total_users,

                COALESCE(SUM(
                    CASE WHEN role = 'fleet_owner'
                    THEN 1 ELSE 0 END
                ), 0) AS total_owners,

                COALESCE(SUM(
                    CASE WHEN role = 'driver'
                    THEN 1 ELSE 0 END
                ), 0) AS total_drivers,

                COALESCE(SUM(
                    CASE WHEN role = 'mechanic'
                    THEN 1 ELSE 0 END
                ), 0) AS total_mechanics,

                COALESCE(SUM(
                    CASE WHEN is_active = 1
                    THEN 1 ELSE 0 END
                ), 0) AS active_users,

                COALESCE(SUM(
                    CASE WHEN is_active = 0
                    THEN 1 ELSE 0 END
                ), 0) AS inactive_users

            FROM users
        """).fetchone()


    # ==========================================
    # ASSIGN VEHICLE
    # ==========================================

    @staticmethod
    def assign_vehicle(
        user_id,
        vehicle_id,
        assigned_by
    ):

        db = get_db()

        with db:

            User.require_fleet_owner(
                db,
                assigned_by
            )

            user = User.require_employee(
                db,
                user_id
            )

            if user["role"] != "driver":
                raise PermissionError("Vehicle assignments are only for drivers.")

            if not user["is_active"]:
                raise ValueError(
                    "Cannot assign vehicles to inactive users."
                )

            vehicle = db.execute("""
                SELECT id, vehicle_name, status
                FROM vehicles
                WHERE id = ?
            """, (vehicle_id,)).fetchone()

            if vehicle is None:
                raise ValueError(
                    "Vehicle not found."
                )

            if vehicle["status"] == "Inactive":
                raise ValueError(
                    "Cannot assign an inactive vehicle."
                )

            cursor = db.execute("""
                INSERT INTO vehicle_assignments (
                    user_id,
                    vehicle_id,
                    assigned_by
                )
                VALUES (?, ?, ?)

                ON CONFLICT(user_id, vehicle_id)
                DO NOTHING

            """, (
                user_id,
                vehicle_id,
                assigned_by
            ))

            if cursor.rowcount == 0:
                return False

            User.log_activity(
                assigned_by,
                "ASSIGN_VEHICLE",
                "users",
                user_id,
                f"Assigned {vehicle['vehicle_name']} "
                f"to {user['full_name']}."
            )

        return True


    # ==========================================
    # UNASSIGN VEHICLE
    # ==========================================

    @staticmethod
    def unassign_vehicle(
        user_id,
        vehicle_id,
        removed_by
    ):

        db = get_db()

        with db:

            User.require_fleet_owner(
                db,
                removed_by
            )

            User.require_employee(
                db,
                user_id
            )

            cursor = db.execute("""
                DELETE FROM vehicle_assignments
                WHERE user_id = ?
                AND vehicle_id = ?
            """, (
                user_id,
                vehicle_id
            ))

            if cursor.rowcount == 0:
                return False

            User.log_activity(
                removed_by,
                "UNASSIGN_VEHICLE",
                "users",
                user_id,
                f"Removed vehicle assignment: {vehicle_id}"
            )

        return True


    # ==========================================
    # GET ASSIGNED VEHICLES
    # ==========================================

    @staticmethod
    def get_assigned_vehicles(user_id):

        db = get_db()

        return db.execute("""
            SELECT
                v.*,
                va.assigned_at,
                va.assigned_by

            FROM vehicle_assignments va

            JOIN vehicles v
                ON va.vehicle_id = v.id

            JOIN users u
                ON va.user_id = u.id

            WHERE va.user_id = ?
            AND u.is_active = 1
            AND u.role = 'driver'

            ORDER BY v.vehicle_name ASC
        """, (
            user_id,
        )).fetchall()


    # ==========================================
    # VEHICLE ACCESS CONTROL
    # ==========================================

    @staticmethod
    def has_vehicle_access(user_id, vehicle_id):

        db = get_db()

        user = db.execute("""
            SELECT id, role, is_active
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        if user is None or not user["is_active"]:
            return False

        vehicle = db.execute("""
            SELECT id
            FROM vehicles
            WHERE id = ?
        """, (vehicle_id,)).fetchone()

        if vehicle is None:
            return False

        # Fleet owners and mechanics can access all fleet vehicles.

        if user["role"] in ("fleet_owner", "mechanic"):
            return True

        # Reject any unsupported role.

        if user["role"] not in User.EMPLOYEE_ROLES:
            return False

        # Drivers can access assigned vehicles only.

        assignment = db.execute("""
            SELECT id
            FROM vehicle_assignments
            WHERE user_id = ?
            AND vehicle_id = ?
        """, (
            user_id,
            vehicle_id
        )).fetchone()

        return assignment is not None


    # ==========================================
    # ROLE PERMISSIONS
    # ==========================================

    @staticmethod
    def get_permissions(role):

        permissions = {

            "fleet_owner": {
                "dashboard.view",
                "vehicles.view",
                "vehicles.change_status",
                "vehicles.create",
                "vehicles.edit",
                "vehicles.delete",
                "fuel.view",
                "fuel.create",
                "fuel.edit",
                "fuel.delete",
                "maintenance.view",
                "maintenance.create",
                "maintenance.complete",
                "maintenance.delete",
                "maintenance.history",
                "reports.view",
                "users.view",
                "users.create",
                "users.edit",
                "users.reset_password",
                "users.change_status",
                "users.assign_vehicle",
                "audit.view"
            },

            "driver": {
                "dashboard.view",
                "vehicles.view_assigned",
                "fuel.view_own",
                "fuel.create",
                "fuel.edit_own"
            },

            "mechanic": {
                "dashboard.view",
                "vehicles.view",
                "vehicles.change_status",
                "maintenance.view",
                "maintenance.create",
                "maintenance.complete",
                "maintenance.history"
            }

        }

        return permissions.get(role, set())


    @staticmethod
    def has_permission(user_id, permission):

        user = User.get_by_id(user_id)

        if user is None or not user["is_active"]:
            return False

        return permission in User.get_permissions(
            user["role"]
        )


    # ==========================================
    # ACTIVITY AUDIT LOG
    # ==========================================

    @staticmethod
    def log_activity(
        user_id,
        action,
        module,
        target_id=None,
        description=None
    ):

        db = get_db()

        cursor = db.execute("""
            INSERT INTO audit_logs (
                user_id,
                action,
                module,
                target_id,
                description
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_id,
            action,
            module,
            target_id,
            description
        ))

        # The calling transaction handles the commit.

        return cursor.lastrowid


    # ==========================================
    # RETRIEVE AUDIT LOGS
    # ==========================================

    @staticmethod
    def get_audit_logs(limit=100):

        db = get_db()

        limit = max(1, min(int(limit), 500))

        return db.execute("""
            SELECT
                a.*,
                u.full_name,
                u.email,
                u.role

            FROM audit_logs a

            LEFT JOIN users u
                ON a.user_id = u.id

            ORDER BY
                a.created_at DESC,
                a.id DESC

            LIMIT ?
        """, (
            limit,
        )).fetchall()
