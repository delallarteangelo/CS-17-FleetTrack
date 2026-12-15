# FleetTrack REST API

Except the public health probe, REST endpoints require a valid session cookie. Existing write endpoints use Flask-WTF CSRF protection; send a valid CSRF token for POST/PUT/DELETE requests. Fleet owners have full access, drivers are restricted to their assigned vehicles, and mechanics have maintenance-related access. See the existing route permissions for exact checks.

| Method | Endpoint | Purpose |
|---|---|---|
| GET, POST | `/api/vehicles` | List/create vehicles (creation owner-only) |
| GET, PUT, DELETE | `/api/vehicles/<id>` | Vehicle details/update/delete (mutation owner-only) |
| GET, POST | `/api/fuel-logs` | Retrieve or create fuel logs with gas station information (owner/driver) |
| GET, POST | `/api/maintenance` | Maintenance schedules (owner/mechanic) |
| GET | `/api/reports?year=2026&month=12` | Expense summary (owner) |
| GET | `/api/holidays/<year>` | Philippine public holidays (owner/mechanic) |
| GET | `/api/holidays/check?date=2026-12-25` | Date check (owner/mechanic) |
| GET | `/api/pipeline/latest` | Latest finalized execution (owner) |
| GET | `/api/pipeline/results` | Verified analytics (owner) |

Existing APIs retain their original JSON response shapes. Pipeline APIs return `{"success":true,"message":"...","data":{...}}`, or an error envelope with `error.code`. Pipeline API status codes: 401 unauthenticated, 403 forbidden, 404 no finalized execution, 409 latest execution failed (results only), 503 unavailable/invalid persisted data. Responses use `Cache-Control: no-store`.

`/pipeline/run` remains a CSRF-protected owner-only HTML POST route, separate from the new JSON REST endpoint `POST /api/pipeline/run`. It redirects to `/pipeline` after execution. The command `python -m pipeline.run` is also supported.

## Added endpoints

| Method | Endpoint | Access / behavior |
|---|---|---|
| GET | `/api/health` | Public health probe |
| GET | `/api/fuel-logs/<id>` | Owner or driver; driver ownership enforced |
| GET | `/api/maintenance-schedules` | Owner/mechanic; paginated |
| GET | `/api/maintenance-schedules/<id>` | Owner/mechanic |
| GET | `/api/maintenance-records` | Owner/mechanic; paginated |
| GET | `/api/maintenance-records/<id>` | Owner/mechanic |
| GET | `/api/reports/summary` | Owner; verified expense summary |
| GET | `/api/reports/monthly` | Owner; monthly breakdown |
| GET | `/api/reports/vehicles` | Owner; vehicle breakdown |
| GET | `/api/holidays/details/<year>` | Owner/mechanic; persistent cache, freshness, provider metadata |
| POST | `/api/pipeline/run` | Owner; session cookie and CSRF token; JSON execution and analytics |

The additional read endpoints use the structured `{success, message, data}` response. The versioned `/api/v2` prefix exposes the patch's paginated vehicles and fuel list endpoints, plus modern resource details and reports. For example, `GET /api/v2/vehicles?limit=10&offset=0` and `GET /api/v2/fuel-logs?limit=10&offset=0`. Legacy unversioned vehicle and fuel list JSON arrays and existing POST/PUT/DELETE behavior remain unchanged. Drivers can only read their own fuel logs for assigned vehicles.

See [versioned API documentation](api-v2.md) for response examples and filters. To run from Postman, use the existing authenticated Flask session and provide the CSRF token in `X-CSRFToken` for mutations and pipeline execution.

## Gas Station Information

New fuel transactions submitted through `POST /api/fuel-logs` require the `gas_station` field.

### Example Request Body

```json
{
  "vehicle_id": 1,
  "transaction_date": "2026-12-15",
  "odometer_reading": 41961,
  "fuel_liters": 20,
  "price_per_liter": 79.25,
  "gas_station": "Petron - Lingayen"
}
```

### Validation Rules

- Gas station information is required.
- The value must be a string.
- Maximum length is 100 characters.
- Empty and whitespace-only values are rejected.
- Unnecessary whitespace is normalized.
- Invalid gas station input returns HTTP 400.
- Existing authentication, authorization and CSRF requirements remain enforced.

Historical fuel records may contain null gas station values.

## Gas Station Price Comparison

| Method | Endpoint | Authorized Role |
|---|---|---|
| GET | `/api/v2/fuel-stations/comparison` | Fleet Owner |

The endpoint retrieves the latest recorded fuel prices grouped by gas station and fuel type.

Historical records without gas station information are excluded from the comparison.

Prices are based on stored fuel transactions rather than live market prices.

See [Versioned API Documentation](api-v2.md) for the complete response structure, comparison rules and status codes.

## Post-Defense Verification

The gas station enhancement was verified locally on December 15, 2026.

- Legacy API tests: 9 passed.
- Versioned API tests: 29 passed.
- Complete automated test suite: 211 passed.
- Failed automated tests: 0.

Production deployment verification remains pending.