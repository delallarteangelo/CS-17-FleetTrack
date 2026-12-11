"""Verify new capabilities against the full baseline Flask application."""
from unittest.mock import patch
from tests import test_api as api_fixture

# Reuse the isolated fixture without rediscovering its inherited tests.
class MergeIntegrationTests(__import__('unittest').TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = api_fixture.ApiTests('test_vehicle_crud')
        api_fixture.ApiTests.setUpClass()
        cls.addClassCleanup(api_fixture.ApiTests.doClassCleanups)
    def setUp(self):
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.client = self.fixture.client
        self.app = self.fixture.app
        self.app.config['PIPELINE_OUTPUT_DIR'] = __import__('pathlib').Path(self.fixture.case.name)/'pipeline-output'
        self.addCleanup(self.app.config.pop,'PIPELINE_OUTPUT_DIR',None)
    def test_legacy_and_paginated_api_coexist(self):
        vehicle = self.fixture.create()
        self.assertIsInstance(self.client.get('/api/vehicles').json,list)
        r=self.client.get('/api/v2/vehicles?limit=1')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json['data']['vehicles'][0]['id'],vehicle)
        self.assertEqual(r.json['data']['limit'],1)
        self.assertEqual(self.client.get('/api/v2/vehicles?limit=0').status_code,400)
    def test_new_read_resources_on_both_prefixes(self):
        for endpoint in ('health','maintenance-schedules','maintenance-records','reports/summary','reports/monthly','reports/vehicles'):
            for prefix in ('/api/','/api/v2/'):
                with self.subTest(endpoint=endpoint,prefix=prefix):
                    response=self.client.get(prefix+endpoint)
                    self.assertEqual(response.status_code,200,response.get_data(as_text=True))
                    self.assertTrue(response.json['success'])
    def test_pipeline_run_api_and_permissions(self):
        for prefix in ('/api','/api/v2'):
            self.assertEqual(self.client.post(prefix+'/pipeline/run').status_code,200)
            self.assertEqual(self.client.get(prefix+'/pipeline/results').status_code,200)
        self.fixture.login(2,'driver')
        self.assertEqual(self.client.post('/api/pipeline/run').status_code,403)
        self.assertEqual(self.client.post('/api/v2/pipeline/run').status_code,403)
        self.fixture.login(1,'fleet_owner')
        self.app.config['WTF_CSRF_ENABLED']=True
        self.assertEqual(self.client.post('/api/pipeline/run').status_code,400)
        self.assertEqual(self.client.post('/api/v2/pipeline/run').status_code,400)
    def test_persistent_holiday_contract_and_details(self):
        from services.holiday_advisory import HolidayAdvisory
        result={'status':'success','source':'cache','is_stale':False,'holidays':[{'date':'2026-12-25','name':'Christmas Day'}]}
        with patch.object(HolidayAdvisory,'get_holidays',return_value=result):
            self.assertEqual(self.client.get('/api/holidays/2026').json,{'2026-12-25':'Christmas Day'})
            self.assertEqual(self.client.get('/api/holidays/details/2026').json['data']['source'],'cache')
            self.assertEqual(self.client.get('/api/v2/holidays/details/2026').status_code,200)
        with patch.object(HolidayAdvisory,'get_holidays',return_value=dict(result,status='degraded',is_stale=True,source='stale_cache',message='Stale information')):
            self.assertEqual(self.client.get('/api/holidays/2026').status_code,503)
            self.assertTrue(self.client.get('/api/holidays/details/2026').json['data']['is_stale'])
    def test_technical_pages_and_advisory_fragment(self):
        for url in ('/architecture','/architecture/expanded','/architecture/diagram','/compare','/compare/fuel','/pipeline','/maintenance/holiday-advisory'):
            with self.subTest(url=url):
                response=self.client.get(url)
                self.assertEqual(response.status_code,200,response.get_data(as_text=True))
                response.close()
        html=self.client.get('/maintenance').get_data(as_text=True)
        self.assertNotIn('holiday-advisory-panel',html)
        advisory = self.client.get('/maintenance/holiday-advisory').get_data(as_text=True)
        self.assertIn('Public Holiday Advisory', advisory)
        self.assertIn('css/holiday-advisory.css', advisory)
        self.fixture.login(2,'driver')
        self.assertEqual(self.client.get('/maintenance/holiday-advisory').status_code,403)
    def test_api_http_errors(self):
        for url in ('/api/v2/not-a-route','/api/not-a-route'):
            response=self.client.get(url)
            self.assertEqual(response.status_code,404)
            self.assertTrue(response.is_json)
        response=self.client.post('/api/v2/vehicles')
        self.assertEqual(response.status_code,405)
        self.assertIn('GET',response.headers['Allow'])
