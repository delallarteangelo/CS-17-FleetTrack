
import unittest
from unittest.mock import patch

from models.reports import Report


class TestEfficiencyVariation(unittest.TestCase):

    def calculate(self, logs):
        with patch("models.reports.get_db") as mock_db:
            mock_db.return_value.execute.return_value.fetchall.return_value = logs

            return Report.get_fuel_performance(2026)

    def make_log(self, odometer, liters, day):
        return {
            "vehicle_id": 1,
            "transaction_date": f"2026-01-{day:02d}",
            "odometer_reading": odometer,
            "fuel_liters": liters,
            "total_cost": liters * 60
        }

    def test_different_efficiency_readings(self):
        logs = [
            self.make_log(1000, 10, 1),
            self.make_log(1100, 10, 2),
            self.make_log(1300, 10, 3)
        ]

        result = self.calculate(logs)

        self.assertEqual(result["efficiency_std_dev"], 5.0)

    def test_empty_fuel_logs(self):
        result = self.calculate([])

        self.assertEqual(result["efficiency_std_dev"], 0.0)

    def test_single_efficiency_reading(self):
        logs = [
            self.make_log(1000, 10, 1),
            self.make_log(1100, 10, 2)
        ]

        result = self.calculate(logs)

        self.assertEqual(result["efficiency_std_dev"], 0.0)

    def test_identical_efficiency_readings(self):
        logs = [
            self.make_log(1000, 10, 1),
            self.make_log(1100, 10, 2),
            self.make_log(1200, 10, 3)
        ]

        result = self.calculate(logs)

        self.assertEqual(result["efficiency_std_dev"], 0.0)

    def test_non_increasing_odometer(self):
        logs = [
            self.make_log(1000, 10, 1),
            self.make_log(900, 10, 2)
        ]

        result = self.calculate(logs)

        self.assertEqual(result["efficiency_std_dev"], 0.0)


if __name__ == "__main__":
    unittest.main()
