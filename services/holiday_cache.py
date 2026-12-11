
"""Persistent SQLite cache for external holiday information."""

import json
import sqlite3

from datetime import datetime, timedelta, timezone

from database.db import get_db

from services.holiday_api import HolidayAPI

from services.exceptions import (
    ExternalAPIError,
    DataValidationError
)


class HolidayCache:
    """Manage validated holiday data stored in SQLite."""

    CACHE_DURATION = timedelta(hours=24)
    SCHEMA_VERSION = 1

    @staticmethod
    def utc_now():
        """Return the current timezone-aware UTC timestamp."""

        return datetime.now(timezone.utc)

    @staticmethod
    def parse_timestamp(value):
        """Parse and validate a stored UTC timestamp."""

        try:

            timestamp = datetime.fromisoformat(value)

            if timestamp.tzinfo is None:

                raise ValueError(
                    "Timestamp must contain timezone information."
                )

            return timestamp.astimezone(timezone.utc)

        except (TypeError, ValueError) as error:

            raise ExternalAPIError(
                "Invalid holiday cache timestamp."
            ) from error

    @classmethod
    def validate_cached_holidays(cls, holidays, year):
        """Revalidate normalized holiday records."""

        if not isinstance(holidays, list):

            raise ExternalAPIError(
                "Invalid cached holiday collection."
            )

        provider_records = []

        for holiday in holidays:

            if not isinstance(holiday, dict):

                raise ExternalAPIError(
                    "Invalid cached holiday record."
                )

            provider_records.append({
                "date": holiday.get("date"),
                "name": holiday.get("name"),
                "localName": holiday.get("local_name"),
                "countryCode": holiday.get("country_code"),
                "global": holiday.get("global"),
                "types": holiday.get("types")
            })

        validated = HolidayAPI.validate_response(
            provider_records,
            year
        )

        if len(validated) != len(holidays):

            raise ExternalAPIError(
                "Cached holiday records are inconsistent."
            )

        return validated

    @classmethod
    def save(cls, year, holidays):
        """Insert or replace validated holiday cache data."""

        HolidayAPI.validate_year(year)

        validated = cls.validate_cached_holidays(
            holidays,
            year
        )

        fetched_at = cls.utc_now()

        expires_at = (
            fetched_at + cls.CACHE_DURATION
        )

        try:

            payload = json.dumps(
                validated,
                ensure_ascii=False,
                allow_nan=False
            )

            db = get_db()

            with db:

                db.execute("""
                    INSERT INTO holiday_cache (
                        country_code,
                        holiday_year,
                        provider,
                        holidays_json,
                        record_count,
                        fetched_at,
                        expires_at,
                        schema_version
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)

                    ON CONFLICT (
                        country_code,
                        holiday_year
                    )
                    DO UPDATE SET
                        provider = excluded.provider,
                        holidays_json = excluded.holidays_json,
                        record_count = excluded.record_count,
                        fetched_at = excluded.fetched_at,
                        expires_at = excluded.expires_at,
                        schema_version = excluded.schema_version
                """, (
                    HolidayAPI.COUNTRY_CODE,
                    year,
                    HolidayAPI.PROVIDER,
                    payload,
                    len(validated),
                    fetched_at.isoformat(),
                    expires_at.isoformat(),
                    cls.SCHEMA_VERSION
                ))

        except (
            sqlite3.Error,
            TypeError,
            ValueError
        ) as error:

            raise ExternalAPIError(
                "Unable to save holiday cache data."
            ) from error

        return {
            "country_code": HolidayAPI.COUNTRY_CODE,
            "year": year,
            "provider": HolidayAPI.PROVIDER,
            "holidays": validated,
            "record_count": len(validated),
            "fetched_at": fetched_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "is_expired": False,
            "schema_version": cls.SCHEMA_VERSION
        }

    @classmethod
    def get(cls, year):
        """Retrieve and validate cached holiday information."""

        HolidayAPI.validate_year(year)

        try:

            db = get_db()

            row = db.execute("""
                SELECT *
                FROM holiday_cache
                WHERE country_code = ?
                AND holiday_year = ?
            """, (
                HolidayAPI.COUNTRY_CODE,
                year
            )).fetchone()

        except sqlite3.Error as error:

            raise ExternalAPIError(
                "Unable to retrieve holiday cache data."
            ) from error

        if row is None:

            return None

        if row["schema_version"] != cls.SCHEMA_VERSION:

            raise ExternalAPIError(
                "Unsupported holiday cache schema version."
            )

        if row["provider"] != HolidayAPI.PROVIDER:

            raise ExternalAPIError(
                "Unexpected holiday cache provider."
            )

        try:

            holidays = json.loads(
                row["holidays_json"]
            )

        except (TypeError, ValueError) as error:

            raise ExternalAPIError(
                "Cached holiday JSON is invalid."
            ) from error

        validated = cls.validate_cached_holidays(
            holidays,
            year
        )

        if len(validated) != row["record_count"]:

            raise ExternalAPIError(
                "Holiday cache record count is inconsistent."
            )

        fetched_at = cls.parse_timestamp(
            row["fetched_at"]
        )

        expires_at = cls.parse_timestamp(
            row["expires_at"]
        )

        now = cls.utc_now()

        if (
            expires_at <= fetched_at
            or fetched_at > now
            or expires_at - fetched_at != cls.CACHE_DURATION
        ):

            raise ExternalAPIError(
                "Holiday cache expiration information is invalid."
            )

        return {
            "country_code": row["country_code"],
            "year": row["holiday_year"],
            "provider": row["provider"],
            "holidays": validated,
            "record_count": len(validated),
            "fetched_at": fetched_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "is_expired": now >= expires_at,
            "schema_version": row["schema_version"]
        }

    @classmethod
    def is_fresh(cls, year):
        """Check whether valid, unexpired cache data exists."""

        cached = cls.get(year)

        return (
            cached is not None
            and not cached["is_expired"]
        )
