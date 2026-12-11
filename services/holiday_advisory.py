
"""Holiday retrieval and maintenance advisory service."""

import logging
import time

from threading import Lock

from datetime import date

from services.holiday_api import HolidayAPI
from services.holiday_cache import HolidayCache
from services.exceptions import ExternalAPIError


logger = logging.getLogger(__name__)


class HolidayAdvisory:
    """Coordinate external holiday retrieval and caching."""


    RETRY_COOLDOWN_SECONDS = 60

    _retry_after = {}
    _retry_lock = Lock()

    @classmethod
    def is_retry_blocked(cls, year):
        """Check whether a failed year is in cooldown."""

        with cls._retry_lock:

            retry_after = cls._retry_after.get(year)

            if retry_after is None:
                return False

            if time.monotonic() >= retry_after:

                cls._retry_after.pop(year, None)

                return False

            return True

    @classmethod
    def register_failure(cls, year):
        """Temporarily prevent repeated external requests."""

        with cls._retry_lock:

            cls._retry_after[year] = (
                time.monotonic()
                + cls.RETRY_COOLDOWN_SECONDS
            )

    @classmethod
    def clear_retry_cooldown(cls, year):
        """Clear cooldown after successful retrieval."""

        with cls._retry_lock:

            cls._retry_after.pop(year, None)


    @classmethod
    def build_fallback(cls, year, cached):
        """Return stale cached data or a friendly unavailable response."""

        if cached is not None:

            return {
                **cached,
                "status": "degraded",
                "source": "stale_cache",
                "is_stale": True,
                "message": (
                    "The holiday provider is temporarily "
                    "unavailable. Previously saved holiday "
                    "information is being displayed and "
                    "may be outdated."
                )
            }

        return {
            "country_code": HolidayAPI.COUNTRY_CODE,
            "year": year,
            "provider": HolidayAPI.PROVIDER,
            "holidays": [],
            "record_count": 0,
            "fetched_at": None,
            "expires_at": None,
            "is_expired": None,
            "schema_version": HolidayCache.SCHEMA_VERSION,
            "status": "unavailable",
            "source": "none",
            "is_stale": False,
            "message": (
                "Holiday information is temporarily "
                "unavailable. Maintenance scheduling "
                "remains operational."
            )
        }




    @classmethod
    def get_holidays(cls, year):
        """Retrieve holidays using caching and retry protection."""

        HolidayAPI.validate_year(year)

        cached = None

        # STEP 1: Retrieve locally cached information.

        try:

            cached = HolidayCache.get(year)

        except ExternalAPIError:

            logger.warning(
                "Holiday cache could not be retrieved for %s.",
                year,
                exc_info=True
            )

        # STEP 2: Prefer fresh cached information.

        if cached is not None and not cached["is_expired"]:

            return {
                **cached,
                "status": "success",
                "source": "cache",
                "is_stale": False,
                "message": (
                    "Holiday information loaded "
                    "from the local cache."
                )
            }

        # STEP 3: Respect the retry cooldown.

        if cls.is_retry_blocked(year):

            return cls.build_fallback(
                year,
                cached
            )

        # STEP 4: Retrieve updated external information.

        try:

            holidays = HolidayAPI.fetch_holidays(year)

        except ExternalAPIError:

            cls.register_failure(year)

            logger.warning(
                "External holiday retrieval failed for %s.",
                year,
                exc_info=True
            )

            return cls.build_fallback(
                year,
                cached
            )

        # STEP 5: Clear cooldown after successful retrieval.

        cls.clear_retry_cooldown(year)

        # STEP 6: Save validated external information.

        try:

            saved = HolidayCache.save(
                year,
                holidays
            )

        except ExternalAPIError:

            logger.warning(
                "Holiday cache could not be saved for %s.",
                year,
                exc_info=True
            )

            return {
                "country_code": HolidayAPI.COUNTRY_CODE,
                "year": year,
                "provider": HolidayAPI.PROVIDER,
                "holidays": holidays,
                "record_count": len(holidays),
                "fetched_at": (
                    HolidayCache.utc_now().isoformat()
                ),
                "expires_at": None,
                "is_expired": None,
                "schema_version": HolidayCache.SCHEMA_VERSION,
                "status": "degraded",
                "source": "external_uncached",
                "is_stale": False,
                "message": (
                    "Current holiday information is available, "
                    "but local caching is temporarily unavailable."
                )
            }

        return {
            **saved,
            "status": "success",
            "source": "external",
            "is_stale": False,
            "message": (
                "Holiday information successfully updated "
                "from Nager.Date."
            )
        }



    @classmethod
    def get_current_year_holidays(cls):
        """Retrieve holidays for the current calendar year."""

        return cls.get_holidays(
            date.today().year
        )


    @classmethod
    def get_schedule_advisories(cls, schedules, today=None):
        """Match upcoming maintenance schedules with public holidays."""

        if today is None:

            today = date.today()

        eligible_schedules = []
        required_years = set()

        # Identify upcoming date-based maintenance schedules.

        for schedule in schedules:

            if schedule["status"] != "Active":

                continue

            if schedule["schedule_type"] != "date":

                continue

            due_date = schedule["next_due_date"]

            if not due_date:

                continue

            try:

                parsed_date = date.fromisoformat(due_date)

            except (TypeError, ValueError):

                continue

            if parsed_date < today:

                continue

            # Limit advisory coverage to this year and next year.

            if parsed_date.year not in (
                today.year,
                today.year + 1
            ):

                continue

            schedule_data = dict(schedule)

            eligible_schedules.append({
                "schedule_id": schedule["id"],
                "vehicle_id": schedule["vehicle_id"],
                "vehicle_name": schedule_data.get(
                    "vehicle_name"
                ) or f"Vehicle #{schedule['vehicle_id']}",
                "plate_number": schedule_data.get(
                    "plate_number"
                ) or "Not available",
                "maintenance_name": schedule["maintenance_name"],
                "due_date": parsed_date.isoformat(),
                "formatted_due_date": (
                    f"{parsed_date:%B} "
                    f"{parsed_date.day}, "
                    f"{parsed_date.year}"
                ),
                "year": parsed_date.year
            })
            required_years.add(parsed_date.year)

# Prioritize the nearest upcoming maintenance dates.

        eligible_schedules.sort(
            key=lambda schedule: (
                schedule["due_date"],
                schedule["vehicle_name"].casefold(),
                schedule["schedule_id"]
            )
        )

        holiday_lookup = {}
        year_results = {}

        # Retrieve each required holiday year only once.

        for year in sorted(required_years):

            result = cls.get_holidays(year)

            year_results[year] = {
                "status": result["status"],
                "source": result["source"],
                "is_stale": result["is_stale"],
                "record_count": result["record_count"],
                "fetched_at": result["fetched_at"],
                "message": result["message"]
            }

            for holiday in result["holidays"]:

                holiday_lookup.setdefault(
                    holiday["date"],
                    []
                ).append(holiday)

        advisories = {}

        # Match maintenance dates with holiday dates.

        for schedule in eligible_schedules:

            matching_holidays = holiday_lookup.get(
                schedule["due_date"],
                []
            )

            if not matching_holidays:

                continue

            year_result = year_results[
                schedule["year"]
            ]

            advisories[schedule["schedule_id"]] = {
                "schedule_id": schedule["schedule_id"],
                "vehicle_id": schedule["vehicle_id"],
                "vehicle_name": schedule["vehicle_name"],
                "plate_number": schedule["plate_number"],
                "maintenance_name": schedule["maintenance_name"],
                "due_date": schedule["due_date"],
                "formatted_due_date": schedule["formatted_due_date"],
                "holidays": matching_holidays,
                "is_stale": year_result["is_stale"],
                "source": year_result["source"],
                "message": (
                    "This maintenance date falls on a "
                    "public holiday. Confirm service provider "
                    "availability before your scheduled maintenance."
                )
            }

        unavailable_years = [
            year
            for year, result in year_results.items()
            if result["status"] == "unavailable"
        ]

        stale_years = [
            year
            for year, result in year_results.items()
            if result["is_stale"]
        ]

        return {
            "provider": HolidayAPI.PROVIDER,
            "country_code": HolidayAPI.COUNTRY_CODE,
            "advisories": advisories,
            "total_advisories": len(advisories),
            "eligible_schedules": len(eligible_schedules),
            "checked_years": sorted(required_years),
            "year_results": year_results,
            "unavailable_years": unavailable_years,
            "stale_years": stale_years
        }
