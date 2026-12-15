import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch
from flask import g
from tests.base import DatabaseTestCase
from routes.fuel import validate_fuel_data, fuel_bp
from models.fuel import FuelLog

ROOT = Path(__file__).resolve().parent.parent

def load_baseline():
    spec = importlib.util.spec_from_file_location('fuel_baseline', ROOT / 'ai-slop' / 'fuel_log.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.app.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
    return module

class FuelComparisonTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.raw = load_baseline()
        self.client = self.raw.app.test_client()
        self.vehicle_id = self.db.execute("INSERT INTO vehicles (vehicle_name, plate_number, vehicle_type, make_model, year, fuel_type, current_odometer, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ('Comparison Vehicle','CMP-001','Van','Demo Van',2020,'Diesel',1000,'Active')).lastrowid
        self.db.commit()
        self.form = dict(
            vehicle_id=str(self.vehicle_id),
            transaction_date='2026-12-08',
            odometer_reading='1500',
            fuel_liters='40',
            price_per_liter='60',
            gas_station='Petron'
        )
        self.app.register_blueprint(fuel_bp)
        from routes.auth import auth
        self.app.register_blueprint(auth)

    def baseline(self, **changes):
        data = dict(vehicle='Comparison Vehicle', date=self.form['transaction_date'], odometer=self.form['odometer_reading'], liters=self.form['fuel_liters'], price=self.form['price_per_liter'])
        data.update(changes)
        return self.client.post('/', data=data)

    def engineered(self, **changes):
        data = dict(self.form, **changes)
        # Isolate input validation from authorization; authorization tested separately.
        with patch('routes.fuel.require_vehicle_access'):
            return FuelLog.create(validate_fuel_data(data))

    def rejected(self, raw_changes, engineered_changes):
        self.assertEqual(self.baseline(**raw_changes).status_code, 200)
        self.assertEqual(len(self.raw.fuel_logs), 1)
        with self.assertRaises(ValueError):
            self.engineered(**engineered_changes)
        self.assertEqual(FuelLog.count(), 0)

    def test_valid_transaction_and_cost(self):
        self.assertEqual(self.baseline().status_code, 200)
        row = FuelLog.get_by_id(self.engineered())
        self.assertEqual(self.raw.fuel_logs[0]['total'], 2400)
        self.assertEqual(row['total_cost'], 2400)

    def test_negative_quantity(self):
        self.rejected({'liters':'-1'}, {'fuel_liters':'-1'})

    def test_zero_quantity(self):
        self.rejected({'liters':'0'}, {'fuel_liters':'0'})

    def test_negative_price(self):
        self.rejected({'price':'-1'}, {'price_per_liter':'-1'})

    def test_zero_price(self):
        self.rejected({'price':'0'}, {'price_per_liter':'0'})

    def test_invalid_numeric(self):
        self.assertEqual(self.baseline(liters='abc').status_code, 500)
        with self.assertRaises(ValueError):
            self.engineered(fuel_liters='abc')
        self.assertEqual(FuelLog.count(), 0)

    def test_invalid_date(self):
        self.rejected({'date':'invalid'}, {'transaction_date':'invalid'})

    def test_empty_vehicle(self):
        self.rejected({'vehicle':''}, {'vehicle_id':''})

    def test_negative_odometer(self):
        self.rejected({'odometer':'-1'}, {'odometer_reading':'-1'})

    def test_equal_current_odometer(self):
        self.rejected({'odometer':'1000'}, {'odometer_reading':'1000'})

    def test_nonfinite_quantity(self):
        self.rejected({'liters':'nan'}, {'fuel_liters':'nan'})

    def test_unauthenticated_submission(self):
        self.assertEqual(self.baseline().status_code, 200)
        response = self.app.test_client().post('/fuel/add', data=self.form)
        self.assertIn(response.status_code, (302, 303, 401, 403))
        self.assertEqual(FuelLog.count(), 0)

    def test_persistence(self):
        from contextlib import closing
        import sqlite3

        self.baseline()
        log_id = self.engineered()

        self.assertEqual(len(load_baseline().fuel_logs), 0)

        with closing(sqlite3.connect(self.database_path)) as connection:
            row = connection.execute(
                "SELECT total_cost, gas_station FROM fuel_logs WHERE id = ?",
                (log_id,)
            ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row[0], 2400)
        self.assertEqual(row[1], 'Petron')

if __name__ == '__main__':
    unittest.main()
