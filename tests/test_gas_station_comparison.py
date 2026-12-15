
import unittest

from tests.base import DatabaseTestCase
from models.fuel import FuelLog


class GasStationComparisonTests(DatabaseTestCase):

    def setUp(self):
        super().setUp()

        self.diesel_id = self.create_vehicle(
            "Diesel Van", "TEST-001", "Diesel"
        )

        self.gasoline_id = self.create_vehicle(
            "Gasoline Car", "TEST-002", "Gasoline"
        )

    def create_vehicle(self, name, plate, fuel_type):
        cursor = self.db.execute("""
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
            name, plate, "Van", "Test Vehicle",
            2020, fuel_type, 1000, "Active"
        ))

        self.db.commit()

        return cursor.lastrowid

    def add_fuel(
        self,
        station,
        price,
        transaction_date="2026-12-15",
        vehicle_id=None
    ):
        if vehicle_id is None:
            vehicle_id = self.diesel_id

        odometer = self.db.execute("""
            SELECT current_odometer
            FROM vehicles
            WHERE id = ?
        """, (vehicle_id,)).fetchone()[0] + 100

        cursor = self.db.execute("""
            INSERT INTO fuel_logs (
                vehicle_id,
                transaction_date,
                odometer_reading,
                fuel_liters,
                price_per_liter,
                gas_station,
                total_cost
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            vehicle_id,
            transaction_date,
            odometer,
            10,
            price,
            station,
            round(price * 10, 2)
        ))

        self.db.commit()

        return cursor.lastrowid

    def comparison(self):
        return [
            dict(row)
            for row in FuelLog.get_gas_station_comparison()
        ]

    def test_cheapest_station_ranking(self):
        self.add_fuel("Caltex", 82.60)
        self.add_fuel("Shell", 81.25)
        self.add_fuel("Petron", 79.25)

        results = self.comparison()

        self.assertEqual(
            [row["gas_station"] for row in results],
            ["Petron", "Shell", "Caltex"]
        )

        self.assertEqual(
            results[0]["price_per_liter"], 79.25
        )

    def test_latest_price_not_historical_lowest(self):
        self.add_fuel("Petron", 55, "2026-12-10")
        self.add_fuel("Petron", 80, "2026-12-15")
        self.add_fuel("Shell", 75, "2026-12-15")

        results = self.comparison()

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["gas_station"], "Shell")
        self.assertEqual(results[1]["price_per_liter"], 80)

    def test_separate_fuel_types(self):
        self.add_fuel("Petron", 79.25)

        self.add_fuel(
            "Petron", 65,
            vehicle_id=self.gasoline_id
        )

        results = self.comparison()

        self.assertEqual(len(results), 2)

        prices = {
            row["fuel_type"]: row["price_per_liter"]
            for row in results
        }

        self.assertEqual(prices["Diesel"], 79.25)
        self.assertEqual(prices["Gasoline"], 65)

    def test_case_insensitive_station_grouping(self):
        self.add_fuel("Petron", 75, "2026-12-10")
        self.add_fuel("petron", 80, "2026-12-12")
        self.add_fuel(" PETRON ", 79, "2026-12-15")

        results = self.comparison()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["price_per_liter"], 79)

    def test_missing_stations_excluded(self):
        self.add_fuel(None, 50)
        self.add_fuel("", 51)
        self.add_fuel("   ", 52)
        self.add_fuel("Shell", 80)

        results = self.comparison()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["gas_station"], "Shell")

    def test_equal_price_handling(self):
        self.add_fuel("Shell", 79)
        self.add_fuel("Petron", 79)

        results = self.comparison()

        self.assertEqual(len(results), 2)

        self.assertEqual(
            [row["price_per_liter"] for row in results],
            [79, 79]
        )

    def test_empty_comparison(self):
        self.assertEqual(self.comparison(), [])

    def test_latest_id_breaks_same_date_tie(self):
        self.add_fuel("Petron", 75)
        self.add_fuel("Petron", 82)

        results = self.comparison()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["price_per_liter"], 82)

    def test_gas_station_persistence(self):
        log_id = self.add_fuel("Petron - Lingayen", 79.25)

        record = FuelLog.get_by_id(log_id)

        self.assertEqual(
            record["gas_station"],
            "Petron - Lingayen"
        )

        self.assertEqual(record["total_cost"], 792.50)


if __name__ == "__main__":
    unittest.main()
