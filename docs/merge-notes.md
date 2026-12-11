# Merge and verification notes

## Source decisions

- FleetTrack (5).zip is the application base: its database, holiday API, existing REST contracts, authorization rules, comparison screenshots, templates and original tests are retained.
- FleetTrackminmin.zip contributes the six-stage pipeline, run monitor, persistence schema, owner monitoring page, API refresh logic and Mermaid pipeline documentation.
- The databases contain divergent records. The active database is FleetTrack (5)'s database; no donor user, vehicle, transaction or historical pipeline records were mixed in. The original donor ZIP remains unchanged. All rows in all seven original tables were compared and found identical before and after the merge.
- The pipeline and reports share the existing expense abstraction instead of duplicating competing expense models. Pipeline analytics preserve recorded monetary amounts and use Decimal aggregation; Serve now validates grouped totals and counts.
- The architecture, comparison and pipeline pages are direct-access only; `/pipeline` requires a fleet owner. A new CSRF-protected Run Pipeline action and the existing CLI runner generate fresh snapshots. REST API endpoints retain their original contracts, with separate pipeline response envelopes.
- The archive excludes the old `.env` secret, Windows virtual environments, caches, duplicate donor databases and stale donor JSON. Configure the local `.env` according to README.md. The included JSON outputs are from the merged dataset.

## Preserved database rows

| Table | Rows |
|---|---:|
| `users` | 41 |
| `vehicles` | 20 |
| `fuel_logs` | 100 |
| `maintenance_schedules` | 41 |
| `maintenance_records` | 41 |
| `vehicle_assignments` | 20 |
| `audit_logs` | 74 |

## Verified execution

Run ID: `e9ba9c8b2789443cbd7892f413d33d49`

| Metric | Result |
|---|---:|
| Successful stages | 6/6 |
| Rejected records | 0 |
| Fuel transactions | 100 |
| Completed maintenance records | 41 |
| Total processed | 141 |
| Fuel expense | PHP 279,173.17 |
| Maintenance expense | PHP 127,684.28 |
| Combined expense | PHP 406,857.45 |
| Recorded fuel liters | 4,672.02 |
| Totals verified | True |
| Database integrity | ok |
| Foreign key violations | 0 |

The pipeline produced one finalized run, six stage logs and one analytics row. It also wrote the latest execution and results JSON and a historical report.

## Automated testing

30/30 passing (22 original tests + 8 pipeline regression tests). Flask test client verifies the owner-only monitoring page, API JSON contracts, CSRF, execution, failure recovery, input rejection, empty datasets, persisted history, and tampered result rejection. JavaScript syntax check passed. The local Chromium browser rejected navigation with ERR_BLOCKED_BY_ADMINISTRATOR, so full browser rendering and interactive refresh could not be verified. Live holiday requests, production deployment, Git history, dependency installation in a fresh Windows environment, and concurrent or interrupted runs were not verified. The existing holiday tests use mocks.
