"""Legacy holiday endpoint contract backed by validated persistent cache."""
from datetime import timedelta
from services.holidays import HolidayError
from services.holiday_advisory import HolidayAdvisory
from services.exceptions import DataValidationError

def holidays(year):
    try:
        result = HolidayAdvisory.get_holidays(year)
    except DataValidationError as exc:
        raise ValueError(str(exc)) from exc
    # Legacy endpoints cannot signal staleness without changing their contract.
    # Use the details endpoint for stale-cache results and metadata.
    if result['status'] == 'unavailable' or result['is_stale']:
        raise HolidayError(result['message'])
    return {row['date']: row['name'] for row in result['holidays']}

def check(day):
    name = holidays(day.year).get(day.isoformat())
    alternative = None
    if name:
        for offset in range(1, 32):
            candidate = day + timedelta(days=offset)
            if candidate.weekday() < 5 and candidate.isoformat() not in holidays(candidate.year):
                alternative = candidate.isoformat()
                break
    return {'date': day.isoformat(), 'holiday': name, 'suggested_date': alternative}
