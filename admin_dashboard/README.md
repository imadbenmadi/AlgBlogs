# Admin Dashboard - AlgBlogs Intelligence Platform

*Note: This is a placeholder structure for the admin dashboard web application, planned for Phase 2.*

## Overview

The admin dashboard provides operational control and visibility into the AlgBlogs Intelligence Platform.

## Planned Features

### 1. Pipeline Management
- **View Pipeline Runs**: List of recent executions with status
- **Trigger Pipelines**: Manual pipeline execution
- **Pipeline Metrics**: Success rate, duration, row counts
- **Logs Viewer**: Access to pipeline logs

### 2. Data Quality Monitoring
- **DQ Dashboard**: Overview of data quality metrics
- **Failed Checks**: List of failed validations
- **DQ Reports**: Detailed validation reports
- **Trends**: DQ metrics over time

### 3. Manual Events Management
- **Create Event**: Form to create new manual events
- **Event List**: CRUD interface for events
- **Event Calendar**: Visual calendar of scheduled events
- **Impact Analysis**: See how events affect trends

### 4. Moderation Queue
- **Flagged Content**: List of content requiring review
- **Bulk Actions**: Approve/block multiple items
- **Moderation History**: Past decisions and actions
- **Toxicity Trends**: Safety metrics over time

### 5. Analytics & Reports
- **Trends Dashboard**: Real-time trending topics
- **Emotion Analytics**: Emotion distributions and shifts
- **Community Health**: Platform health KPIs
- **Geo Analytics**: Wilaya-level insights
- **User Engagement**: Engagement metrics

## Technology Stack (Planned)

### Frontend
- **Framework**: React 18 or Vue 3
- **UI Library**: Material-UI or Ant Design
- **Charts**: Recharts or Chart.js
- **State Management**: Redux or Zustand
- **API Client**: Axios

### Backend
- **API**: FastAPI (already implemented)
- **Authentication**: JWT tokens
- **WebSocket**: For real-time updates

## Project Structure (Planned)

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
GET /admin/pipelines/runs
POST /admin/pipelines/run

// Manual events
GET /admin/events
POST /admin/events
PUT /admin/events/{id}
DELETE /admin/events/{id}

// Moderation
GET /admin/moderation/queue
POST /admin/moderation/{id}/decision

// Analytics
GET /trends
GET /analytics/emotion
GET /analytics/community-health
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
│ Data Quality: ✅ All Checks Passed                  │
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
- [x] API endpoints implemented
- [x] Data model defined

### Phase 2 (Q2 2024)
- [ ] Frontend setup and structure
- [ ] Pipeline management UI
- [ ] Basic authentication
- [ ] Real-time status updates

### Phase 3 (Q3 2024)
- [ ] DQ monitoring dashboard
- [ ] Manual events CRUD
- [ ] Moderation queue
- [ ] Analytics reports

### Phase 4 (Q4 2024)
- [ ] Advanced visualizations
- [ ] Role-based access control
- [ ] Notifications and alerts
- [ ] Export capabilities

## Getting Started (Future)

```bash
# Install dependencies
cd admin_dashboard/frontend
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

## Contributing

Dashboard development will begin in Q2 2024. Stay tuned for updates!

## Contact

For dashboard requirements and feature requests:
- Email: product@algblogs.com
- Slack: #admin-dashboard
