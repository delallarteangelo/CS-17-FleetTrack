import unittest
import sqlite3
from unittest.mock import patch
from tests.base import DatabaseTestCase
from routes.api_v2 import api_bp
from routes.auth import auth
from werkzeug.security import generate_password_hash


class TestAPI(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.app.register_blueprint(auth)
        self.app.register_blueprint(api_bp)
        self.client = self.app.test_client()
        self.users = {}
        for role in ('fleet_owner', 'driver', 'mechanic'):
            cursor = self.db.execute(
                'INSERT INTO users (full_name,email,password_hash,role,is_active) VALUES (?,?,?,?,1)',
                (role, role+'@example.test', generate_password_hash('TestPassword123', method='pbkdf2:sha256:1000'), role))
            self.users[role] = cursor.lastrowid
        self.db.commit()

    def login(self, role, version=None):
        user_id = self.users[role]
        row = self.db.execute('SELECT session_version FROM users WHERE id=?', (user_id,)).fetchone()
        with self.client.session_transaction() as session:
            session.clear()
            session.update(user_id=user_id, role=role, session_version=row['session_version'] if version is None else version)

    def check(self, path, status):
        response = self.client.get('/api/v2'+path)
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        self.assertTrue(response.is_json)
        self.assertEqual(response.headers.get('Cache-Control'), 'no-store')
        body = response.get_json()
        self.assertEqual(body['success'], status == 200)
        return body['data'] if status == 200 else body['error']['code']

    def test_health(self):
        self.assertEqual(self.check('/health', 200)['database'], 'connected')

    def test_health_database_failure(self):
        with patch('routes.api_v2.get_db', side_effect=sqlite3.OperationalError('private detail')):
            self.assertEqual(self.check('/health', 503), 'DATABASE_UNAVAILABLE')

    def test_guest_denied(self):
        for path in ('/vehicles','/fuel-logs','/maintenance-schedules','/maintenance-records','/reports/summary','/pipeline/latest'):
            with self.subTest(path=path):
                self.assertEqual(self.check(path,401),'AUTHENTICATION_REQUIRED')

    def test_owner_empty_vehicles(self):
        self.login('fleet_owner')
        self.assertEqual(self.check('/vehicles',200)['total'],0)

    def test_driver_empty_vehicles(self):
        self.login('driver')
        self.assertEqual(self.check('/vehicles',200)['vehicles'],[])

    def test_mechanic_vehicles(self):
        self.login('mechanic')
        self.check('/vehicles',200)

    def test_pagination_boundaries(self):
        self.login('fleet_owner')
        for limit in (1,100):
            self.assertEqual(self.check(f'/vehicles?limit={limit}',200)['limit'],limit)

    def test_invalid_pagination(self):
        self.login('fleet_owner')
        for query in ('limit=0','limit=101','limit=abc','offset=-1','limit=1&limit=2'):
            with self.subTest(query=query):
                self.assertEqual(self.check('/vehicles?'+query,400),'VALIDATION_ERROR')

    def test_missing_vehicle(self):
        self.login('fleet_owner')
        self.assertEqual(self.check('/vehicles/999',404),'VEHICLE_NOT_FOUND')

    def test_invalid_vehicle_id(self):
        self.login('fleet_owner')
        self.check('/vehicles/0',400)

    def test_driver_fuel(self):
        self.login('driver')
        self.assertEqual(self.check('/fuel-logs',200)['summary']['total_expense'],0)

    def test_mechanic_fuel_denied(self):
        self.login('mechanic')
        self.check('/fuel-logs',403)

    def test_owner_fuel(self):
        self.login('fleet_owner')
        self.check('/fuel-logs',200)
        self.check('/fuel-logs/999',404)

    def test_mechanic_maintenance(self):
        self.login('mechanic')
        self.assertEqual(self.check('/maintenance-schedules',200)['total'],0)
        self.assertEqual(self.check('/maintenance-records',200)['total'],0)

    def test_driver_maintenance_denied(self):
        self.login('driver')
        self.check('/maintenance-schedules',403)
        self.check('/maintenance-records',403)

    def test_missing_maintenance(self):
        self.login('fleet_owner')
        self.check('/maintenance-schedules/999',404)
        self.check('/maintenance-records/999',404)

    def test_report_summary(self):
        self.login('fleet_owner')
        result=self.check('/reports/summary?year=2026',200)
        self.assertEqual(result['summary']['combined_expense'],0)
        self.assertTrue(result['summary']['totals_verified'])

    def test_monthly_report(self):
        self.login('fleet_owner')
        self.assertEqual(len(self.check('/reports/monthly?year=2026',200)['monthly_reports']),12)

    def test_vehicle_report(self):
        self.login('fleet_owner')
        self.assertEqual(self.check('/reports/vehicles?year=2026',200)['total'],0)

    def test_invalid_report_filters(self):
        self.login('fleet_owner')
        for path in ('/reports/summary?year=1899','/reports/summary?month=13','/reports/monthly?month=1'):
            self.check(path,400)

    def test_employee_reports_denied(self):
        for role in ('driver','mechanic'):
            self.login(role)
            self.check('/reports/summary',403)

    def test_pipeline_not_executed(self):
        self.login('fleet_owner')
        for path in ('/pipeline/latest','/pipeline/results'):
            self.assertEqual(self.check(path,404),'PIPELINE_NOT_EXECUTED')

    def test_pipeline_employee_denied(self):
        self.login('mechanic')
        self.check('/pipeline/latest',403)
        self.check('/pipeline/results',403)

    def test_stale_session(self):
        self.login('fleet_owner',version=-1)
        self.check('/vehicles',401)

    def test_inactive_account(self):
        self.login('driver')
        self.db.execute('UPDATE users SET is_active=0 WHERE id=?',(self.users['driver'],))
        self.db.commit()
        self.check('/vehicles',401)


if __name__ == '__main__':
    unittest.main()
