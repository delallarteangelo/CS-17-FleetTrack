
from datetime import date, timedelta
import os
import random

# Local demonstration credentials only.
from getpass import getpass
from werkzeug.security import generate_password_hash

from app import app
from database.db import get_db


def seed_database():

    if os.getenv("RENDER") or os.getenv("RENDER_SERVICE_ID"):
        raise RuntimeError("This demo seed script is for local use only.")

    with app.app_context():

        db = get_db()

        password = getpass("Password for new local demo accounts: ")

        if not 8 <= len(password) <= 128:
            raise ValueError("Password must contain 8 to 128 characters.")
        owner_email = "owner@example.com"
        owner_created = False

        today = date.today()
        rng = random.Random(2026)

        drivers = []
        mechanics = []

        with db:

            db.execute("BEGIN IMMEDIATE")

            owners = db.execute("""
                SELECT id, is_active, email
                FROM users
                WHERE role = 'fleet_owner'
                ORDER BY id ASC
            """).fetchall()
            if not owners:
                if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                    raise RuntimeError("Existing users without an owner: resolve this manually.")
                cursor = db.execute("""
                    INSERT INTO users (full_name, email, password_hash, role, is_active)
                    VALUES (?, ?, ?, 'fleet_owner', 1)
                """, ("Andrea Villareal", owner_email, generate_password_hash(password)))
                owner_id = cursor.lastrowid
                owner_created = True
            else:
                active_owners = [
                    owner for owner in owners
                    if owner["is_active"]
                ]

                if not active_owners:
                    raise RuntimeError("An active Fleet Owner is required.")

                owner_id = active_owners[0]["id"]
                owner_email = active_owners[0]["email"]

                        # ======================================
            # CREATE ADDITIONAL DEMO FLEET OWNERS
            # ======================================


            owner_count = db.execute("""
                SELECT COUNT(*)
                FROM users
                WHERE role = 'fleet_owner'
            """).fetchone()[0]

            if owner_count < 20:
                demo_password = getpass(
                    "Password for additional local demo owners: "
                )

                if not 8 <= len(demo_password) <= 128:
                    raise ValueError(
                        "Password must contain 8 to 128 characters."
                    )

                number = 1

                while owner_count < 20:
                    email = f"fleet_owner{number:02d}@example.com"
                    number += 1

                    existing = db.execute("""
                        SELECT id FROM users
                        WHERE lower(email) = ?
                    """, (email,)).fetchone()

                    if existing:
                        continue

                    name = f"Demo Fleet Owner {number - 1:02d}"

                    cursor = db.execute("""
                        INSERT INTO users (
                            full_name,
                            email,
                            password_hash,
                            role,
                            is_active,
                            created_by
                        )
                        VALUES (?, ?, ?, 'fleet_owner', 1, ?)
                    """, (
                        name,
                        email,
                        generate_password_hash(demo_password),
                        owner_id
                    ))

                    db.execute("""
                        INSERT INTO audit_logs (
                            user_id,
                            action,
                            module,
                            target_id,
                            description
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        owner_id,
                        "CREATE_USER",
                        "users",
                        cursor.lastrowid,
                        f"Created local demo owner: {name}"
                    ))

                    owner_count += 1


            # ======================================
            # 1. CREATE SAMPLE EMPLOYEES
            # ======================================

            employee_names = {'driver': ['Marco Villanueva', 'Rafael Mendoza', 'Paolo Reyes', 'Adrian Bautista', 'Miguel Navarro', 'Joel Santiago', 'Dennis Ramos', 'Carlo Garcia', 'Renato Cruz', 'Victor Aquino', 'Alvin Soriano', 'Eric Flores', 'Daniel Santos', 'Jayson Mercado', 'Noel Castillo', 'Patrick Rivera', 'Allan Domingo', 'Francis Dela Pena', 'Ramon Valdez', 'Leo Fernandez'], 'mechanic': ['Emilio Torres', 'Roberto Manalo', 'Eduardo Pascual', 'Benjamin Lim', 'Antonio Salazar', 'Jose Miranda', 'Gabriel Padilla', 'Ricardo David', 'Manuel Gonzales', 'Oscar Velasco', 'Rodel Castro', 'Felix Morales', 'Julius Agustin', 'Martin Pineda', 'Ernesto Abad', 'Samuel Lopez', 'Arturo De Leon', 'Rolando Perez', 'Cesar Tolentino', 'Nestor Mariano']}
            for role in ("driver", "mechanic"):

                for number in range(1, 21):

                    name = employee_names[role][number - 1]
                    email = f"{role}{number:02d}@example.com"

                    existing = db.execute("""
                        SELECT id, role, full_name
                        FROM users
                        WHERE lower(email) = ?
                    """, (email,)).fetchone()

                    if existing:

                        if (
                            existing["role"] != role
                            or existing["full_name"] != name
                        ):
                            raise ValueError(
                                f"Sample email conflict: {email}"
                            )

                        user_id = existing["id"]

                    else:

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
                            name,
                            email,
                            generate_password_hash(password),
                            role,
                            owner_id
                        ))

                        user_id = cursor.lastrowid

                        db.execute("""
                            INSERT INTO audit_logs (
                                user_id,
                                action,
                                module,
                                target_id,
                                description
                            )
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            owner_id,
                            "CREATE_USER",
                            "users",
                            user_id,
                            f"Created {role}: {name}"
                        ))

                    if role == "driver":
                        drivers.append(user_id)
                    else:
                        mechanics.append(user_id)

            # ======================================
            # 2. CREATE SAMPLE VEHICLES
            # ======================================

            vehicle_types = [
                ("Van", "Toyota Hiace"),
                ("Pickup", "Toyota Hilux"),
                ("Truck", "Isuzu N-Series"),
                ("Van", "Nissan Urvan"),
                ("Pickup", "Mitsubishi Strada")
            ]

            for number in range(1, 21):

                plate = f"{['QZX', 'QZV', 'QZW', 'QZY'][ (number - 1) // 5 ]} {7100 + number * 17}"

                vehicle_type, make_model = vehicle_types[
                    (number - 1) % len(vehicle_types)
                ]

                vehicle_name = f"{ {'Van': 'Delivery Van', 'Pickup': 'Service Pickup', 'Truck': 'Cargo Truck'}[vehicle_type]} {number:02d}"

                existing = db.execute("""
                    SELECT id, vehicle_name
                    FROM vehicles
                    WHERE plate_number = ?
                """, (plate,)).fetchone()

                if existing:

                    if existing["vehicle_name"] != vehicle_name:
                        raise ValueError(
                            f"Sample plate conflict: {plate}"
                        )

                    # Already seeded. Preserve existing records.
                    continue

                base_odometer = rng.randint(24000, 148000)
                readings = [base_odometer]
                for _ in range(5):
                    readings.append(readings[-1] + rng.randint(*{"Van": (280, 580), "Pickup": (180, 450), "Truck": (320, 650)}[vehicle_type]))
                dates = [today - timedelta(days=d + number % 3) for d in (49, 36, 23, 12, 1)]

                cursor = db.execute("""
                    INSERT INTO vehicles (
                        vehicle_name,
                        plate_number,
                        vehicle_type,
                        make_model,
                        year,
                        fuel_type,
                        current_odometer,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    vehicle_name,
                    plate,
                    vehicle_type,
                    make_model,
                    2022 + number % 4,
                    "Diesel",
                    base_odometer,
                    "Active"
                ))

                vehicle_id = cursor.lastrowid

                driver_id = drivers[number - 1]
                mechanic_id = mechanics[number - 1]

                # ==================================
                # 3. ASSIGN DRIVER
                # ==================================

                db.execute("""
                    INSERT INTO vehicle_assignments (
                        user_id,
                        vehicle_id,
                        assigned_by
                    )
                    VALUES (?, ?, ?)
                """, (
                    driver_id,
                    vehicle_id,
                    owner_id
                ))

                # ==================================
                # 4. CREATE FIVE FUEL LOGS
                # ==================================

                for entry in range(5):

                    transaction_date = dates[entry]

                    odometer = (
                        readings[entry + 1]
                    )

                    efficiency = {"Van": 9.0, "Pickup": 11.0, "Truck": 6.5}[vehicle_type]
                    liters = round((readings[entry + 1] - readings[entry]) / (efficiency * rng.uniform(0.85, 1.15)), 2)

                    price = round(
                        rng.uniform(54, 65),
                        2
                    )

                    total = round(liters * price, 2)

                    gas_station = rng.choice([
                        "Petron",
                        "Shell",
                        "Caltex",
                        "Phoenix",
                        "Cleanfuel",
                        "SEAOIL",
                        "Unioil",
                        "Jetti",
                        "PTT",
                        "Flying V"
                    ])

                    db.execute("""
                        INSERT INTO fuel_logs (
                            vehicle_id,
                            transaction_date,
                            odometer_reading,
                            fuel_liters,
                            price_per_liter,
                            gas_station,
                            total_cost,
                            created_by
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        vehicle_id,
                        transaction_date.isoformat(),
                        odometer,
                        liters,
                        price,
                        gas_station,
                        total,
                        driver_id
                    ))

                current_odometer = readings[-1]

                db.execute("""
                    UPDATE vehicles
                    SET current_odometer = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (
                    current_odometer,
                    vehicle_id
                ))

                # ==================================
                # 5. MILEAGE-BASED MAINTENANCE
                # ==================================

                # Vehicle-specific parts, labor and mileage allowance.
                oil_base, brake_base = {
                    "Van": (3200, 1600),
                    "Pickup": (2800, 1300),
                    "Truck": (6200, 2900),
                }[vehicle_type]
                wear = 1 + base_odometer / 500000
                oil_estimate = round(oil_base * wear * rng.uniform(0.85, 1.15), 2)
                brake_estimate = round(brake_base * wear * rng.uniform(0.85, 1.15), 2)
                oil_actual = round(oil_estimate * rng.uniform(0.90, 1.12), 2)
                brake_actual = round(brake_estimate * rng.uniform(0.90, 1.12), 2)

                last_service_odometer = readings[2]
                service_date = dates[1]

                interval_km = 1000 if number % 3 == 0 else 5000

                next_due_odometer = (
                    last_service_odometer + interval_km
                )

                cursor = db.execute("""
                    INSERT INTO maintenance_schedules (
                        vehicle_id,
                        maintenance_name,
                        schedule_type,
                        last_service_odometer,
                        interval_km,
                        next_due_odometer,
                        estimated_cost,
                        notes,
                        status,
                        created_by
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    vehicle_id,
                    "Engine Oil Change",
                    "mileage",
                    last_service_odometer,
                    interval_km,
                    next_due_odometer,
                    oil_estimate,
                    "Replace engine oil and filter; inspect fluid levels.",
                    "Active",
                    owner_id
                ))

                mileage_schedule_id = cursor.lastrowid

                # ==================================
                # 6. DATE-BASED MAINTENANCE
                # ==================================

                last_service_date = dates[2]

                interval_days = 7 if number % 4 == 0 else 30

                next_due_date = last_service_date + timedelta(
                    days=interval_days
                )

                cursor = db.execute("""
                    INSERT INTO maintenance_schedules (
                        vehicle_id,
                        maintenance_name,
                        schedule_type,
                        last_service_date,
                        interval_days,
                        next_due_date,
                        estimated_cost,
                        notes,
                        status,
                        created_by
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    vehicle_id,
                    "Brake Inspection",
                    "date",
                    last_service_date.isoformat(),
                    interval_days,
                    next_due_date.isoformat(),
                    brake_estimate,
                    "Inspect brake pads, fluid and hydraulic lines.",
                    "Active",
                    owner_id
                ))

                date_schedule_id = cursor.lastrowid

                # ==================================
                # 7. MAINTENANCE SERVICE HISTORY
                # ==================================

                service_records = [
                    (
                        mileage_schedule_id,
                        "Engine Oil Change",
                        service_date,
                        last_service_odometer,
                        oil_actual
                    ),
                    (
                        date_schedule_id,
                        "Brake Inspection",
                        last_service_date,
                        readings[3],
                        brake_actual
                    )
                ]

                for record in service_records:

                    schedule_id, name, serviced, mileage, cost = record

                    db.execute("""
                        INSERT INTO maintenance_records (
                            vehicle_id,
                            schedule_id,
                            maintenance_name,
                            service_date,
                            odometer_reading,
                            actual_cost,
                            service_provider,
                            remarks,
                            completed_by
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        vehicle_id,
                        schedule_id,
                        name,
                        serviced.isoformat(),
                        mileage,
                        cost,
                        ["Northline Fleet Workshop", "Riverbend Auto Care", "Westfield Diesel Works"][number % 3],
                        "Service completed; vehicle cleared for operation.",
                        mechanic_id
                    ))

                # ==================================
                # 8. AUDIT LOG
                # ==================================

                db.execute("""
                    INSERT INTO audit_logs (
                        user_id,
                        action,
                        module,
                        target_id,
                        description
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    owner_id,
                    "CREATE_VEHICLE",
                    "vehicles",
                    vehicle_id,
                    f"Registered vehicle {plate}"
                ))

        # ==========================================
        # 9. DISPLAY DATABASE SUMMARY
        # ==========================================

        print("\n" + "=" * 45)
        print("FLEETTRACK DATABASE SEEDING COMPLETE")
        print("=" * 45)

        for role in ("fleet_owner", "driver", "mechanic"):

            count = db.execute("""
                SELECT COUNT(*)
                FROM users
                WHERE role = ?
            """, (role,)).fetchone()[0]

            print(f"{role.title():25} {count}")

        tables = [
            "vehicles",
            "fuel_logs",
            "maintenance_schedules",
            "maintenance_records",
            "vehicle_assignments",
            "audit_logs"
        ]

        for table in tables:

            count = db.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table:25} {count}")

        print("=" * 45)
        print("Existing records preserved.")
        print(f"Fleet Owner email: {owner_email}")
        if owner_created:
            print("New Fleet Owner password configured securely.")
        else:
            print("Existing Fleet Owner password unchanged.")
        print("New employee accounts use the supplied demo password.")


if __name__ == "__main__":

    try:

        seed_database()

    except Exception as error:

        print(f"Seeding failed: {error}")
        raise SystemExit(1)
