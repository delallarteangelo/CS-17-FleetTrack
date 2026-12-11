
from app import app
from database.db import get_db


def check_vehicles():

    with app.app_context():

        db = get_db()

        vehicles = db.execute("""
            SELECT
                id,
                vehicle_name,
                plate_number,
                vehicle_type,
                make_model,
                year,
                fuel_type,
                current_odometer,
                status
            FROM vehicles
            ORDER BY id DESC
        """).fetchall()

        print("\n========== FLEETTRACK VEHICLES ==========\n")

        if not vehicles:
            print("No vehicle records found.")

        for vehicle in vehicles:

            print(f"ID: {vehicle['id']}")
            print(f"Name: {vehicle['vehicle_name']}")
            print(f"Plate: {vehicle['plate_number']}")
            print(f"Type: {vehicle['vehicle_type']}")
            print(f"Model: {vehicle['make_model']}")
            print(f"Year: {vehicle['year']}")
            print(f"Fuel: {vehicle['fuel_type']}")
            print(f"Odometer: {vehicle['current_odometer']} km")
            print(f"Status: {vehicle['status']}")
            print("----------------------------------------")

        print(f"\nTOTAL VEHICLES: {len(vehicles)}")


if __name__ == "__main__":
    check_vehicles()
