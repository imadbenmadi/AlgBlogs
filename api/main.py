"""
AlgBlogs Intelligence Platform API
FastAPI-based REST API for data products and admin operations
"""
from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date
import uvicorn

app = FastAPI(
    title="AlgBlogs Intelligence API",
    description="API for AlgBlogs data products and admin operations",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class FeedRequest(BaseModel):
    user_id: str
    wilaya_id: Optional[int] = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

class FeedResponse(BaseModel):
    post_id: str
    title: str
    body: str
    created_at: datetime
    wilaya_name: str
    score: float
    reason_codes: List[str]

class TrendResponse(BaseModel):
    topic_id: str
    trend_score: float
    trend_type: str
    post_count: int
    engagement_count: int
    unique_users: int
    wilaya_name: Optional[str]

class PipelineRunResponse(BaseModel):
    run_id: str
    pipeline_name: str
    start_time: datetime
    end_time: Optional[datetime]
    status: str
    rows_in: Optional[int]
    rows_out: Optional[int]
    dq_passed: Optional[bool]

class ManualEventRequest(BaseModel):
    event_type: str
    title: str
    start_time: datetime
    end_time: Optional[datetime]
    wilaya_id: Optional[int]
    keywords: List[str]
    priority: int = Field(ge=1, le=5)
    created_by: str

class ModerationItem(BaseModel):
    content_type: str
    content_id: str
    toxicity_score: float
    hate_score: float
    violence_score: float
    decision: str
    created_at: datetime

# Database connection helper
def get_spark_session():
    """Get Spark session for querying data"""
    from pyspark.sql import SparkSession
    
    return SparkSession.builder \
        .appName("AlgBlogs API") \
        .config("spark.sql.catalog.algblogs_catalog", "org.apache.iceberg.spark.SparkCatalog") \
        .config("spark.sql.catalog.algblogs_catalog.type", "glue") \
        .getOrCreate()

@app.get("/")
async def root():
    """API health check"""
    return {
        "service": "AlgBlogs Intelligence API",
        "status": "healthy",
        "version": "1.0.0"
    }

@app.get("/feed", response_model=List[FeedResponse])
async def get_user_feed(
    user_id: str = Query(..., description="User ID"),
    wilaya_id: Optional[int] = Query(None, description="Wilaya ID for filtering"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    """
    Get personalized user feed
    
    Returns ranked feed candidates based on user preferences,
    trends, and content quality.
    """
    try:
        spark = get_spark_session()
        
        # Get today's feed candidates
        today = date.today().strftime("%Y-%m-%d")
        
        # Determine user segment
        if wilaya_id:
            segment_id = f"{wilaya_id}:all"
        else:
            # Default segment (could be personalized)
            segment_id = "16:all"  # Algiers default
        
        # Query feed candidates
        query = f"""
        SELECT fc.post_id, fc.base_score as score, fc.reason_codes,
               p.title, p.body, p.created_at, p.wilaya_name
        FROM algblogs_catalog.curated.feed_candidates_daily fc
        JOIN algblogs_catalog.enriched.posts_enriched p
          ON fc.post_id = p.post_id AND fc.date = p.date
        WHERE fc.date = '{today}'
          AND fc.segment_id = '{segment_id}'
        ORDER BY fc.rank
        LIMIT {limit} OFFSET {offset}
        """
        
        df = spark.sql(query)
        results = df.collect()
        
        return [
            FeedResponse(
                post_id=row.post_id,
                title=row.title,
                body=row.body[:200],  # Truncate for preview
                created_at=row.created_at,
                wilaya_name=row.wilaya_name,
                score=row.score,
                reason_codes=[r for r in row.reason_codes if r is not None]
            )
            for row in results
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch feed: {str(e)}")

@app.get("/trends", response_model=List[TrendResponse])
async def get_trends(
    wilaya_id: Optional[int] = Query(None, description="Filter by wilaya"),
    trend_type: Optional[str] = Query(None, description="Filter by type (event/organic)"),
    limit: int = Query(20, ge=1, le=100)
):
    """
    Get trending topics
    
    Returns current trending topics with scores and metadata.
    """
    try:
        spark = get_spark_session()
        
        today = date.today().strftime("%Y-%m-%d")
        
        # Build query with filters
        where_clauses = [f"date = '{today}'"]
        if wilaya_id:
            where_clauses.append(f"wilaya_id = {wilaya_id}")
        if trend_type:
            where_clauses.append(f"trend_type = '{trend_type}'")
        
        where_clause = " AND ".join(where_clauses)
        
        query = f"""
        SELECT topic_id, trend_score, trend_type, post_count,
               engagement_count, unique_users, wilaya_name
        FROM algblogs_catalog.curated.topic_trends_daily
        WHERE {where_clause}
        ORDER BY trend_score DESC
        LIMIT {limit}
        """
        
        df = spark.sql(query)
        results = df.collect()
        
        return [
            TrendResponse(
                topic_id=row.topic_id,
                trend_score=row.trend_score,
                trend_type=row.trend_type,
                post_count=row.post_count,
                engagement_count=row.engagement_count,
                unique_users=row.unique_users,
                wilaya_name=row.wilaya_name
            )
            for row in results
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch trends: {str(e)}")

@app.get("/admin/pipelines/runs", response_model=List[PipelineRunResponse])
async def get_pipeline_runs(
    pipeline_name: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200)
):
    """
    Get pipeline run history
    
    Returns recent pipeline executions with status and metrics.
    """
    try:
        spark = get_spark_session()
        
        where_clauses = []
        if pipeline_name:
            where_clauses.append(f"pipeline_name = '{pipeline_name}'")
        if status:
            where_clauses.append(f"status = '{status}'")
        
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
        
        query = f"""
        SELECT run_id, pipeline_name, start_time, end_time, status,
               rows_in, rows_out, dq_passed
        FROM algblogs_catalog.metadata.pipeline_runs
        WHERE {where_clause}
        ORDER BY start_time DESC
        LIMIT {limit}
        """
        
        df = spark.sql(query)
        results = df.collect()
        
        return [
            PipelineRunResponse(
                run_id=row.run_id,
                pipeline_name=row.pipeline_name,
                start_time=row.start_time,
                end_time=row.end_time,
                status=row.status,
                rows_in=row.rows_in,
                rows_out=row.rows_out,
                dq_passed=row.dq_passed
            )
            for row in results
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch pipeline runs: {str(e)}")

@app.post("/admin/pipelines/run")
async def trigger_pipeline(
    pipeline_name: str = Query(..., description="Pipeline to run"),
    execution_date: Optional[str] = Query(None, description="Execution date (YYYY-MM-DD)")
):
    """
    Trigger a pipeline run
    
    Initiates a pipeline execution via Airflow or Databricks.
    """
    try:
        # In production, this would trigger Airflow DAG or Databricks job
        # For now, return a placeholder response
        
        import uuid
        run_id = str(uuid.uuid4())
        
        # TODO: Integrate with Airflow API or Databricks API
        # Example: trigger DAG run via Airflow REST API
        
        return {
            "run_id": run_id,
            "pipeline_name": pipeline_name,
            "execution_date": execution_date or date.today().strftime("%Y-%m-%d"),
            "status": "triggered",
            "message": "Pipeline execution initiated"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to trigger pipeline: {str(e)}")

@app.post("/admin/events")
async def create_manual_event(event: ManualEventRequest):
    """
    Create a manual event for trend detection
    
    Allows administrators to define events (football, politics, local)
    that influence trend detection algorithms.
    """
    try:
        spark = get_spark_session()
        
        import uuid
        event_id = str(uuid.uuid4())
        
        # Create event record
        from pyspark.sql.types import StructType, StructField, StringType, TimestampType, IntegerType, ArrayType
        
        event_data = [(
            event_id,
            event.event_type,
            event.title,
            event.start_time,
            event.end_time,
            date.today().strftime("%Y-%m-%d"),
            event.wilaya_id,
            None,  # wilaya_name (will be enriched)
            event.keywords,
            event.priority,
            event.created_by,
            datetime.now(),
            "active",
            datetime.now()
        )]
        
        schema = StructType([
            StructField("event_id", StringType(), False),
            StructField("event_type", StringType(), False),
            StructField("title", StringType(), False),
            StructField("start_time", TimestampType(), False),
            StructField("end_time", TimestampType(), True),
            StructField("date", StringType(), False),
            StructField("wilaya_id", IntegerType(), True),
            StructField("wilaya_name", StringType(), True),
            StructField("keywords", ArrayType(StringType()), False),
            StructField("priority", IntegerType(), False),
            StructField("created_by", StringType(), False),
            StructField("created_at", TimestampType(), False),
            StructField("status", StringType(), False),
            StructField("processing_timestamp", TimestampType(), False),
        ])
        
        df = spark.createDataFrame(event_data, schema)
        df.writeTo("algblogs_catalog.staged.manual_events_clean").append()
        
        return {
            "event_id": event_id,
            "status": "created",
            "message": "Manual event created successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create event: {str(e)}")

@app.get("/admin/moderation/queue", response_model=List[ModerationItem])
async def get_moderation_queue(
    decision: Optional[str] = Query(None, description="Filter by decision"),
    limit: int = Query(50, ge=1, le=200)
):
    """
    Get moderation queue
    
    Returns content flagged for review with toxicity scores.
    """
    try:
        spark = get_spark_session()
        
        today = date.today().strftime("%Y-%m-%d")
        
        where_clause = f"date = '{today}'"
        if decision:
            where_clause += f" AND decision = '{decision}'"
        else:
            where_clause += " AND decision IN ('flagged', 'blocked')"
        
        query = f"""
        SELECT content_type, content_id, toxicity_score, hate_score,
               violence_score, decision, created_at
        FROM algblogs_catalog.curated.moderation_flags
        WHERE {where_clause}
        ORDER BY toxicity_score DESC, created_at DESC
        LIMIT {limit}
        """
        
        df = spark.sql(query)
        results = df.collect()
        
        return [
            ModerationItem(
                content_type=row.content_type,
                content_id=row.content_id,
                toxicity_score=row.toxicity_score,
                hate_score=row.hate_score,
                violence_score=row.violence_score,
                decision=row.decision,
                created_at=row.created_at
            )
            for row in results
        ]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch moderation queue: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
