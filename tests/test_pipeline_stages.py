import unittest
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests.base import DatabaseTestCase
from pipeline.acquire import acquire_data
from pipeline.validate import validate_data
from pipeline.clean import clean_data
from pipeline.process import process_data
from pipeline.store import store_data
from pipeline.serve import serve_data
from pipeline.monitor import PipelineMonitor
from pipeline.repository import PipelineRepository
from pipeline.run import run_pipeline
from services.exceptions import PipelineError


def raw_data():
    return {
        'vehicle_ids': {1}, 'record_count': 2,
        'fuel_records': [
            dict(
                id=1,
                vehicle_id=1,
                transaction_date='2026-01-01',
                odometer_reading=100,
                fuel_liters=10,
                price_per_liter=60,
                gas_station='  Petron   -   Lingayen  ',
                total_cost=600
            )
        ],
        'maintenance_records': [dict(id=1, vehicle_id=1, service_date='2026-02-01', odometer_reading=200, maintenance_name='  Oil   Change  ', actual_cost=400, service_provider=None, remarks='  Test  ')]
    }


def empty_data():
    return dict(vehicle_ids=set(), record_count=0, fuel_records=[], maintenance_records=[])


def analytics(raw=None):
    return process_data(clean_data(validate_data(raw_data() if raw is None else raw)))


class TestAcquire(DatabaseTestCase):
    def test_positive(self):
        self.db.execute("INSERT INTO vehicles (vehicle_name, plate_number, vehicle_type, make_model, year, fuel_type, current_odometer, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ('Test Van', 'TEST-001', 'Van', 'Test Model', 2020, 'Diesel', 0, 'Active'))
        vehicle_id = self.db.execute('SELECT id FROM vehicles').fetchone()[0]
        self.db.execute(
            'INSERT INTO fuel_logs (vehicle_id, transaction_date, odometer_reading, fuel_liters, price_per_liter, gas_station, total_cost) VALUES (?, ?, ?, ?, ?, ?, ?)',
            (vehicle_id, '2026-01-01', 100, 10, 60, 'Petron', 600)
        )
        self.db.commit()
        result = acquire_data()
        self.assertEqual(result['record_count'], 1)
        self.assertEqual(result['vehicle_ids'], {vehicle_id})
        self.assertEqual(result['fuel_records'][0]['total_cost'], 600)
        self.assertEqual(
            result['fuel_records'][0]['gas_station'],
            'Petron'
        )

    def test_negative(self):
        with patch('pipeline.acquire.get_db', side_effect=sqlite3.OperationalError('test failure')):
            with self.assertRaises(PipelineError):
                acquire_data()

    def test_boundary_empty(self):
        self.assertEqual(acquire_data(), empty_data())


class TestValidate(unittest.TestCase):
    def test_positive(self):
        result = validate_data(raw_data())
        self.assertEqual(result['valid_count'], 2)
        self.assertEqual(result['rejected_count'], 0)

    def test_negative_values(self):
        for field, value in [('fuel_liters', -1), ('price_per_liter', 0), ('vehicle_id', 99), ('transaction_date', 'invalid'), ('total_cost', float('nan'))]:
            with self.subTest(field=field):
                data = raw_data()
                data['fuel_records'][0][field] = value
                result = validate_data(data)
                self.assertEqual(result['rejected_count'], 1)
                self.assertEqual(result['valid_count'], 1)

    def test_invalid_gas_station(self):
        for station in ('', '   ', 123, 'A' * 101):
            with self.subTest(gas_station=station):
                data = raw_data()
                data['fuel_records'][0]['gas_station'] = station

                result = validate_data(data)

                self.assertEqual(result['rejected_count'], 1)
                self.assertEqual(result['valid_count'], 1)

    def test_legacy_missing_gas_station(self):
        data = raw_data()
        del data['fuel_records'][0]['gas_station']

        result = validate_data(data)

        self.assertEqual(result['valid_count'], 2)
        self.assertEqual(result['rejected_count'], 0)

    def test_legacy_null_gas_station(self):
        data = raw_data()
        data['fuel_records'][0]['gas_station'] = None

        result = validate_data(data)

        self.assertEqual(result['valid_count'], 2)
        self.assertEqual(result['rejected_count'], 0)

    def test_duplicate(self):
        data = raw_data()
        data['fuel_records'].append(data['fuel_records'][0].copy())
        data['record_count'] = 3
        self.assertEqual(validate_data(data)['rejected_count'], 1)

    def test_boundary_zero_maintenance(self):
        data = raw_data()
        data['maintenance_records'][0]['actual_cost'] = 0
        self.assertEqual(validate_data(data)['valid_count'], 2)

    def test_empty(self):
        self.assertEqual(validate_data(empty_data())['record_count'], 0)


class TestClean(unittest.TestCase):
    def test_positive(self):
        result = clean_data(validate_data(raw_data()))
        self.assertEqual(result['record_count'], 2)
        self.assertEqual(result['records'][0]['expense_amount'], 600)
        self.assertEqual(
            result['records'][0]['gas_station'],
            'Petron - Lingayen'
        )
        self.assertEqual(result['records'][1]['description'], 'Oil Change')
        self.assertEqual(result['records'][1]['service_provider'], '')
        self.assertEqual(result['records'][1]['remarks'], 'Test')

    def test_clean_legacy_gas_station(self):
        data = raw_data()
        data['fuel_records'][0]['gas_station'] = None

        result = clean_data(validate_data(data))

        self.assertIsNone(
            result['records'][0]['gas_station']
        )

        self.assertEqual(
            result['records'][0]['expense_amount'],
            600
        )

    def test_negative(self):
        with self.assertRaises(PipelineError):
            clean_data({})

    def test_boundary_empty(self):
        self.assertEqual(clean_data(validate_data(empty_data()))['records'], [])


class TestProcess(unittest.TestCase):
    def test_positive(self):
        result = analytics()
        summary = result['summary']
        self.assertEqual(summary['fuel_expense'], 600)
        self.assertEqual(summary['maintenance_expense'], 400)
        self.assertEqual(summary['combined_expense'], 1000)
        self.assertEqual(summary['fuel_percentage'], 60)
        self.assertTrue(summary['totals_verified'])
        self.assertEqual(len(result['monthly_expenses']), 2)
        self.assertEqual(result['vehicle_expenses'][0]['combined_expense'], 1000)

    def test_negative(self):
        data = clean_data(validate_data(raw_data()))
        data['records'][0]['record_type'] = 'unsupported'
        with self.assertRaises(PipelineError):
            process_data(data)

    def test_boundary_empty(self):
        summary = analytics(empty_data())['summary']
        self.assertEqual(summary['combined_expense'], 0)
        self.assertEqual(summary['fuel_percentage'], 0)
        self.assertTrue(summary['totals_verified'])


class TestStoreServe(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.output = Path(self.temp_directory.name) / 'results.json'

    def test_store_positive(self):
        result = store_data(analytics(), self.output)
        self.assertTrue(self.output.is_file())
        self.assertEqual(result['record_count'], 2)
        self.assertGreater(result['file_size_bytes'], 0)

    def test_store_negative(self):
        data = analytics()
        data['summary']['totals_verified'] = False
        with self.assertRaises(PipelineError):
            store_data(data, self.output)
        self.assertFalse(self.output.exists())

    def test_store_boundary_empty(self):
        self.assertEqual(store_data(analytics(empty_data()), self.output)['record_count'], 0)

    def test_serve_positive(self):
        store_data(analytics(), self.output)
        self.assertEqual(serve_data(self.output)['summary']['combined_expense'], 1000)

    def test_serve_negative_corrupt(self):
        self.output.write_text('{invalid', encoding='utf-8')
        with self.assertRaises(PipelineError):
            serve_data(self.output)

    def test_serve_missing(self):
        with self.assertRaises(PipelineError):
            serve_data(self.output)

    def test_serve_boundary_empty(self):
        store_data(analytics(empty_data()), self.output)
        self.assertEqual(serve_data(self.output)['record_count'], 0)

    def test_database_storage(self):
        monitor = PipelineMonitor()
        PipelineRepository.create_run(monitor.run_id, monitor.get_report()['started_at'])
        store_data(analytics(), self.output, run_id=monitor.run_id)
        self.assertEqual(serve_data(run_id=monitor.run_id, allow_running=True)['record_count'], 2)
        with self.assertRaises(PipelineError):
            serve_data(run_id=monitor.run_id)


class TestMonitor(unittest.TestCase):
    def test_success(self):
        monitor = PipelineMonitor()
        monitor.run_stage('Acquire', lambda: {'record_count': 2})
        report = monitor.finish()
        self.assertEqual(report['successful_stages'], 1)
        self.assertEqual(report['stages'][0]['output_count'], 2)
        self.assertGreaterEqual(report['duration_ms'], 0)

    def test_failure(self):
        monitor = PipelineMonitor()
        with self.assertRaises(PipelineError):
            monitor.run_stage('Acquire', lambda: None)
        self.assertEqual(monitor.finish()['failed_stages'], 1)

    def test_finished_run(self):
        monitor = PipelineMonitor()
        monitor.finish()
        with self.assertRaises(PipelineError):
            monitor.run_stage('Acquire', lambda: {})


class TestPipelineExecution(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        directory = Path(self.temp_directory.name)
        self.app.config["PIPELINE_OUTPUT_DIR"] = directory / "output"

    def test_success(self):
        with patch('pipeline.run.acquire_data', return_value=raw_data()):
            result = run_pipeline()
        report = result['execution']
        self.assertEqual(report['status'], 'success')
        self.assertEqual(report['successful_stages'], 6)
        self.assertEqual([s['stage'] for s in report['stages']], ['Acquire', 'Validate', 'Clean', 'Process', 'Store', 'Serve'])
        self.assertEqual(serve_data(run_id=report['run_id'])['summary']['combined_expense'], 1000)
        self.assertEqual(PipelineRepository.get_latest_execution()['run_id'], report['run_id'])

    def test_failure_and_recovery(self):
        with patch('pipeline.run.serve_data', side_effect=PipelineError('Serve', 'Test failure')):
            failed = run_pipeline()
        report = failed['execution']
        self.assertEqual(report['status'], 'failed')
        self.assertEqual(report['successful_stages'], 5)
        self.assertEqual(report['failed_stages'], 1)
        self.assertIsNone(failed['analytics'])
        self.assertIsNone(PipelineRepository.get_results(report['run_id'], allow_running=True))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM pipeline_results').fetchone()[0], 0)
        self.assertEqual(run_pipeline()['execution']['status'], 'success')

    def test_boundary_empty(self):
        result = run_pipeline()
        self.assertEqual(result['execution']['status'], 'success')
        self.assertEqual(result['analytics']['record_count'], 0)


if __name__ == '__main__':
    unittest.main()
