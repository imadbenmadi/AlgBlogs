# AlgBlogs Platform — Features (full list)

AlgBlogs is an end-to-end **data + product** platform:

- A **user-facing website** that shows a feed and trends
- An **admin dashboard** to operate the platform (pipelines, moderation, events)
- A **FastAPI backend** that exposes product + admin APIs
- A **data platform** that runs pipelines (RAW → STAGED → CURATED) and produces data products
- DevOps tooling for **local run**, **cloud deployment**, and **CI/CD**

---

## 1) User experience (Users UI)

The user website in `users_ui/` provides:

- **Personalized feed**: ranked content feed (trends + freshness + geo relevance + safety)
- **Trends discovery**: trending topics across Algeria’s 58 wilayas
- **Authentication flows** (UI side): login/register/profile pages and JWT-based sessions (where enabled)
- **Engagement tracking**: views/upvotes/comments/shares (where enabled)
- **Wilaya-aware UX**: geo filtering and wilaya context
- **Modern UI**: responsive Tailwind-based design, SEO-friendly pages, Open Graph meta

---

## 2) Admin experience (Admin dashboard)

The admin dashboard in `admin_dashboard/` focuses on operations:

### 2.1 Pipeline operations

- **View pipeline runs**: history + status + basic metrics
- **Trigger pipelines**: manual run of selected pipelines
- **Logs visibility**: ability to inspect pipeline outcomes and logs (via API/infra integrations)

### 2.2 Data quality monitoring

- **DQ overview**: high-level data quality summary
- **Failed checks list**: inspect which validations failed
- **Reports**: access to DQ report artifacts produced by pipelines

### 2.3 Manual events (trend steering)

- **Create manual events**: define time range, keywords, priority
- **Manage events**: list/update/delete events
- **Impact awareness**: event-driven trends vs organic trends

### 2.4 Moderation operations

- **Moderation queue**: flagged items that need review
- **Bulk actions**: approve/block in batches
- **History + metrics**: audit trail of moderation decisions

### 2.5 Analytics dashboards (operational)

- **Community health KPIs**: engagement and platform health
- **Emotion analytics**: distribution + narrative shifts
- **Geo analytics**: wilaya-level breakdowns

---

## 3) Backend API (FastAPI)

The backend in `api/` exposes product + admin functionality.

### 3.1 Public/product endpoints

- **Feed API**: returns ranked feed candidates for a user segment
- **Trends API**: trending topics (event-based and organic)
- **Post/detail + engagement endpoints** (where implemented): view tracking and interaction events
- **OpenAPI docs**: Swagger UI at `/docs`, OpenAPI spec at `/openapi.json`

### 3.2 Admin endpoints

- **Pipeline run history** and metadata
- **Trigger pipelines** (integration with orchestrator)
- **Manual events CRUD**
- **Moderation queue**

### 3.3 Authentication & user management (platform auth store)

The API supports an auth/user data store with two modes:

- **SQLite mode (default)**: simplest local operation
- **MongoDB mode (upgrade)**: NoSQL user/auth store controlled by env vars

When Mongo mode is enabled, the API stores and queries:

- users (id/email/phone/username/password hash/etc.)
- bans (ban/unban)
- admin login audit events

### 3.4 Operational / platform safety

- **CORS configuration** for browser clients
- **Production safety checks** (requires JWT/admin secrets in production mode)

---

## 4) Data platform features (pipelines + products)

The platform implements a medallion architecture:

- **RAW (Bronze)**: immutable landing of source data
- **STAGED (Silver)**: cleaned + standardized + validated tables
- **CURATED (Gold)**: business-ready data products

### 4.1 Data products

Typical curated outputs include:

- **topic_trends_daily**: organic + event trend scoring
- **topic_emotion_daily**: daily emotion aggregates
- **feed_candidates_daily**: candidates used by the feed ranking
- **moderation_flags**: safety/moderation signals
- **community_health_daily**: KPIs for platform health

### 4.2 Processing & orchestration

- **Spark processing on Databricks** for batch transformations and enrichment
- **Airflow DAGs** to orchestrate multi-step pipelines (scheduled + manual backfills)
- **Metadata & run tracking**: pipeline run metrics captured for operational visibility

### 4.3 Enrichment / ML (where enabled)

- **Emotion classification** and narrative tracking
- **Topic normalization** / tagging
- **Moderation scoring** (toxicity-related signals)

---

## 5) Data quality, lineage, and governance

- **Data quality suites** (reference artifacts) under `data_quality/expectations/`
- **DQ checks during pipelines** (Spark-based validation patterns)
- **Data lineage and documentation** in `docs/` (architecture, lineage, security, runbook, costs)

---

## 6) DevOps / platform operations

### 6.1 Local developer experience

- One-command local launcher scripts (`run_all.ps1`, `stop_all.ps1`, `smoke_test.ps1`)
- Docker-based local run option including MongoDB (see `docker-compose.local.yml`)

### 6.2 Infrastructure as Code (IaC)

- Terraform stacks under `infrastructure/`
- Data platform infra (AWS + Databricks + Airflow)
- App VM deployment stack (EC2 + ECR + SSM) under `infrastructure/terraform_app/`

### 6.3 CI/CD

- CI workflow builds the API and the Users UI, and runs an OpenAPI sweep test
- Deploy workflow (AWS) applies Terraform, builds/pushes Docker images to ECR, and triggers a restart via SSM

---

## 7) Where to look in the repo

- Platform overview: `README.md`
- API: `api/README.md`, `api/main.py`
- Users UI: `users_ui/README.md`
- Admin dashboard: `admin_dashboard/README.md`
- Architecture + ops docs: `docs/`
- Pipelines: `pipelines/`
- Schemas: `schemas/`
- Infrastructure: `infrastructure/`
- Local run: `run_all.ps1`, `docker-compose.local.yml`
