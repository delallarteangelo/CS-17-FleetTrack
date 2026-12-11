# FleetTrack
Vehicle Fuel and Maintenance Management System — Final daw (3) baseline + selective FleetTrack(5) backend patch.

## Local setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Replace the `SECRET_KEY` placeholder in `.env` with the generated value (or use your existing local `.env`). Then:

```powershell
python app.py
```

Open http://127.0.0.1:5000. The included active SQLite database retains the records and accounts from FleetTrack Final daw (3); use your existing credentials. Do not run the seed script unless you intend to change the dataset. The source `.env` and Windows virtual environment are intentionally excluded.

## Pipeline

Sign in as a fleet owner and open http://127.0.0.1:5000/pipeline. Run a fresh snapshot using **Run Pipeline**, or from another terminal with the virtual environment active:

```powershell
python -m pipeline.run
python -m unittest discover -s tests -v
```

The **System Information** sidebar section includes Data Pipeline (`/pipeline`, fleet owner only), AI Comparison (`/compare`), and System Architecture (`/architecture/expanded`). The original architecture (`/architecture`), full diagram (`/architecture/diagram`), old dashboard/maintenance comparison (`/compare/legacy`), fuel comparison alias (`/compare/fuel`), and holiday advisory (`/maintenance/holiday-advisory`, owner or mechanic) remain accessible by direct URL.

- `GET /api/pipeline/latest` — latest finalized execution and six stage statuses
- `GET /api/pipeline/results` — verified analytics, or 409 if latest execution failed
- `POST /pipeline/run` — owner-only browser form with CSRF token
- `POST /api/pipeline/run` — owner-only JSON execution with CSRF token

See `docs/pipeline.md` for the six-stage design and Mermaid diagram, `docs/api.md` for endpoint details, and `docs/final-patch-notes.md` for the current merge decisions and validation results.

## Final patch highlights

- Preserved user search, role dropdown, 10-row pagination, maintenance status sorting, group expansion and pagination, role permissions, account management, fleet CRUD, reports and all baseline operational data.
- New structured/paginated read APIs at `/api/v2`; legacy `/api` remains compatible. New read-only report, maintenance and health routes are also available under `/api`.
- Persistent Philippine holiday cache with status and stale fallback; the new advisory page is separate from the unchanged maintenance table.
- Upgraded Decimal-based pipeline aggregation and expanded automated tests.
- Added the donor System Information sidebar section and donor fuel-logging AI comparison at `/compare`, including desktop/mobile evidence, ten criteria and thirteen comparison scenarios. The previous comparison is preserved at `/compare/legacy`; the original architecture at `/architecture`. All other existing frontend files and operational functionality are unchanged. The AI baseline code is archived as isolated comparison evidence in `ai-slop/`, not loaded by the production Flask application.

Verification: 188 automated tests passed; all frontend files other than the requested sidebar and comparison changes are byte-identical to the previous merged version; the retained pipeline snapshot processed 141 records with zero rejections and verified combined expenses of PHP 406,857.45. See [sidebar and comparison update](docs/sidebar-comparison-update.md), [historical merge notes](docs/final-patch-notes.md), [test output](docs/test-results.txt), and [pipeline execution](docs/final-pipeline-run.txt).

The included database is intended for the local classroom demo. Do not push the database, `.env`, or `.venv` to GitHub. Preserve your own local `.env` when upgrading an existing installation.
