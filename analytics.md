
- **Trend analytics (event + organic): implemented**
  - Spark curated job: trends.py (writes `curated.topic_trends_daily`)
  - API endpoint: main.py (`GET /trends`, pulls from `DATA_BACKEND.get_trends(...)` and overlays active manual events)
  - Admin UI page: page.tsx
  - User UI pages: page.tsx and page.tsx

- **Emotion analytics (“AI part”): implemented in the lakehouse layer, not exposed in UI/API yet**
  - “AI” model is real: HuggingFace transformer `j-hartmann/emotion-english-distilroberta-base` in emotion_classification.py
  - Curated daily aggregation: emotion.py (writes `curated.topic_emotion_daily`)
  - What’s missing today: there is **no** API like `GET /emotion` / `GET /community-health`, and no admin/user pages for emotion dashboards (only trends + moderation are wired).

- **Geo-aware relevance (wilaya): partially implemented**
  - Trends pipeline groups by `wilaya_id` / `wilaya_name` (see trends.py)
  - Feed endpoint accepts `wilaya_id` and uses manual-event boost logic with wilaya matching in main.py and main.py
  - Curated feed job currently uses a placeholder `geo_weight = 1.0` (so “geo personalization” in the scoring is not fully done yet) in feed.py

- **Content safety detection + enforcement: partially implemented**
  - Admin “moderation queue” is real (report-based), with endpoints in main.py and admin UI in page.tsx
  - The “AI moderation” pipeline exists but is explicitly a placeholder heuristic right now (`heuristic_v1`) in moderation.py

- **Community health KPIs: implemented as a pipeline, not exposed in UI/API yet**
  - Curated KPI job: community_health.py (writes `curated.community_health_daily`)
  - Missing today: API endpoints + dashboard pages to view it.

If you want, I can wire the missing “analytics delivery” part end-to-end: add API endpoints for `topic_emotion_daily` + `community_health_daily` (with local fallback), then add admin pages (charts/tables) to satisfy the professor checklist visibly.