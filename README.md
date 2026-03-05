# vest_example — Portfolio Reconciliation Service

Small Flask service that ingests trade and position files, exposes reconciliation and compliance endpoints, and uses a simple DI container with repository classes.

Overview
- Ingests three formats: user CSV trades (comma), custodial pipe-delimited trades, and bank YAML positions.
- Stores trade-derived rows in `trades` (`Position` model) and bank-sent positions in `positions` (`BankPosition` model).
- Provides endpoints to list aggregated positions, run a concentration compliance check ( breach if any symbol >20% of account market value), and reconcile trades vs. bank positions.

Endpoints
- POST /ingest — multipart upload form field `file`; server auto-detects format and ingests.
- GET /positions?account=ACC001&date=YYYY-MM-DD — aggregated trade-derived positions for date (required `date`).
  By default the service returns a *cumulative* balance (all trades up through the
  given date) so that ingesting older files later doesn’t break the running
  position.  Pass `cumulative=0` to get only trades exactly on the date.
- GET /compliance/concentration?date=YYYY-MM-DD — returns any concentration breaches for that date.
- GET /reconciliation?date=YYYY-MM-DD — compares aggregated trades to bank positions for that date.
  The reconciliation endpoint now always looks up the *latest* bank snapshot on or
  before the requested date, again making the service tolerant of out‑of‑order
  ingestion of position files.

Architecture / DI
- A minimal DI container is created in `bootstrap.create_container()` and registered via `bootstrap.setup_app(app)`.
- Repositories (in `repositories/`) encapsulate all SQLAlchemy access:
  - `PositionRepository` — read methods for trade-derived positions.
  - `BankPositionRepository` — read methods for bank positions.
  - `IngestRepository` — parses streams and persists trade/bank rows.
- Controllers (Flask blueprints in `controllers/`) receive repository instances from the container instead of using SQLAlchemy directly.

Running locally
1. Create and activate a virtualenv (optional but recommended).
2. Install dependencies (example):

```powershell
python -m pip install flask sqlalchemy pyyaml pytest
```

3. Set a database URL (optional). By default the app uses an SQLite file if `DATABASE_URL` is set to `sqlite:///...`.

Windows (PowerShell):
```powershell
$env:DATABASE_URL='sqlite:///my.db'
$env:FLASK_APP='vest_example.app'
flask run
```

Tests
- Tests are in `vest_example/tests/test_ingest_and_recon.py`. Run with:

```powershell
pytest -q
```

Sample data
- Sample files are in `vest_example/sample_data/` and used by the tests.

Notes
- The previous `ingest_file` function is now encapsulated by `IngestRepository` and the controllers use the repository instances from DI (`ingest_repo`, `position_repo`, `bankposition_repo`).
- If you want further separation (e.g., separate write/read repositories or richer transaction handling), I can refactor repositories accordingly.
