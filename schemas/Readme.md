

- schemas is the source of truth for the *data layer*: what columns exist in staged/curated tables, Spark types (when running pipelines), and shared constants like the wilaya mapping. That’s used by pipelines and also by the API backend when it reads tables.
- The API Pydantic models are the source of truth for the *API contract*: what requests/response shapes are exposed to the UI, validation rules, and what goes into OpenAPI/Swagger. Those shouldn’t be Spark schemas.

Are the APIs using schemas today?
- Yes. Example: main.py imports `ALGERIA_WILAYAS` from `schemas.staged.posts_clean_schema`.
- Yes. The data backend reads table columns using schema-driven column lists (e.g., `POSTS_CLEAN_COLUMNS`) to build safe SELECTs and keep API fields aligned with the table shape (when running in Databricks mode / staged fallback).

Are the APIs “connecting the project together”?
- Yes. The API is the bridge between:
  - UI (Users UI + Admin dashboard) ↔ HTTP endpoints
  - Data backend ↔ Databricks SQL (Unity Catalog Iceberg) and/or S3 raw fallback
  - Auth/users ↔ SQLite user store

So the right mental model is:
- schemas = pipeline/storage schema (what’s in the lakehouse)
- models.py = API schema (what the frontend sends/receives)

If you want, I can make this even clearer by adding a short README note in `schemas/README.md` (or PROJECT_GUIDE.md) describing this separation, and also enforce that API response fields always come from schema column lists (so drift can’t happen).