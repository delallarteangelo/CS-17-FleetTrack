"""Philippine public holidays, cached by year for 24 hours."""
import json
import time
from datetime import timedelta
from threading import Lock
from urllib.request import urlopen

class HolidayError(Exception):
    pass

_cache = {}
_lock = Lock()

def holidays(year):
    if not 1900 <= year <= 2100:
        raise ValueError('Invalid year')
    with _lock:
        cached = _cache.get(year)
        if cached and time.monotonic() - cached[0] < 86400:
            return cached[1]
        try:
            with urlopen(f'https://date.nager.at/api/v3/PublicHolidays/{year}/PH', timeout=5) as response:
                rows = json.load(response)
            if not isinstance(rows, list):
                raise ValueError('Unexpected response')
            result = {r['date']: r['name'] for r in rows if r.get('global') and 'Public' in r.get('types', [])}
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise HolidayError('Holiday information temporarily unavailable') from exc
        _cache[year] = (time.monotonic(), result)
        return result

def check(day):
    name = holidays(day.year).get(day.isoformat())
    alternative = None
    if name:
        candidate = day
        remaining = 31
        while remaining > 0:
            remaining -= 1
            candidate += timedelta(days=1)
            if candidate.weekday() < 5 and candidate.isoformat() not in holidays(candidate.year):
                alternative = candidate.isoformat()
                break
    return {'date': day.isoformat(), 'holiday': name, 'suggested_date': alternative}
