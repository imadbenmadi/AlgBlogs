# AlgBlogs Intelligence API

FastAPI-based REST API for accessing AlgBlogs data products and managing platform operations.

## Features

-   **User Feed**: Personalized content feed based on trends and preferences
-   **Trends**: Real-time trending topics with event and organic classification
-   **Admin Operations**: Pipeline management and monitoring
-   **Manual Events**: Create and manage events for trend detection
-   **Moderation**: Content moderation queue and enforcement

## Installation

```bash
pip install -r requirements.txt
```

## Running Locally

```bash
# Development server with auto-reload
cd api
uvicorn main:app --reload --port 8000

# Production server
cd api
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## API Documentation

Once running, access interactive API docs at:

-   Swagger UI: http://localhost:8000/docs
-   ReDoc: http://localhost:8000/redoc

## Endpoints

### Public Endpoints

#### GET /feed

Get personalized user feed

**Parameters:**

-   `user_id` (required): User identifier
-   `wilaya_id` (optional): Filter by wilaya
-   `limit` (default: 20, max: 100): Number of items
-   `offset` (default: 0): Pagination offset

**Response:**

```json
[
    {
        "post_id": "abc123",
        "title": "Post title",
        "body": "Post preview...",
        "created_at": "2024-01-15T10:30:00",
        "wilaya_name": "Algiers",
        "score": 85.5,
        "reason_codes": ["trending", "fresh"]
    }
]
```

#### GET /trends

Get trending topics

**Parameters:**

-   `wilaya_id` (optional): Filter by wilaya
-   `trend_type` (optional): "event" or "organic"
-   `limit` (default: 20, max: 100): Number of items

**Response:**

```json
[
    {
        "topic_id": "football",
        "trend_score": 92.5,
        "trend_type": "event",
        "post_count": 245,
        "engagement_count": 1850,
        "unique_users": 180,
        "wilaya_name": "Algiers"
    }
]
```

### Admin Endpoints

#### GET /admin/pipelines/runs

Get pipeline execution history

**Parameters:**

-   `pipeline_name` (optional): Filter by pipeline
-   `status` (optional): Filter by status
-   `limit` (default: 50, max: 200): Number of items

**Response:**

```json
[
    {
        "run_id": "uuid-here",
        "pipeline_name": "posts_raw_to_staged",
        "start_time": "2024-01-15T02:00:00",
        "end_time": "2024-01-15T02:15:30",
        "status": "success",
        "rows_in": 5000,
        "rows_out": 4950,
        "dq_passed": true
    }
]
```

#### POST /admin/pipelines/run

Trigger a pipeline execution

**Parameters:**

-   `pipeline_name` (required): Pipeline to run
-   `execution_date` (optional): Date in YYYY-MM-DD format

**Response:**

```json
{
    "run_id": "uuid-here",
    "pipeline_name": "daily_batch_pipeline",
    "execution_date": "2024-01-15",
    "status": "triggered",
    "message": "Pipeline execution initiated"
}
```

#### POST /admin/events

Create a manual event

**Request Body:**

```json
{
    "event_type": "football",
    "title": "Algeria vs Tunisia Match",
    "start_time": "2024-01-20T19:00:00",
    "end_time": "2024-01-20T21:00:00",
    "wilaya_id": null,
    "keywords": ["algeria", "tunisia", "match", "football"],
    "priority": 5,
    "created_by": "admin_user_id"
}
```

**Response:**

```json
{
    "event_id": "uuid-here",
    "status": "created",
    "message": "Manual event created successfully"
}
```

#### GET /admin/moderation/queue

Get moderation queue

**Parameters:**

-   `decision` (optional): Filter by decision type
-   `limit` (default: 50, max: 200): Number of items

**Response:**

```json
[
    {
        "content_type": "post",
        "content_id": "post123",
        "toxicity_score": 0.85,
        "hate_score": 0.72,
        "violence_score": 0.45,
        "decision": "flagged",
        "created_at": "2024-01-15T10:30:00"
    }
]
```

## Authentication

Authentication should be implemented using:

-   JWT tokens for user endpoints
-   API keys for admin endpoints
-   OAuth2 for third-party integrations

## Deployment

### Docker

```bash
docker build -t algblogs-api .
docker run -p 8000:8000 algblogs-api
```

### Kubernetes

```bash
kubectl apply -f k8s/deployment.yaml
```

## Configuration

Environment variables:

-   `S3_WAREHOUSE_PATH`: S3 lakehouse location
-   `GLUE_DATABASE`: Glue database name
-   `SPARK_MASTER`: Spark master URL
-   `LOG_LEVEL`: Logging level (default: INFO)

## Monitoring

-   Health check: `GET /`
-   Metrics: Prometheus endpoint at `/metrics`
-   Logs: Structured JSON logging

## Testing

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=api tests/
```
