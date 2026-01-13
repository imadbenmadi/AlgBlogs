# Admin Dashboard - AlgBlogs Intelligence Platform

Next.js 14 admin dashboard for operating the AlgBlogs platform (pipelines, DQ, manual events, moderation).

## Overview

The admin dashboard provides operational control and visibility into the AlgBlogs Intelligence Platform.

## Features (current)

-   Pipeline runs view (API-backed)
-   Manual events management (API-backed)
-   Moderation queue (API-backed)
-   Basic dashboards/pages scaffold

### 1. Pipeline Management

-   **View Pipeline Runs**: List of recent executions with status
-   **Trigger Pipelines**: Manual pipeline execution
-   **Pipeline Metrics**: Success rate, duration, row counts
-   **Logs Viewer**: Access to pipeline logs

### 2. Data Quality Monitoring

-   **DQ Dashboard**: Overview of data quality metrics
-   **Failed Checks**: List of failed validations
-   **DQ Reports**: Detailed validation reports
-   **Trends**: DQ metrics over time

### 3. Manual Events Management

-   **Create Event**: Form to create new manual events
-   **Event List**: CRUD interface for events
-   **Event Calendar**: Visual calendar of scheduled events
-   **Impact Analysis**: See how events affect trends

### 4. Moderation Queue

-   **Flagged Content**: List of content requiring review
-   **Bulk Actions**: Approve/block multiple items
-   **Moderation History**: Past decisions and actions
-   **Toxicity Trends**: Safety metrics over time

### 5. Analytics & Reports

-   **Trends Dashboard**: Real-time trending topics
-   **Emotion Analytics**: Emotion distributions and shifts
-   **Community Health**: Platform health KPIs
-   **Geo Analytics**: Wilaya-level insights
-   **User Engagement**: Engagement metrics

## Tech Stack

### Frontend

-   Next.js 14 (App Router)
-   TypeScript
-   TailwindCSS
-   TanStack Query
-   Axios
-   Recharts

### Backend

-   **API**: FastAPI (already implemented)
-   **Authentication**: JWT tokens
-   **WebSocket**: For real-time updates

## Running Locally

From the repo root (recommended):

```powershell
./run_all.ps1
```

Or standalone:

```bash
cd admin_dashboard
npm install
npm run dev
```

Default URL: http://localhost:3001

## Environment Variables

This repo uses a single env file at the repo root (`../../.env`). The dashboard reads:

-   `NEXT_PUBLIC_API_URL` (e.g. http://localhost:8000)

## Project Structure

```
admin_dashboard/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/     # Reusable components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API services
│   │   ├── store/          # State management
│   │   ├── utils/          # Utilities
│   │   └── App.jsx         # Main app
│   ├── package.json
│   └── vite.config.js
└── backend/
    └── (uses existing API)
```

## API Integration

The dashboard will consume these API endpoints:

```javascript
// Pipeline management
GET / admin / pipelines / runs;
POST / admin / pipelines / run;

// Manual events
GET / admin / events;
POST / admin / events;
PUT / admin / events / { id };
DELETE / admin / events / { id };

// Moderation
GET / admin / moderation / queue;
POST / admin / moderation / { id } / decision;

// Analytics
GET / trends;
GET / analytics / emotion;
GET / analytics / community - health;
```

## Screenshots (Mockups)

### Pipeline Dashboard

```
┌─────────────────────────────────────────────────────┐
│ AlgBlogs Intelligence Platform - Admin              │
├─────────────────────────────────────────────────────┤
│                                                      │
│ Pipeline Status                                      │
│ ┌──────────────┬──────────┬──────────┬──────────┐  │
│ │ daily_batch  │ SUCCESS  │ 2h 15m   │ Run Now  │  │
│ │ enrichment   │ SUCCESS  │ 45m      │ Run Now  │  │
│ │ curated_...  │ RUNNING  │ 15m      │ ...      │  │
│ └──────────────┴──────────┴──────────┴──────────┘  │
│                                                      │
│ Data Quality: All Checks Passed                     │
│ Last Run: 2024-01-15 02:00:00                       │
│                                                      │
└─────────────────────────────────────────────────────┘
```

### Moderation Queue

```
┌─────────────────────────────────────────────────────┐
│ Moderation Queue (12 items)                         │
├─────────────────────────────────────────────────────┤
│                                                      │
│ ┌─────────────────────────────────────────────────┐ │
│ │ Post: "Lorem ipsum dolor sit amet..."          │ │
│ │ Toxicity: 0.85  Hate: 0.72  Violence: 0.45    │ │
│ │ [Approve] [Block] [Escalate]                   │ │
│ └─────────────────────────────────────────────────┘ │
│                                                      │
│ ┌─────────────────────────────────────────────────┐ │
│ │ Comment: "Consectetur adipiscing elit..."      │ │
│ │ Toxicity: 0.78  Hate: 0.65  Violence: 0.52    │ │
│ │ [Approve] [Block] [Escalate]                   │ │
│ └─────────────────────────────────────────────────┘ │
│                                                      │
└─────────────────────────────────────────────────────┘
```

## Development Roadmap

### Phase 1 (Current)

-   [x] API endpoints implemented
-   [x] Data model defined

### Phase 2 (Q2 2024)

-   [ ] Frontend setup and structure
-   [ ] Pipeline management UI
-   [ ] Basic authentication
-   [ ] Real-time status updates

### Phase 3 (Q3 2024)

-   [ ] DQ monitoring dashboard
-   [ ] Manual events CRUD
-   [ ] Moderation queue
-   [ ] Analytics reports

### Phase 4 (Q4 2024)

-   [ ] Advanced visualizations
-   [ ] Role-based access control
-   [ ] Notifications and alerts
-   [ ] Export capabilities

## Notes

The API must be running for pages that fetch data.

## Contributing

Dashboard development will begin in Q2 2024. Stay tuned for updates!

## Contact

For dashboard requirements and feature requests:

-   Email: product@algblogs.com
-   Slack: #admin-dashboard
