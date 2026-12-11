
# FleetTrack — External API Integration

## 1. Overview

FleetTrack integrates the Nager.Date Public Holidays API
to identify upcoming vehicle maintenance schedules that
coincide with Philippine public holidays.

The integration helps fleet owners and mechanics plan
maintenance activities and confirm service provider
availability.

Holiday advisories are informational. They do not
automatically modify maintenance schedules.

## 2. External API Provider

| Property | Description |
|---|---|
| Provider | Nager.Date |
| API Version | v3 |
| Base URL | https://date.nager.at/api/v3 |
| HTTP Method | GET |
| Response Format | JSON |
| Country Code | PH |
| Authentication | No API key required |
| Connection Timeout | 3 seconds |
| Read Timeout | 5 seconds |
| Cache Duration | 24 hours |
| Retry Cooldown | 60 seconds per year |

Official website: https://date.nager.at/

## 3. External API Endpoint

GET /PublicHolidays/{year}/{countryCode}

Example:

https://date.nager.at/api/v3/PublicHolidays/2027/PH

### Request Parameters

| Parameter | Type | Description |
|---|---|---|
| year | Integer | Requested calendar year |
| countryCode | String | PH for the Philippines |

FleetTrack accepts years from 1900 through 2100
as an application-level validation policy.

Provider coverage for every accepted year is not guaranteed.

## 4. Example API Response

```json
[
    {
        "date": "2027-01-01",
        "localName": "Bagong Taon",
        "name": "New Year's Day",
        "countryCode": "PH",
        "global": true,
        "types": ["Public"]
    }
]
```

This is an illustrative subset of the provider response.

## 5. System Architecture

```mermaid
flowchart TD
    A[Maintenance Page] --> B[Maintenance Route]
    B --> C[Role-Based Authorization]
    C --> D[Holiday Advisory Service]
    D --> E[SQLite Holiday Cache]
    E --> F{Fresh Cache Available?}
    F -->|Yes| G[Return Cached Holidays]
    F -->|No| H{Retry Cooldown Active?}
    H -->|Yes| I[Graceful Fallback]
    H -->|No| J[Nager.Date External API]
    J --> K{Valid Response?}
    K -->|Yes| L[Validate and Normalize]
    L --> M[Save SQLite Cache]
    M --> N[Match Maintenance Dates]
    K -->|No| O[Activate Retry Cooldown]
    O --> I
    I --> N
    G --> N
    N --> P[Render Maintenance Advisory]
```

## 6. Implementation Components

| File | Responsibility |
|---|---|
| services/holiday_api.py | External HTTP requests and response validation |
| services/holiday_cache.py | Persistent SQLite caching |
| services/holiday_advisory.py | Cache coordination, retry protection and schedule matching |
| services/exceptions.py | Custom exception definitions |
| routes/maintenance.py | Authorized maintenance page integration |
| templates/maintenance.html | Advisory interface and individual schedule warnings |
| static/css/style.css | Responsive advisory styling |
| database/schema.sql | Holiday cache database schema |

## 7. Response Validation

FleetTrack validates external API responses before
using or storing holiday information.

Validation includes:

- Valid application-supported year.
- Successful HTTP response.
- JSON content type.
- Valid JSON structure.
- Non-empty holiday collection.
- Valid ISO calendar dates.
- Matching requested year.
- Philippine country code.
- Valid holiday names.
- Valid holiday classification.
- Valid nationwide holiday indicator.

Only nationwide public holidays are included.

Duplicate holiday records are removed, and text values
are normalized before storage.

Invalid responses raise custom exceptions and are not
written to the holiday cache.

## 8. SQLite Cache

Holiday information is stored in the holiday_cache table.

| Column | Purpose |
|---|---|
| country_code | Holiday country |
| holiday_year | Calendar year |
| provider | External data provider |
| holidays_json | Validated holiday collection |
| record_count | Number of stored holidays |
| fetched_at | UTC retrieval timestamp |
| expires_at | UTC expiration timestamp |
| schema_version | Cache structure version |

The primary key consists of country_code and holiday_year.

The cache uses an upsert operation to prevent duplicate
entries for the same country and year.

Cached information expires after 24 hours.

Cache retrieval validates stored JSON, timestamps,
record counts, provider identity and schema version.

## 9. Cache-First Retrieval Strategy

1. Validate the requested year.
2. Retrieve the existing SQLite cache.
3. Return fresh cached information when available.
4. Check the external API retry cooldown.
5. Contact Nager.Date when retrieval is permitted.
6. Validate and normalize the external response.
7. Save valid information to SQLite.
8. Return the holiday information.

When persistent cache storage fails, validated external
information can still be returned to the application.

## 10. Timeout and Failure Handling

The integration handles:

- Connection failures.
- Connection and read timeouts.
- Unsuccessful HTTP responses.
- Invalid content types.
- Malformed JSON.
- Invalid holiday records.
- Invalid or corrupted cached information.
- Cache storage failures.

When external retrieval fails, FleetTrack uses expired
cached information when available.

Expired information is explicitly marked as potentially
outdated.

When no usable information exists, FleetTrack displays
a friendly unavailable message while keeping maintenance
functionality accessible.

## 11. Retry Cooldown

Failed external retrieval activates a 60-second retry
cooldown for the requested holiday year.

The implementation uses Python's monotonic clock and
a threading lock to protect shared cooldown state.

During the cooldown, repeated requests use the available
fallback instead of repeatedly contacting the provider.

Fresh cached information always takes priority.

Successful external retrieval clears the cooldown.

The cooldown is process-local and resets when the
application restarts.

It is not shared across multiple deployment workers and
does not prevent simultaneous requests already in progress.

## 12. Maintenance Advisory Rules

A maintenance schedule is eligible when:

- Its status is Active.
- Its schedule type is date-based.
- Its next due date is valid.
- Its next due date is today or later.
- Its next due date falls within the current or next year.

Mileage-based schedules are excluded.

Each required holiday year is retrieved once per advisory
calculation.

Matching schedules are sorted chronologically, with the
nearest upcoming due date displayed first.

The advisory includes:

- Vehicle name.
- Plate number.
- Maintenance name.
- Original ISO due date.
- Human-readable due date.
- Matching public holidays.
- Holiday data source.
- Stale information indicator.

Holiday advisories do not automatically reschedule,
cancel or complete maintenance activities.

## 13. User Interface

The maintenance page includes a responsive Public Holiday
Advisory panel.

The panel displays:

- Eligible maintenance schedules.
- Detected holiday conflicts.
- Calendar years checked.
- Holiday data availability.
- Affected vehicle information.
- External provider and cache information.

Individual holiday warnings also appear below the
corresponding maintenance due dates.

Identical English and local holiday names are displayed
only once without modifying the original provider data.

The interface supports desktop and mobile layouts.

## 14. Authorization

| User Role | Maintenance Advisory Access |
|---|---|
| Fleet Owner | Allowed |
| Mechanic | Allowed |
| Driver | Denied |
| Unauthenticated Visitor | Redirected to login |

Existing FleetTrack authorization and vehicle access
restrictions are preserved.

Unauthorized users cannot trigger holiday advisory
retrieval through the maintenance route.

## 15. Testing and Verification

The integration has undergone preliminary manual,
mocked and HTTP integration testing.

| Test Category | Result |
|---|---|
| Live API connectivity | Passed |
| Response validation | Passed |
| SQLite cache storage | Passed |
| Cache expiration boundaries | Passed |
| Cache-first retrieval | Passed |
| Corrupted cache handling | Passed |
| Stale cache fallback | Passed |
| Provider outage handling | Passed |
| Retry cooldown boundaries | Passed |
| Provider recovery | Passed |
| Maintenance date matching | Passed |
| Positive holiday conflict testing | Passed |
| Negative holiday conflict testing | Passed |
| Vehicle identification | Passed |
| Chronological sorting | Passed |
| Desktop visual verification | Passed |
| Mobile visual verification | Passed |
| HTTP outage integration | Passed |
| Role-based access verification | Passed |
| Database integrity | Passed |
| Foreign key integrity | Passed |
| Temporary demo record restoration | Passed |

Mocked tests use Python's unittest.mock to simulate
external failures without depending on live API availability.

Permanent automated test files are maintained separately
as part of the project's testing phase.

## 16. Verified Integration Results

During development, FleetTrack successfully retrieved:

- 18 Philippine holiday records for 2026.
- 18 Philippine holiday records for 2027.

The controlled maintenance test identified two holiday
conflicts:

| Vehicle | Test Due Date | Holiday |
|---|---|---|
| DEMO-001 | 2027-01-01 | New Year's Day |
| DEMO-002 | 2027-02-06 | Chinese New Year |

A third demo vehicle with a non-holiday maintenance date
produced no warning.

The original demo schedules were restored after testing.

The HTTP outage integration test passed 14 checks.

The role-based access test passed 12 checks.

## 17. Security and Privacy

Only the requested calendar year and Philippine country
code are sent to the external API.

FleetTrack does not send:

- User credentials.
- Personal user information.
- Vehicle registration details.
- Maintenance records.
- Fuel records.
- Financial information.

External responses are validated before storage.

Holiday data is rendered through Jinja2 templates using
the application's existing HTML escaping behavior.

## 18. Known Limitations

- Holiday information depends on provider availability
  and accuracy.
- Regional holidays are excluded.
- Holiday dates may change following official government
  announcements.
- A public holiday does not guarantee that a maintenance
  service provider is closed.
- Expired cached information may be outdated.
- Retry cooldown state is not shared across processes.
- Concurrent external requests may still occur.
- Connection and read timeouts are not a strict total
  request deadline.
- Maintenance advisories cover only the current and
  following calendar year.
- Live deployment behavior requires separate verification.

Users should confirm official holiday announcements and
service provider availability when necessary.

## 19. Conclusion

The Nager.Date integration extends FleetTrack with
practical maintenance planning assistance.

The implementation combines external HTTP communication,
JSON validation, persistent SQLite caching, custom
exceptions, object-oriented programming, retry protection,
role-based authorization and responsive presentation.

The integration is designed to keep core maintenance
functionality available even when the external provider
experiences an outage.

## Merged release compatibility

The existing maintenance table filters, status sorting, and pagination are retained. The advisory is available as a separate page at `/maintenance/holiday-advisory`; the existing maintenance table and maintenance form UI are unchanged. The existing maintenance form continues to use its original holiday-check endpoint. Legacy `/api/holidays/<year>` and `/api/holidays/check` retain their JSON shapes but now read validated persistent data. The details endpoint `/api/holidays/details/<year>` (also `/api/v2/holidays/details/<year>`) provides freshness and source metadata including a stale-cache fallback. The legacy responses fail closed with HTTP 503 when only stale data is available, because their original response shapes cannot label stale data. The external API tests use mocked provider responses; live connectivity was not verified.
