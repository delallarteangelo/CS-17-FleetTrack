import unittest
import test_api

class MaintenanceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = test_api.ApiTests('test_maintenance')
        test_api.ApiTests.setUpClass()
        cls.addClassCleanup(test_api.ApiTests.doClassCleanups)
    def setUp(self):
        f = self.fixture
        self.addCleanup(f.doCleanups)
        f.setUp()
        vid = f.create()
        f.login(3,'mechanic')
        self.client = f.client
        self.data = dict(vehicle_id=vid,maintenance_name='Oil change',schedule_type='date',last_service_date='2026-01-01',interval_days=1,estimated_cost=100)
    def test_valid(self):
        self.assertEqual(self.client.post('/api/maintenance',json=self.data).status_code,201)
    def test_zero_interval(self):
        self.assertEqual(self.client.post('/api/maintenance',json=dict(self.data,interval_days=0)).status_code,400)
    def test_negative_cost(self):
        self.assertEqual(self.client.post('/api/maintenance',json=dict(self.data,estimated_cost=-1)).status_code,400)
    def test_invalid_date(self):
        self.assertEqual(self.client.post('/api/maintenance',json=dict(self.data,last_service_date='invalid')).status_code,400)
