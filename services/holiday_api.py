
"""External public holiday API integration for FleetTrack."""

from datetime import date

import requests

from services.exceptions import (
    DataValidationError,
    ExternalAPIError
)


class HolidayAPI:
    """Retrieve and validate Philippine public holiday data."""

    BASE_URL = "https://date.nager.at/api/v3"
    COUNTRY_CODE = "PH"
    PROVIDER = "Nager.Date"

    CONNECT_TIMEOUT = 3
    READ_TIMEOUT = 5

    MIN_YEAR = 1900
    MAX_YEAR = 2100

    @classmethod
    def validate_year(cls, year):
        """Validate the requested holiday year."""

        if type(year) is not int:

            raise DataValidationError(
                "Holiday year must be an integer."
            )

        if not cls.MIN_YEAR <= year <= cls.MAX_YEAR:

            raise DataValidationError(
                f"Holiday year must be between "
                f"{cls.MIN_YEAR} and {cls.MAX_YEAR}."
            )

        return year

    @classmethod
    def validate_response(cls, payload, year):
        """Validate and normalize external holiday records."""

        cls.validate_year(year)

        if not isinstance(payload, list):

            raise ExternalAPIError(
                "Unexpected holiday API response format."
            )

        if not payload:

            raise ExternalAPIError(
                "The holiday provider returned no records."
            )

        holidays = []
        seen_records = set()

        for record in payload:

            if not isinstance(record, dict):

                raise ExternalAPIError(
                    "Invalid holiday record format."
                )

            holiday_date = record.get("date")
            name = record.get("name")
            local_name = record.get("localName")
            country = record.get("countryCode")
            is_global = record.get("global")
            holiday_types = record.get("types")

            if not isinstance(holiday_date, str):

                raise ExternalAPIError(
                    "Holiday date is missing or invalid."
                )

            try:

                parsed_date = date.fromisoformat(
                    holiday_date
                )

            except ValueError as error:

                raise ExternalAPIError(
                    "The provider returned an invalid holiday date."
                ) from error

            if (
                parsed_date.year != year
                or parsed_date.isoformat() != holiday_date
            ):

                raise ExternalAPIError(
                    "Holiday date does not match the requested year."
                )

            if country != cls.COUNTRY_CODE:

                raise ExternalAPIError(
                    "Holiday country does not match the Philippines."
                )

            if (
                not isinstance(name, str)
                or not name.strip()
                or len(name) > 250
            ):

                raise ExternalAPIError(
                    "Holiday name is missing or invalid."
                )

            if (
                not isinstance(local_name, str)
                or not local_name.strip()
                or len(local_name) > 250
            ):

                raise ExternalAPIError(
                    "Local holiday name is missing or invalid."
                )

            if type(is_global) is not bool:

                raise ExternalAPIError(
                    "Holiday coverage information is invalid."
                )

            if (
                not isinstance(holiday_types, list)
                or not holiday_types
                or not all(
                    isinstance(item, str)
                    and item.strip()
                    for item in holiday_types
                )
            ):

                raise ExternalAPIError(
                    "Holiday classification is invalid."
                )

            # Only nationwide public holidays are relevant
            # to the current FleetTrack advisory feature.

            if not is_global or "Public" not in holiday_types:

                continue

            normalized_name = " ".join(name.split())

            record_key = (
                holiday_date,
                normalized_name.casefold()
            )

            if record_key in seen_records:

                continue

            seen_records.add(record_key)

            holidays.append({
                "date": holiday_date,
                "name": normalized_name,
                "local_name": " ".join(local_name.split()),
                "country_code": country,
                "global": is_global,
                "types": sorted(set(holiday_types))
            })

        if not holidays:

            raise ExternalAPIError(
                "No nationwide public holidays were returned."
            )

        holidays.sort(
            key=lambda item: (
                item["date"],
                item["name"]
            )
        )

        return holidays

    @classmethod
    def fetch_holidays(cls, year):
        """Retrieve validated holidays from the external API."""

        cls.validate_year(year)

        url = (
            f"{cls.BASE_URL}/PublicHolidays/"
            f"{year}/{cls.COUNTRY_CODE}"
        )

        try:

            response = requests.get(
                url,
                headers={
                    "Accept": "application/json"
                },
                timeout=(
                    cls.CONNECT_TIMEOUT,
                    cls.READ_TIMEOUT
                ),
                allow_redirects=False
            )

            if response.status_code != 200:

                raise ExternalAPIError(
                    "The holiday provider returned "
                    f"HTTP {response.status_code}."
                )

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "application/json" not in content_type:

                raise ExternalAPIError(
                    "The holiday provider returned "
                    "an unsupported response format."
                )

            payload = response.json()

        except requests.Timeout as error:

            raise ExternalAPIError(
                "The holiday provider took too long to respond."
            ) from error

        except requests.ConnectionError as error:

            raise ExternalAPIError(
                "Unable to connect to the holiday provider."
            ) from error

        except requests.exceptions.JSONDecodeError as error:

            raise ExternalAPIError(
                "The holiday provider returned invalid JSON."
            ) from error

        except requests.RequestException as error:

            raise ExternalAPIError(
                "The external holiday request failed."
            ) from error

        return cls.validate_response(payload, year)
