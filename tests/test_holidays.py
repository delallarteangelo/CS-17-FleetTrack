import io
import json
import unittest
from datetime import date
from unittest.mock import patch
from services import holidays as service

class HolidayTests(unittest.TestCase):
    def setUp(self):
        service._cache.clear()
        self.addCleanup(service._cache.clear)

    @patch('services.holidays.urlopen')
    def test_fetch_filter_cache_and_check(self, fetch):
        rows = [dict(date='2026-12-25', name='Christmas Day', global_=True, types=['Public']), dict(date='2026-12-28', name='Local holiday', global_=False, types=['Public'])]
        for row in rows:
            row['global'] = row.pop('global_')
        fetch.return_value.__enter__.return_value = io.StringIO(json.dumps(rows))
        self.assertEqual(service.check(date(2026,12,25))['suggested_date'], '2026-12-28')
        self.assertIsNone(service.check(date(2026,12,28))['holiday'])
        fetch.assert_called_once_with('https://date.nager.at/api/v3/PublicHolidays/2026/PH', timeout=5)

    @patch('services.holidays.urlopen', side_effect=TimeoutError())
    def test_timeout(self, fetch):
        with self.assertRaises(service.HolidayError):
            service.holidays(2026)

    @patch('services.holidays.urlopen')
    def test_malformed_response(self, fetch):
        fetch.return_value.__enter__.return_value = io.StringIO('{}')
        with self.assertRaises(service.HolidayError):
            service.holidays(2026)

    @patch('services.holidays.urlopen')
    def test_year_boundary(self, fetch):
        fetch.return_value.__enter__.side_effect = [io.StringIO('[]'), io.StringIO('[]')]
        self.assertEqual(service.holidays(1900), {})
        self.assertEqual(service.holidays(2100), {})
        for year in (1899,2101):
            with self.assertRaises(ValueError):
                service.holidays(year)
        self.assertEqual(fetch.call_count, 2)

    @patch('services.holidays.holidays')
    def test_cross_year(self, holidays):
        holidays.side_effect = lambda y: {2026:{'2026-12-31':'Holiday'},2027:{'2027-01-01':'New Year'}}[y]
        self.assertEqual(service.check(date(2026,12,31))['suggested_date'], '2027-01-04')
