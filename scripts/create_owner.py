
from getpass import getpass

from app import app
from models.user import User


def create_owner():

    print("\n===== FLEETTRACK OWNER SETUP =====\n")

    full_name = input("Full name: ").strip()
    email = input("Email address: ").strip().lower()

    password = getpass("Password (minimum 8 characters): ")
    confirm_password = getpass("Confirm password: ")

    if password != confirm_password:
        print("\nError: Passwords do not match.")
        return

    try:

        with app.app_context():

            existing_user = User.find_by_email(email)

            if existing_user:
                print("\nError: This email is already registered.")
                return

            user_id = User.create(
                full_name=full_name,
                email=email,
                password=password,
                role="fleet_owner"
            )

            print("\nFleet Owner created successfully!")
            print(f"User ID: {user_id}")
            print(f"Name: {full_name}")
            print(f"Email: {email}")
            print("Role: Fleet Owner")

    except ValueError as error:

        print(f"\nError: {error}")

    except Exception as error:

        print(f"\nDatabase error: {error}")


if __name__ == "__main__":
    create_owner()
