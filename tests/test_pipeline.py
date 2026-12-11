"""Regression coverage for the integrated six-stage pipeline."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from config import Config


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bootstrap = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.bootstrap.cleanup)
        with patch.object(Config, 'DATABASE', Path(cls.bootstrap.name) / 'bootstrap.db'), patch.dict(os.environ, {'SECRET_KEY': 'pipeline-test-only'}):
            from app import app
        cls.app = app

    def setUp(self):
        from database.db import init_db, get_db
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        old = self.app.config.copy()
        # Restore configuration, including removal of new keys.
        def restore():
            self.app.config.clear()
            self.app.config.update(old)
        self.addCleanup(restore)
        self.app.config.update(TESTING=True, DATABASE=root/'test.db', PIPELINE_OUTPUT_DIR=root/'output', SECRET_KEY='test-only', WTF_CSRF_ENABLED=False, SESSION_COOKIE_SECURE=False)
        self.output = root/'output'
        with self.app.app_context():
            init_db()
            db = get_db()
            for role in ('fleet_owner', 'driver', 'mechanic'):
                db.execute('INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)', (role,role+'@example.test','not-a-real-password',role))
            db.execute("INSERT INTO vehicles(vehicle_name,plate_number,vehicle_type,make_model,year,fuel_type,current_odometer) VALUES('Van','TEST-01','Van','Test',2020,'Diesel',100)")
            db.commit()
        self.client = self.app.test_client()
        self.login(1,'fleet_owner')

    def login(self, uid, role):
        with self.client.session_transaction() as session:
            session.clear()
            session.update(user_id=uid, role=role, session_version=0)

    def seed_expenses(self, invalid=False):
        from database.db import get_db
        with self.app.app_context():
            db = get_db()
            db.execute("INSERT INTO fuel_logs(vehicle_id,transaction_date,odometer_reading,fuel_liters,price_per_liter,total_cost) VALUES(1,'2026-01-01',120,10,60.25,602.50)")
            db.execute("INSERT INTO maintenance_records(vehicle_id,maintenance_name,service_date,odometer_reading,actual_cost) VALUES(1,'Oil change','2026-02-01',130,250.25)")
            if invalid:
                db.execute("INSERT INTO fuel_logs(vehicle_id,transaction_date,odometer_reading,fuel_liters,price_per_liter,total_cost) VALUES(1,'not-a-date',130,5,60,300)")
            db.commit()

    def run_snapshot(self):
        from pipeline.run import run_pipeline
        with self.app.app_context():
            return run_pipeline()

    def test_full_run_and_persistence(self):
        from database.db import get_db
        from pipeline.repository import PipelineRepository
        self.seed_expenses()
        result = self.run_snapshot()
        report, data = result['execution'], result['analytics']
        self.assertEqual(report['status'], 'success')
        self.assertEqual([s['stage'] for s in report['stages']], ['Acquire','Validate','Clean','Process','Store','Serve'])
        self.assertEqual(report['successful_stages'], 6)
        self.assertEqual(data['summary']['combined_expense'], 852.75)
        self.assertEqual(data['record_count'], 2)
        self.assertEqual(len(data['monthly_expenses']), 2)
        self.assertEqual(len(data['vehicle_expenses']), 1)
        with self.app.app_context():
            self.assertEqual(PipelineRepository.get_latest_execution()['run_id'], report['run_id'])
            self.assertEqual(PipelineRepository.get_results(report['run_id'])['summary'], data['summary'])
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM pipeline_stage_logs').fetchone()[0],6)
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM fuel_logs').fetchone()[0],1)
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM maintenance_records').fetchone()[0],1)
        self.assertEqual(json.loads((self.output/'latest_execution.json').read_text())['run_id'],report['run_id'])
        self.assertEqual(json.loads((self.output/'latest_results.json').read_text())['run_id'],report['run_id'])
        self.assertTrue((self.output/'history'/f"{report['run_id']}.json").exists())

    def test_rejected_records_and_counts(self):
        self.seed_expenses(invalid=True)
        result = self.run_snapshot()
        self.assertEqual(result['execution']['status'],'success')
        self.assertEqual(result['analytics']['record_count'],2)
        self.assertEqual(result['analytics']['rejected_count'],1)
        self.assertEqual(result['analytics']['rejected_records'][0]['record_type'],'fuel')
        self.assertEqual(sum(stage['rejected_count'] for stage in result['execution']['stages']),1)
        self.assertEqual(result['execution']['stages'][1]['input_count'],3)

    def test_empty_dataset(self):
        result = self.run_snapshot()
        self.assertEqual(result['execution']['status'],'success')
        self.assertEqual(result['analytics']['record_count'],0)
        self.assertEqual(result['analytics']['summary']['combined_expense'],0)
        self.assertTrue(result['analytics']['summary']['totals_verified'])

    def test_failed_run_and_recovery(self):
        from database.db import get_db
        from pipeline.repository import PipelineRepository
        from services.exceptions import PipelineError
        self.seed_expenses()
        prior = self.run_snapshot()
        with patch('pipeline.run.serve_data', side_effect=PipelineError('Serve','Test failure')):
            failed = self.run_snapshot()
        run_id = failed['execution']['run_id']
        self.assertEqual(failed['execution']['status'],'failed')
        self.assertEqual(failed['execution']['failed_stages'],1)
        self.assertIsNone(failed['analytics'])
        with self.app.app_context():
            self.assertIsNone(PipelineRepository.get_results(run_id))
            self.assertEqual(get_db().execute('SELECT COUNT(*) FROM pipeline_results WHERE run_id=?',(run_id,)).fetchone()[0],0)
            self.assertIsNotNone(PipelineRepository.get_results(prior['execution']['run_id']))
        self.assertEqual(self.client.get('/api/pipeline/latest').json['data']['execution']['status'],'failed')
        self.assertEqual(self.client.get('/api/pipeline/results').status_code,409)
        recovered = self.run_snapshot()
        self.assertEqual(recovered['execution']['status'],'success')
        self.assertEqual(self.client.get('/api/pipeline/results').status_code,200)

    def test_owner_routes_and_api_contract(self):
        self.assertEqual(self.client.get('/api/pipeline/latest').status_code,404)
        self.assertEqual(self.client.get('/api/pipeline/results').status_code,404)
        self.assertEqual(self.client.get('/pipeline').status_code,200)
        self.seed_expenses()
        self.run_snapshot()
        latest = self.client.get('/api/pipeline/latest')
        results = self.client.get('/api/pipeline/results')
        self.assertEqual(latest.status_code,200)
        self.assertEqual(results.status_code,200)
        self.assertEqual(latest.headers['Cache-Control'],'no-store')
        self.assertEqual(latest.json['data']['execution']['run_id'],results.json['data']['run_id'])
        self.assertEqual(len(latest.json['data']['stages']),6)
        self.assertEqual(results.json['data']['summary']['combined_expense'],852.75)
        page = self.client.get('/pipeline').get_data(as_text=True)
        self.assertIn('Run Pipeline',page)
        self.assertIn('/api/pipeline/latest',page)
        self.assertIn('852.75',page)
        self.assertIn('aria-label="Data Pipeline"',page)  # Owner-only link is now intentionally visible.
        for uid, role in [(2,'driver'),(3,'mechanic')]:
            self.login(uid,role)
            self.assertEqual(self.client.get('/pipeline').status_code,403)
            self.assertEqual(self.client.post('/pipeline/run').status_code,403)
            self.assertEqual(self.client.get('/api/pipeline/latest').status_code,403)
            self.assertEqual(self.client.get('/api/pipeline/results').status_code,403)
        with self.client.session_transaction() as session:
            session.clear()
        self.assertEqual(self.client.get('/api/pipeline/latest').status_code,401)
        self.assertEqual(self.client.get('/api/pipeline/results').status_code,401)
        self.assertEqual(self.client.get('/pipeline').status_code,302)

    def test_run_form_and_csrf(self):
        self.seed_expenses()
        self.app.config['WTF_CSRF_ENABLED'] = True
        self.assertEqual(self.client.post('/pipeline/run').status_code,400)
        import re
        page = self.client.get('/pipeline').get_data(as_text=True)
        token = re.search(r'name="csrf_token"\s+value="([^"]+)"', page).group(1)
        response = self.client.post('/pipeline/run',data={'csrf_token':token})
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.client.get('/api/pipeline/results').json['data']['summary']['total_records'],2)

    def test_tampered_results_rejected(self):
        from database.db import get_db
        self.seed_expenses()
        result = self.run_snapshot()
        payload = result['analytics']
        payload['summary']['combined_expense'] = 0
        with self.app.app_context():
            db = get_db()
            db.execute('UPDATE pipeline_results SET analytics_json=? WHERE run_id=?',(json.dumps(payload),result['execution']['run_id']))
            db.commit()
        self.assertEqual(self.client.get('/api/pipeline/results').status_code,503)

    def test_architecture_and_comparison_preserved(self):
        with self.client.get('/architecture') as page:
            self.assertEqual(page.status_code,200)
            html = page.get_data(as_text=True)
            self.assertIn('Implemented independent ELEC4 processing pipeline',html)
            self.assertIn('/api/pipeline/results',html)
            self.assertNotIn('Implementation deferred',html)
        self.assertEqual(self.client.get('/compare').status_code,200)
