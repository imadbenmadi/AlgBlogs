There isn’t “one platform database” yet — the platform is **split by design**:

- **Auth / registered users (login accounts)** are stored **locally on this PC** in SQLite:
  - DB file: algblogs.db
  - Controlled by env var `ALGBLOGS_DB_PATH` (defaults to that file) in main.py
  - Tables include `users` and `admin_logins` in main.py

- **Feed / posts / comments / engagement for the “data platform”** are stored as **raw JSONL in S3** (or locally in local_seed when S3 isn’t available):
  - The API writes incoming content/events to `raw/...` via `_write_raw_jsonl()` in main.py
  - Your seed endpoint writes bulk data to `raw/users`, `raw/posts`, `raw/comments`, `raw/engagement_events` (S3 when available, else local_seed)

- **“Curated” and “staged” tables** (what the real feed/trends should read) live in **Databricks Unity Catalog** (Iceberg tables backed by S3):
  - API reads them via Databricks SQL when `ALGBLOGS_DATA_BACKEND=databricks`
  - If those tables don’t exist yet, the API falls back to staged/raw (including S3 raw) as implemented in data_backend.py

How to *see* the data right now:

- **Registered users DB (local)**:
  - Open algblogs.db with “DB Browser for SQLite”, or run:
    - `python -c "import sqlite3; c=sqlite3.connect(r'api/algblogs.db'); c.row_factory=sqlite3.Row; print([dict(r) for r in c.execute('select id,email,phone,username,wilaya_id,created_at from users order by created_at desc limit 20')])"`

- **Raw platform data on this PC (if S3 disabled)**:
  - Check: `dir .\\local_seed\\raw\\posts\\` (and `users`, `comments`, `engagement_events`)

- **Raw platform data in S3 (if S3 enabled)**:
  - It’s in bucket `algblogs-lakehouse-prod` under `raw/...` (same prefixes as above)
  - Your `/health` already shows `s3_available: true`, so you’re currently writing to S3.

If you want, I can add a simple admin endpoint like `GET /admin/db/info` that returns (non-secret) info: `ALGBLOGS_DB_PATH`, whether S3 is enabled, and which backend is active (`databricks` vs local_seed).