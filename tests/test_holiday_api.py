import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import Mock, patch
import requests
from tests.base import DatabaseTestCase
from services.holiday_api import HolidayAPI
from services.holiday_cache import HolidayCache
from services.holiday_advisory import HolidayAdvisory
from services.exceptions import DataValidationError, ExternalAPIError

YEAR = 2026
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def raw(**changes):
    return dict(date='2026-12-25', name='Christmas Day', localName='Araw ng Pasko', countryCode='PH', types=['Public'], **{'global': True}) | changes

def holidays():
    return HolidayAPI.validate_response([raw()], YEAR)

class TestHolidayAPI(unittest.TestCase):
    def test_valid_response(self):
        self.assertEqual(holidays()[0]['local_name'], 'Araw ng Pasko')

    def test_year_boundaries(self):
        for year in (1900, 2100):
            self.assertEqual(HolidayAPI.validate_year(year), year)

    def test_invalid_year(self):
        for year in (1899, 2101, True, '2026'):
            with self.subTest(year=year), self.assertRaises(DataValidationError):
                HolidayAPI.validate_year(year)

    def test_invalid_payload(self):
        for payload in ({}, [], [None], [raw(date='2026-02-30')], [raw(countryCode='US')], [raw(name='')], [raw(types=[])], [raw(date='2027-01-01')]):
            with self.subTest(payload=payload), self.assertRaises(ExternalAPIError):
                HolidayAPI.validate_response(payload, YEAR)

    def test_duplicate_normalization(self):
        self.assertEqual(len(HolidayAPI.validate_response([raw(), raw(name=' Christmas  Day ')], YEAR)), 1)

    def test_filter_nonpublic(self):
        self.assertEqual(len(HolidayAPI.validate_response([raw(), raw(name='Regional', **{'global': False}), raw(name='Other', types=['Bank'])], YEAR)), 1)

    @patch('services.holiday_api.requests.get')
    def test_fetch_success(self, get):
        get.return_value = Mock(status_code=200, headers={'Content-Type':'application/json'})
        get.return_value.json.return_value = [raw()]
        self.assertEqual(HolidayAPI.fetch_holidays(YEAR), holidays())
        get.assert_called_once_with('https://date.nager.at/api/v3/PublicHolidays/2026/PH', headers={'Accept':'application/json'}, timeout=(3,5), allow_redirects=False)

    @patch('services.holiday_api.requests.get', side_effect=requests.Timeout)
    def test_timeout(self, get):
        with self.assertRaises(ExternalAPIError): HolidayAPI.fetch_holidays(YEAR)

    @patch('services.holiday_api.requests.get', side_effect=requests.ConnectionError)
    def test_connection_failure(self, get):
        with self.assertRaises(ExternalAPIError): HolidayAPI.fetch_holidays(YEAR)

    @patch('services.holiday_api.requests.get')
    def test_http_failure(self, get):
        get.return_value.status_code = 503
        with self.assertRaises(ExternalAPIError): HolidayAPI.fetch_holidays(YEAR)

    @patch('services.holiday_api.requests.get')
    def test_content_type(self, get):
        get.return_value = Mock(status_code=200, headers={'Content-Type':'text/html'})
        with self.assertRaises(ExternalAPIError): HolidayAPI.fetch_holidays(YEAR)

    @patch('services.holiday_api.requests.get')
    def test_invalid_json(self, get):
        get.return_value = Mock(status_code=200, headers={'Content-Type':'application/json'})
        get.return_value.json.side_effect = requests.exceptions.JSONDecodeError('invalid', '', 0)
        with self.assertRaises(ExternalAPIError): HolidayAPI.fetch_holidays(YEAR)

class TestHolidayCache(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        clock = patch.object(HolidayCache, 'utc_now', return_value=NOW)
        self.clock = clock.start()
        self.addCleanup(clock.stop)

    def test_missing(self):
        self.assertIsNone(HolidayCache.get(YEAR))

    def test_roundtrip(self):
        self.assertEqual(HolidayCache.save(YEAR, holidays()), HolidayCache.get(YEAR))

    def test_fresh(self):
        HolidayCache.save(YEAR, holidays())
        self.assertTrue(HolidayCache.is_fresh(YEAR))

    def test_exact_expiration(self):
        HolidayCache.save(YEAR, holidays())
        self.clock.return_value = NOW + timedelta(hours=24, microseconds=-1)
        self.assertTrue(HolidayCache.is_fresh(YEAR))
        self.clock.return_value = NOW + timedelta(hours=24)
        self.assertFalse(HolidayCache.is_fresh(YEAR))
        self.assertTrue(HolidayCache.get(YEAR)['is_expired'])

    def test_upsert(self):
        HolidayCache.save(YEAR, holidays())
        HolidayCache.save(YEAR, holidays())
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM holiday_cache').fetchone()[0], 1)

    def test_corrupt_json(self):
        HolidayCache.save(YEAR, holidays())
        self.db.execute("UPDATE holiday_cache SET holidays_json = 'invalid'")
        self.db.commit()
        with self.assertRaises(ExternalAPIError): HolidayCache.get(YEAR)

    def test_wrong_count(self):
        HolidayCache.save(YEAR, holidays())
        self.db.execute('UPDATE holiday_cache SET record_count = 2')
        self.db.commit()
        with self.assertRaises(ExternalAPIError): HolidayCache.get(YEAR)

    def test_invalid_timestamp(self):
        with self.assertRaises(ExternalAPIError): HolidayCache.parse_timestamp('2026-01-01')

class TestHolidayAdvisory(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        cooldown = patch.object(HolidayAdvisory, '_retry_after', {})
        cooldown.start()
        self.addCleanup(cooldown.stop)
        clock = patch.object(HolidayCache, 'utc_now', return_value=NOW)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        network = patch.object(HolidayAPI, 'fetch_holidays', return_value=holidays())
        self.fetch = network.start()
        self.addCleanup(network.stop)

    def test_cache_first(self):
        HolidayCache.save(YEAR, holidays())
        self.assertEqual(HolidayAdvisory.get_holidays(YEAR)['source'], 'cache')
        self.fetch.assert_not_called()

    def test_external_then_cache(self):
        self.assertEqual(HolidayAdvisory.get_holidays(YEAR)['source'], 'external')
        self.assertEqual(HolidayAdvisory.get_holidays(YEAR)['source'], 'cache')
        self.fetch.assert_called_once_with(YEAR)

    def test_stale_fallback(self):
        HolidayCache.save(YEAR, holidays())
        self.clock.return_value = NOW + timedelta(days=1)
        self.fetch.side_effect = ExternalAPIError('offline')
        with self.assertLogs('services.holiday_advisory', level='WARNING'):
            result = HolidayAdvisory.get_holidays(YEAR)
        self.assertEqual(result['source'], 'stale_cache')
        self.assertTrue(result['is_stale'])

    def test_unavailable_and_cooldown(self):
        self.fetch.side_effect = ExternalAPIError('offline')
        with self.assertLogs('services.holiday_advisory', level='WARNING'):
            result = HolidayAdvisory.get_holidays(YEAR)
        self.assertEqual(result['status'], 'unavailable')
        self.assertEqual(HolidayAdvisory.get_holidays(YEAR)['holidays'], [])
        self.fetch.assert_called_once_with(YEAR)

    def test_cooldown_boundary(self):
        with patch('services.holiday_advisory.time.monotonic', return_value=100) as timer:
            HolidayAdvisory.register_failure(YEAR)
            timer.return_value = 159.999
            self.assertTrue(HolidayAdvisory.is_retry_blocked(YEAR))
            timer.return_value = 160
            self.assertFalse(HolidayAdvisory.is_retry_blocked(YEAR))

    def test_cache_write_failure(self):
        with patch.object(HolidayCache, 'save', side_effect=ExternalAPIError('disk')):
            with self.assertLogs('services.holiday_advisory', level='WARNING'):
                result = HolidayAdvisory.get_holidays(YEAR)
        self.assertEqual(result['source'], 'external_uncached')
        self.assertEqual(result['holidays'], holidays())

    def test_schedule_matching(self):
        schedule = dict(id=1, vehicle_id=1, maintenance_name='Inspection', status='Active', schedule_type='date', next_due_date='2026-12-25')
        result = HolidayAdvisory.get_schedule_advisories([schedule, dict(schedule, id=2, schedule_type='mileage'), dict(schedule, id=3, status='Completed'), dict(schedule, id=4, next_due_date='2026-12-26')], today=date(2026,12,25))
        self.assertEqual(result['eligible_schedules'], 2)
        self.assertEqual(list(result['advisories']), [1])
        self.assertEqual(result['checked_years'], [YEAR])
        self.fetch.assert_called_once_with(YEAR)

    def test_empty_schedules(self):
        result = HolidayAdvisory.get_schedule_advisories([], today=date(2026,1,1))
        self.assertEqual(result['total_advisories'], 0)
        self.fetch.assert_not_called()

if __name__ == '__main__':
    unittest.main()
