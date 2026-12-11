> Historical merge report for FleetTrack_Baseline_UI_Preserved.zip, before the requested sidebar and comparison update. See `sidebar-comparison-update.md` for the latest changes and verification.

# UI-preserving merge: Final daw (3) + FleetTrack(5)

## Baseline and scope

FleetTrack Final daw (3).zip is the source of truth for behavior, navigation, UI and operational data. FleetTrack(5).zip is the patch donor. Both extracted source trees matched the source versions used in the preceding merge; the compatible backend integration was reused, then every baseline UI file was restored directly from the current baseline archive. No existing template, CSS, JavaScript, image or original architecture HTML file was overwritten by a different donor version. All 29 original UI files were compared byte-for-byte. SHA-256 checksums are listed in `baseline-ui-sha256.txt`.

## What was integrated

- Structured and paginated `/api/v2` reads, additive unversioned API endpoints, owner-only JSON pipeline execution, validated persistent holiday cache and provider retry/fallback handling.
- Decimal-based object-oriented pipeline aggregation, acquisition error handling, and compatibility with the original six-stage pipeline, Run Pipeline button, CLI, SQLite execution history and JSON exports.
- Original `/architecture`, `/compare`, and `/pipeline` routes and pages remain intact. Expanded architecture and new fuel comparison are available separately at `/architecture/expanded`, `/architecture/diagram`, and `/compare/fuel`.
- The new `/maintenance/holiday-advisory` page uses a separate stylesheet and does not modify the maintenance table or maintenance form. Existing holiday-check UI uses the compatible cached backend. The new technical pages are direct-access only; the original sidebar is unchanged.
- Existing owner/driver/mechanic workflows, vehicle assignment and status transitions, fuel validation, maintenance service prerequisites, role filtering/search and 10-user pagination, maintenance status sorting and vehicle-group pagination are preserved. Legacy API response shapes and CRUD operations remain compatible; driver fuel-list access is limited to their own entries for assigned vehicles, consistent with the existing website permissions.
- Donor changes that removed filtering, maintenance preconditions, UI controls or persisted-results integrity checks were deliberately not applied. No donor operational database, obsolete backup database, or donor seed script was imported.

## Verification

- 183 passing automated tests (38 baseline, 139 donor, 6 integration). The integration tests explicitly verify separate technical pages and absence of the added advisory panel on the original maintenance table.
- All 29 baseline UI files are byte-identical. Python compile and JavaScript syntax checks passed.
- Fresh pipeline execution: 141 expense records (100 fuel and 41 maintenance), 0 rejected, all 6 stages successful, PHP 279,173.17 fuel, PHP 127,684.28 maintenance, PHP 406,857.45 combined, totals verified.
- Baseline operational tables compared row-for-row: 41 users, 20 vehicles, 100 fuel logs, 41 maintenance schedules, 41 completed maintenance records, 20 vehicle assignments, 74 audit logs. All match. Original pipeline history is preserved with a new successful execution appended; the new holiday cache table is initially empty. SQLite integrity is OK and foreign key check reports zero violations.
- Tests ran in Linux with Python dependencies extracted from the supplied archive and installed system scientific packages. Fresh Windows dependency installation, live external API access, interactive browser visual testing, and live deployment were not verified. Holiday tests used mocked provider responses. UI source equality is stronger than visual inspection for detecting unintended source changes, but does not establish browser rendering under every environment.

## Packaging

Original uploads were not modified. The ZIP contains the complete merged project with its local demo database. Secret `.env`, Windows `.venv`, Git metadata, donor database backups, and generated Python caches are excluded. Retain your existing `.env`, or create one from `.env.example` with a new secret. Do not run the seed script if you want to keep the baseline records. Do not publish the database or secrets to GitHub. Historical donor documentation and comparison evidence describe the donor snapshot and should not be treated as new visual or deployment verification.
