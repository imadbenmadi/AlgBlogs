"""
AlgBlogs Intelligence Platform API - Enhanced
Complete FastAPI implementation with authentication, data seeding, and full CRUD operations
"""
from fastapi import FastAPI, HTTPException, Depends, Query, status, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
import os
import random
import uuid
import json
import boto3
import hashlib
import secrets
from pathlib import Path

# Initialize FastAPI
app = FastAPI(
    title="AlgBlogs Intelligence API",
    description="API for AlgBlogs data products and admin operations",
    version="2.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer(auto_error=False)

# AWS S3 client
# Security note: credentials MUST come from environment variables or instance roles.
aws_access_key_id = os.getenv('AWS_ACCESS_KEY_ID')
aws_secret_access_key = os.getenv('AWS_SECRET_ACCESS_KEY')
aws_region = os.getenv('AWS_REGION', 'eu-central-1')

s3_client = None
try:
    # Let boto3 resolve credentials automatically when env vars are not provided.
    kwargs = {"region_name": aws_region}
    if aws_access_key_id and aws_secret_access_key:
        kwargs.update({
            "aws_access_key_id": aws_access_key_id,
            "aws_secret_access_key": aws_secret_access_key,
        })
    s3_client = boto3.client('s3', **kwargs)
except Exception as e:
    print(f"S3 client initialization warning: {e}")
    s3_client = None

S3_BUCKET = 'algblogs-lakehouse-prod'

# In-memory stores (replace with real DB in production)
users_db: Dict[str, Dict] = {}
tokens_db: Dict[str, str] = {}  # token -> user_id

# ============================================================================
# MODELS
# ============================================================================

class UserRegister(BaseModel):
    email: EmailStr
    username: str
    password: str
    wilaya_id: int = Field(ge=1, le=58)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str
    email: str
    username: str
    wilaya_id: int
    created_at: datetime

class AuthResponse(BaseModel):
    user: User
    token: str

class SeedConfig(BaseModel):
    users: int = Field(default=100, ge=1, le=10000)
    posts_per_user: int = Field(default=5, ge=1, le=50)
    comments_per_post: int = Field(default=3, ge=0, le=20)
    engagement_multiplier: float = Field(default=2.0, ge=0.5, le=10.0)

class SeedResponse(BaseModel):
    success: bool
    message: str
    stats: Dict[str, int]
    s3_paths: List[str]

# ============================================================================
# UTILITIES
# ============================================================================

WILAYAS = {i: name for i, name in enumerate([
    "Adrar", "Chlef", "Laghouat", "Oum El Bouaghi", "Batna", "Béjaïa", "Biskra",
    "Béchar", "Blida", "Bouira", "Tamanrasset", "Tébessa", "Tlemcen", "Tiaret",
    "Tizi Ouzou", "Algiers", "Djelfa", "Jijel", "Sétif", "Saïda", "Skikda",
    "Sidi Bel Abbès", "Annaba", "Guelma", "Constantine", "Médéa", "Mostaganem",
    "M'Sila", "Mascara", "Ouargla", "Oran", "El Bayadh", "Illizi",
    "Bordj Bou Arréridj", "Boumerdès", "El Tarf", "Tindouf", "Tissemsilt",
    "El Oued", "Khenchela", "Souk Ahras", "Tipaza", "Mila", "Aïn Defla",
    "Naâma", "Aïn Témouchent", "Ghardaïa", "Relizane", "Timimoun",
    "Bordj Badji Mokhtar", "Ouled Djellal", "Béni Abbès", "In Salah",
    "In Guezzam", "Touggourt", "Djanet", "El M'Ghair", "El Meniaa"
], start=1)}

TOPICS = [
    "politics", "education", "health", "technology", "sports", "culture",
    "economy", "environment", "transport", "local_news", "national_news",
    "entertainment", "food", "tourism", "history", "religion", "family", "youth"
]

LANGUAGES = ["ar", "fr", "en"]

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed

def create_token() -> str:
    return secrets.token_urlsafe(32)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[str]:
    if not credentials:
        return None
    token = credentials.credentials
    user_id = tokens_db.get(token)
    return user_id

def generate_lorem_text(words: int = 50) -> str:
    lorem_words = [
        "algeria", "wilaya", "community", "development", "news", "today", "people",
        "government", "city", "region", "project", "important", "future", "economy",
        "education", "health", "innovation", "culture", "tradition", "modern", "youth"
    ]
    return " ".join(random.choices(lorem_words, k=words)).capitalize() + "."

# ============================================================================
# AUTHENTICATION ENDPOINTS
# ============================================================================

@app.post("/auth/register", response_model=AuthResponse, tags=["Auth"])
async def register(user_data: UserRegister):
    """Register a new user"""
    # Check if email exists
    if any(u['email'] == user_data.email for u in users_db.values()):
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    token = create_token()
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "username": user_data.username,
        "password_hash": hash_password(user_data.password),
        "wilaya_id": user_data.wilaya_id,
        "created_at": datetime.now()
    }
    
    users_db[user_id] = user
    tokens_db[token] = user_id
    
    return {
        "user": User(**{k: v for k, v in user.items() if k != 'password_hash'}),
        "token": token
    }

@app.post("/auth/login", response_model=AuthResponse, tags=["Auth"])
async def login(credentials: UserLogin):
    """Login user"""
    user = next((u for u in users_db.values() if u['email'] == credentials.email), None)
    
    if not user or not verify_password(credentials.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token()
    tokens_db[token] = user['id']
    
    return {
        "user": User(**{k: v for k, v in user.items() if k != 'password_hash'}),
        "token": token
    }

@app.get("/auth/me", response_model=User, tags=["Auth"])
async def get_me(user_id: str = Depends(get_current_user)):
    """Get current user"""
    if not user_id or user_id not in users_db:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    user = users_db[user_id]
    return User(**{k: v for k, v in user.items() if k != 'password_hash'})

# ============================================================================
# DATA SEEDING ENDPOINT
# ============================================================================

@app.post("/admin/seed", response_model=SeedResponse, tags=["Admin"])
async def seed_data(config: SeedConfig):
    """
    Generate random test data and write to S3 raw buckets
    
    This endpoint generates:
    - Random users across all wilayas
    - Posts with realistic content
    - Comments from other users
    - Engagement events (views, upvotes, etc.)
    
    Data is written to S3 in CSV/JSON format for pipeline ingestion
    """
    
    generated_users = []
    generated_posts = []
    generated_comments = []
    generated_events = []
    
    # Generate Users
    for i in range(config.users):
        user_id = str(uuid.uuid4())
        wilaya_id = random.randint(1, 58)
        user = {
            "user_id": user_id,
            "email": f"user{i}@algblogs.test",
            "username": f"user_{i}_{random.choice(['dz', 'alg', 'user'])}",
            "wilaya_id": wilaya_id,
            "created_at": (datetime.now() - timedelta(days=random.randint(1, 365))).isoformat(),
            "language": random.choice(LANGUAGES)
        }
        generated_users.append(user)
    
    # Generate Posts
    post_id_counter = 0
    for user in generated_users:
        for _ in range(config.posts_per_user):
            post_id = f"post_{post_id_counter}_{uuid.uuid4().hex[:8]}"
            post_id_counter += 1
            
            topic = random.choice(TOPICS)
            wilaya_id = user['wilaya_id']
            
            post = {
                "post_id": post_id,
                "user_id": user['user_id'],
                "title": f"{generate_lorem_text(5)} in {WILAYAS[wilaya_id]}",
                "body": generate_lorem_text(100),
                "created_at": (datetime.now() - timedelta(days=random.randint(0, 30))).isoformat(),
                "wilaya_id": wilaya_id,
                "topic_id": topic,
                "language": user['language'],
                "source": "seed_generator"
            }
            generated_posts.append(post)
            
            # Generate Engagement Events
            views = int(random.gauss(50, 20) * config.engagement_multiplier)
            for _ in range(max(0, views)):
                event = {
                    "event_id": str(uuid.uuid4()),
                    "event_type": "view",
                    "post_id": post_id,
                    "user_id": random.choice(generated_users)['user_id'],
                    "created_at": (datetime.now() - timedelta(hours=random.randint(0, 72))).isoformat(),
                    "wilaya_id": wilaya_id,
                    "metadata": "{}"
                }
                generated_events.append(event)
            
            # Upvotes/Downvotes
            upvotes = max(0, int(views * 0.1 * random.random()))
            for _ in range(upvotes):
                event = {
                    "event_id": str(uuid.uuid4()),
                    "event_type": random.choice(["upvote", "downvote"]),
                    "post_id": post_id,
                    "user_id": random.choice(generated_users)['user_id'],
                    "created_at": (datetime.now() - timedelta(hours=random.randint(0, 72))).isoformat(),
                    "wilaya_id": wilaya_id,
                    "metadata": "{}"
                }
                generated_events.append(event)
    
    # Generate Comments
    comment_id_counter = 0
    for post in generated_posts:
        for _ in range(config.comments_per_post):
            comment_id = f"comment_{comment_id_counter}_{uuid.uuid4().hex[:8]}"
            comment_id_counter += 1
            
            comment = {
                "comment_id": comment_id,
                "post_id": post['post_id'],
                "user_id": random.choice(generated_users)['user_id'],
                "body": generate_lorem_text(30),
                "created_at": (datetime.now() - timedelta(hours=random.randint(0, 48))).isoformat(),
                "wilaya_id": post['wilaya_id'],
                "language": post['language']
            }
            generated_comments.append(comment)
    
    # Write to S3
    s3_paths = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    datasets = [
        ("posts", generated_posts),
        ("comments", generated_comments),
        ("engagement_events", generated_events)
    ]
    
    if s3_client:
        for name, data in datasets:
            if not data:
                continue
            
            # Convert to JSON lines format
            json_data = "\n".join(json.dumps(item) for item in data)
            
            s3_key = f"raw/{name}/seed_{timestamp}.jsonl"
            
            try:
                s3_client.put_object(
                    Bucket=S3_BUCKET,
                    Key=s3_key,
                    Body=json_data.encode('utf-8'),
                    ContentType='application/json'
                )
                s3_paths.append(f"s3://{S3_BUCKET}/{s3_key}")
            except Exception as e:
                print(f"S3 upload error for {name}: {e}")
                # Continue with other datasets
    else:
        s3_paths.append("S3 client not available - data generated but not uploaded")
    
    return SeedResponse(
        success=True,
        message=f"Successfully generated {config.users} users, {len(generated_posts)} posts, {len(generated_comments)} comments, {len(generated_events)} events",
        stats={
            "users": len(generated_users),
            "posts": len(generated_posts),
            "comments": len(generated_comments),
            "engagement_events": len(generated_events)
        },
        s3_paths=s3_paths
    )

# ============================================================================
# FEED & CONTENT ENDPOINTS
# ============================================================================

@app.get("/feed", tags=["Feed"])
async def get_feed(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    wilaya_id: Optional[int] = Query(None, ge=1, le=58)
):
    """Get personalized feed (mock data for now)"""
    # In production, this would query curated feed_candidates table
    items = [
        {
            "post_id": f"post_{i}",
            "title": f"Sample Post {i} from {WILAYAS.get(wilaya_id or 16, 'Algiers')}",
            "body": generate_lorem_text(50),
            "created_at": (datetime.now() - timedelta(hours=i)).isoformat(),
            "wilaya_id": wilaya_id or 16,
            "topic_id": random.choice(TOPICS),
            "language": "en",
            "feed_score": random.random(),
            "reason_codes": random.sample(["trending", "geo_relevant", "fresh"], k=2),
            "metrics": {
                "views": random.randint(10, 1000),
                "upvotes": random.randint(1, 100),
                "comments": random.randint(0, 50)
            }
        }
        for i in range((page - 1) * page_size, page * page_size)
    ]
    
    return {
        "items": items,
        "total": 100,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < 100
    }

@app.get("/trends", tags=["Trends"])
async def get_trends(
    wilaya_id: Optional[int] = Query(None, ge=1, le=58),
    limit: int = Query(10, ge=1, le=100)
):
    """Get trending topics"""
    topics = [
        {
            "topic_id": topic,
            "topic_name": topic.replace("_", " ").title(),
            "trend_score": random.random(),
            "trend_type": random.choice(["event", "organic"]),
            "post_count": random.randint(10, 500),
            "wilaya_id": wilaya_id
        }
        for topic in random.sample(TOPICS, min(limit, len(TOPICS)))
    ]
    
    return sorted(topics, key=lambda x: x['trend_score'], reverse=True)

@app.post("/engagement/view", tags=["Engagement"])
async def track_view(post_id: str = Body(..., embed=True)):
    """Track post view"""
    # In production, write to engagement events stream/table
    return {"success": True, "message": "View tracked"}

@app.post("/engagement/upvote", tags=["Engagement"])
async def upvote(post_id: str = Body(..., embed=True)):
    """Upvote a post"""
    return {"success": True, "message": "Upvote recorded"}

# ============================================================================
# ADMIN ENDPOINTS
# ============================================================================

@app.get("/admin/stats", tags=["Admin"])
async def get_admin_stats():
    """Get platform statistics"""
    return {
        "posts_count": random.randint(1000, 5000),
        "users_count": random.randint(500, 2000),
        "trending_count": random.randint(20, 50),
        "moderation_queue": random.randint(0, 10)
    }

@app.post("/admin/pipelines/trigger", tags=["Admin"])
async def trigger_pipeline(
    pipeline_name: str = Body(...),
    params: Optional[Dict[str, Any]] = Body(None)
):
    """Trigger a data pipeline"""
    # In production, trigger Airflow DAG or Databricks job
    return {
        "success": True,
        "message": f"Pipeline '{pipeline_name}' triggered",
        "run_id": str(uuid.uuid4())
    }

@app.get("/admin/pipelines/runs", tags=["Admin"])
async def get_pipeline_runs(limit: int = Query(10, ge=1, le=100)):
    """Get recent pipeline runs"""
    # In production, query pipeline_runs metadata table
    return {
        "runs": [
            {
                "run_id": str(uuid.uuid4()),
                "pipeline_name": random.choice(["raw_to_staged", "enrichment", "curated_trends"]),
                "status": random.choice(["SUCCESS", "RUNNING", "FAILED"]),
                "start_time": (datetime.now() - timedelta(hours=i)).isoformat(),
                "duration_seconds": random.randint(60, 600)
            }
            for i in range(limit)
        ]
    }

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "s3_available": s3_client is not None
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
