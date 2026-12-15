import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import date
from config import Config

# Configure BEFORE importing app: initialization must never touch the real database.
class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        with patch.object(Config, 'DATABASE', Path(cls.temp.name)/'bootstrap.db'), patch.dict(os.environ, {'SECRET_KEY':'test-only-not-production'}):
            from app import app
        cls.app = app

    def setUp(self):
        from database.db import init_db, get_db
        from models.user import User
        self.case = tempfile.TemporaryDirectory()
        self.addCleanup(self.case.cleanup)
        old = self.app.config.copy()
        self.addCleanup(self.app.config.update, old)
        self.app.config.update(TESTING=True, DATABASE=Path(self.case.name)/'test.db', WTF_CSRF_ENABLED=False, SECRET_KEY='test-only', SESSION_COOKIE_SECURE=False)
        with self.app.app_context():
            init_db()
            db = get_db()
            from werkzeug.security import generate_password_hash
            for role in ('fleet_owner','driver','mechanic'):
                db.execute('INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)',(role,role+'@example.com',generate_password_hash('TestPassword123'),role))
            db.commit()
        self.client = self.app.test_client()
        self.login(1,'fleet_owner')
        self.vehicle = dict(vehicle_name='Test Van',plate_number='TST 1001',vehicle_type='Van',make_model='Toyota Hiace',year=2020,fuel_type='Diesel',current_odometer=100,status='Active')

    def login(self, uid, role):
        with self.client.session_transaction() as s:
            s.clear(); s.update(user_id=uid,role=role,session_version=0)

    def create(self):
        response=self.client.post('/api/vehicles',json=self.vehicle)
        self.assertEqual(response.status_code,201,response.get_data(as_text=True))
        return response.json['id']

    def test_vehicle_crud(self):
        vid=self.create(); url=f'/api/vehicles/{vid}'
        self.assertEqual(self.client.get(url).json['plate_number'],'TST 1001')
        self.assertEqual(len(self.client.get('/api/vehicles').json),1)
        self.assertEqual(self.client.put(url,json=dict(self.vehicle,vehicle_name='Updated')).status_code,200)
        self.assertEqual(self.client.get(url).json['vehicle_name'],'Updated')
        self.assertEqual(self.client.delete(url).status_code,204)
        self.assertEqual(self.client.get(url).status_code,404)

    def test_vehicle_validation_and_conflict(self):
        self.assertEqual(self.client.post('/api/vehicles',json={}).status_code,400)
        self.assertEqual(self.client.post('/api/vehicles',json=dict(self.vehicle,current_odometer=-1)).status_code,400)
        self.vehicle['current_odometer']=0
        vid=self.create()
        self.assertEqual(self.client.post('/api/vehicles',json=self.vehicle).status_code,409)
        self.assertEqual(self.client.put(f'/api/vehicles/{vid}',json={}).status_code,400)

    def test_access(self):
        vid=self.create()
        self.login(2,'driver')
        self.assertEqual(self.client.get('/api/vehicles').json,[])
        self.assertEqual(self.client.get(f'/api/vehicles/{vid}').status_code,403)
        self.assertEqual(self.client.post('/api/vehicles',json=self.vehicle).status_code,403)
        self.assertEqual(self.client.get('/api/holidays/2026').status_code,403)
        with self.client.session_transaction() as s: s.clear()
        self.assertEqual(self.client.get('/api/vehicles').status_code,401)

    def test_fuel_and_reports(self):
        vid=self.create()
        data=dict(vehicle_id=vid,transaction_date=date.today().isoformat(),odometer_reading=100,fuel_liters=10,price_per_liter=60,gas_station='Petron')
        self.assertEqual(self.client.post('/api/fuel-logs',json=data).status_code,400)
        data['odometer_reading']=101
        r=self.client.post('/api/fuel-logs',json=data)
        self.assertEqual(r.status_code,201,r.get_data(as_text=True))
        logs = self.client.get('/api/fuel-logs').json
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]['gas_station'], 'Petron')
        self.assertEqual(self.client.get('/api/reports').json['total_expense'],600)
        self.assertEqual(self.client.get('/api/reports?month=13').status_code,400)

    def test_fuel_gas_station_validation(self):
        vid = self.create()

        data = dict(
            vehicle_id=vid,
            transaction_date=date.today().isoformat(),
            odometer_reading=101,
            fuel_liters=10,
            price_per_liter=60
        )

        # Missing gas station must be rejected.
        response = self.client.post('/api/fuel-logs', json=data)
        self.assertEqual(response.status_code, 400)

        # Invalid gas station values must be rejected.
        for station in ('', '   ', None, 123, 'A' * 101):
            with self.subTest(gas_station=station):
                response = self.client.post(
                    '/api/fuel-logs',
                    json=dict(data, gas_station=station)
                )
                self.assertEqual(response.status_code, 400)

        # Valid station names must be normalized and saved.
        response = self.client.post(
            '/api/fuel-logs',
            json=dict(data, gas_station='  Petron   -   Lingayen  ')
        )

        self.assertEqual(
            response.status_code,
            201,
            response.get_data(as_text=True)
        )

        logs = self.client.get('/api/fuel-logs').json

        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]['gas_station'], 'Petron - Lingayen')
        self.assertEqual(logs[0]['total_cost'], 600)

    def test_maintenance(self):
        vid=self.create(); self.login(3,'mechanic')
        data=dict(vehicle_id=vid,maintenance_name='Oil change',schedule_type='date',last_service_date='2020-01-01',interval_days=0,estimated_cost=100)
        self.assertEqual(self.client.post('/api/maintenance',json=data).status_code,400)
        data['interval_days']=1
        r=self.client.post('/api/maintenance',json=data)
        self.assertEqual(r.status_code,201,r.get_data(as_text=True))
        self.assertEqual(r.json['next_due_date'],'2020-01-02')
        self.assertEqual(len(self.client.get('/api/maintenance').json),1)

    @patch('routes.api.check')
    @patch('routes.api.holidays')
    def test_holiday_endpoints(self, holidays, check):
        from services.holidays import HolidayError
        holidays.return_value={'2026-12-25':'Christmas Day'}
        check.return_value=dict(date='2026-12-25',holiday='Christmas Day',suggested_date='2026-12-28')
        self.assertEqual(self.client.get('/api/holidays/2026').json,holidays.return_value)
        self.assertEqual(self.client.get('/api/holidays/check?date=2026-12-25').json,check.return_value)
        for query in ('','?date=2026-02-30','?date=invalid'):
            r=self.client.get('/api/holidays/check'+query)
            self.assertEqual(r.status_code,400); self.assertIn('error',r.json)
        check.side_effect=HolidayError('Unavailable')
        self.assertEqual(self.client.get('/api/holidays/check?date=2026-12-25').status_code,503)

    def test_csrf(self):
        self.app.config['WTF_CSRF_ENABLED']=True
        r=self.client.post('/api/vehicles',json=self.vehicle)
        self.assertEqual(r.status_code,400); self.assertIn('error',r.json)

    def test_architecture(self):
        with self.client.get('/architecture') as response:
            self.assertEqual(response.status_code,200)
