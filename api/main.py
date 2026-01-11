"""
AlgBlogs Intelligence Platform API - Enhanced
Complete FastAPI implementation with authentication, data seeding, and full CRUD operations
"""
from fastapi import FastAPI, HTTPException, Depends, Query, status, Body, Request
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
import re
import sqlite3
import secrets
from pathlib import Path

from jose import JWTError, jwt
from passlib.context import CryptContext

from data_backend import build_backend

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
if aws_access_key_id and aws_secret_access_key:
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=aws_region,
        )
    except Exception as e:
        print(f"S3 client initialization warning: {e}")

S3_BUCKET = 'algblogs-lakehouse-prod'

# Auth storage (SQLite) + JWT
DB_PATH = os.getenv(
    "ALGBLOGS_DB_PATH",
    str((Path(__file__).parent / "algblogs.db").resolve()),
)

JWT_SECRET = os.getenv("JWT_SECRET", "algblogs-dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRES_DAYS = int(os.getenv("JWT_EXPIRES_DAYS", "30"))

# NOTE: bcrypt is currently broken in this environment. Use pbkdf2_sha256 for stable hashing.
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@algblogs.local").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin1234")

# In-memory admin stores
manual_events_db: Dict[str, Dict[str, Any]] = {}

# Data access (real tables when configured)
DATA_BACKEND = build_backend()

# ============================================================================
# MODELS
# ============================================================================

class UserRegister(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    username: str
    password: str
    wilaya_id: int = Field(ge=1, le=58)

class UserLogin(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: str

class User(BaseModel):
    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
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


class PostAuthor(BaseModel):
    username: str
    avatar_url: Optional[str] = None


class PostMetrics(BaseModel):
    views: int = 0
    upvotes: int = 0
    comments: int = 0


class PostModel(BaseModel):
    post_id: str
    user_id: str
    title: str
    body: str
    created_at: str
    wilaya_id: int
    topic_id: str
    language: str
    author: Optional[PostAuthor] = None
    metrics: Optional[PostMetrics] = None
    trend_score: Optional[float] = None
    emotion_scores: Optional[Dict[str, float]] = None


class FeedPostModel(PostModel):
    feed_score: float
    reason_codes: List[str]


class CommentModel(BaseModel):
    comment_id: str
    post_id: str
    user_id: str
    body: str
    created_at: str
    author: Optional[PostAuthor] = None


class PaginatedFeedResponse(BaseModel):
    items: List[FeedPostModel]
    total: int
    page: int
    page_size: int
    has_more: bool


class CreatePostRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)
    topic_id: str = Field(min_length=1, max_length=100)
    language: str = Field(default="en", min_length=2, max_length=5)


class CreateCommentRequest(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class ReportRequest(BaseModel):
    post_id: str
    reason: str = Field(min_length=1, max_length=200)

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
class ManualEventCreate(BaseModel):
    event_type: str
    title: str
    start_time: datetime
    end_time: datetime
    wilaya_id: Optional[int] = Field(default=None, ge=1, le=58)
    keywords: List[str] = Field(default_factory=list)
    priority: int = Field(default=3, ge=1, le=10)


class ManualEvent(ManualEventCreate):
    event_id: str
    created_at: datetime


LANGUAGES = ["ar", "fr", "en"]

PHONE_RE = re.compile(r"^\+?[0-9]{8,15}$")


def _db_connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with _db_connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE,
                phone TEXT UNIQUE,
                username TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                wilaya_id INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS admin_logins (
                id TEXT PRIMARY KEY,
                admin_email TEXT NOT NULL,
                ip TEXT,
                user_agent TEXT,
                success INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


@app.on_event("startup")
async def _on_startup() -> None:
    _init_db()


def _get_user_or_401(user_id: str) -> Dict[str, Any]:
    _init_db()
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid user")
    return user


def _author_for_user_id(user_id: str) -> Optional[Dict[str, Any]]:
    _init_db()
    user = _get_user_by_id(user_id)
    if not user:
        return None
    return {"username": user.get("username") or "Anonymous", "avatar_url": None}


def _write_raw_jsonl(dataset: str, record: Dict[str, Any]) -> str:
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    storage_key = f"raw/{dataset}/api_{timestamp}_{uuid.uuid4().hex[:10]}.jsonl"
    json_data = json.dumps(record, ensure_ascii=False) + "\n"

    if s3_client is not None:
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=storage_key,
            Body=json_data.encode("utf-8"),
            ContentType="application/json",
        )
        return f"s3://{S3_BUCKET}/{storage_key}"

    repo_root = Path(__file__).resolve().parent.parent
    local_root = Path(os.getenv("LOCAL_SEED_DIR", str(repo_root / "local_seed")))
    local_path = local_root / storage_key
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_text(json_data, encoding="utf-8")
    return str(local_path)


def _row_to_user_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "email": row["email"],
        "phone": row["phone"],
        "username": row["username"],
        "wilaya_id": int(row["wilaya_id"]),
        "created_at": datetime.fromisoformat(row["created_at"]),
        "password_hash": row["password_hash"],
    }


def _get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    with _db_connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _row_to_user_dict(row) if row else None


def _get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    with _db_connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        return _row_to_user_dict(row) if row else None


def _get_user_by_phone(phone: str) -> Optional[Dict[str, Any]]:
    with _db_connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
        return _row_to_user_dict(row) if row else None


def _create_user(*, email: Optional[str], phone: Optional[str], username: str, password: str, wilaya_id: int) -> Dict[str, Any]:
    user_id = str(uuid.uuid4())
    created_at = datetime.now().isoformat()
    password_hash = pwd_context.hash(password)
    with _db_connect() as conn:
        conn.execute(
            "INSERT INTO users (id, email, phone, username, password_hash, wilaya_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, email, phone, username, password_hash, int(wilaya_id), created_at),
        )
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=500, detail="Failed to create user")
    return user


def _create_access_token(user_id: str) -> str:
    now = datetime.utcnow()
    expires = now + timedelta(days=JWT_EXPIRES_DAYS)
    payload = {
        "sub": user_id,
        "exp": int(expires.timestamp()),
        "iat": int(now.timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _create_admin_token(admin_email: str) -> str:
    now = datetime.utcnow()
    expires = now + timedelta(days=JWT_EXPIRES_DAYS)
    payload = {
        "sub": admin_email,
        "role": "admin",
        "exp": int(expires.timestamp()),
        "iat": int(now.timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _get_current_admin_email(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        role = payload.get("role")
        sub = payload.get("sub")
        if role != "admin" or not isinstance(sub, str) or not sub:
            raise HTTPException(status_code=403, detail="Admin access required")
        return sub
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def _record_admin_login(*, admin_email: str, success: bool, request: Request) -> None:
    _init_db()
    ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    with _db_connect() as conn:
        conn.execute(
            "INSERT INTO admin_logins (id, admin_email, ip, user_agent, success, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                str(uuid.uuid4()),
                admin_email,
                ip,
                user_agent,
                1 if success else 0,
                datetime.utcnow().isoformat(),
            ),
        )


def _get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id or not isinstance(user_id, str):
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


class AdminLoginRequest(BaseModel):
    email: str
    password: str


class AdminLoginHistoryItem(BaseModel):
    id: str
    admin_email: str
    ip: Optional[str] = None
    user_agent: Optional[str] = None
    success: bool
    created_at: datetime


class AdminLoginAnalysis(BaseModel):
    total_attempts: int
    successful_attempts: int
    failed_attempts: int
    last_success_at: Optional[datetime] = None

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


@app.post("/admin/auth/login", tags=["Admin"])
async def admin_login(payload: AdminLoginRequest, request: Request):
    _init_db()
    email = str(payload.email).strip().lower()
    if "@" not in email or email.startswith("@") or email.endswith("@"): 
        raise HTTPException(status_code=400, detail="Invalid email")
    ok = email == ADMIN_EMAIL and secrets.compare_digest(payload.password, ADMIN_PASSWORD)
    _record_admin_login(admin_email=email, success=ok, request=request)

    if not ok:
        raise HTTPException(status_code=401, detail="Invalid admin credentials")

    return {"token": _create_admin_token(email)}


@app.get("/admin/auth/login-history", response_model=List[AdminLoginHistoryItem], tags=["Admin"])
async def admin_login_history(
    limit: int = Query(default=50, ge=1, le=500),
    _: str = Depends(_get_current_admin_email),
):
    _init_db()
    with _db_connect() as conn:
        rows = conn.execute(
            "SELECT id, admin_email, ip, user_agent, success, created_at FROM admin_logins ORDER BY created_at DESC LIMIT ?",
            (int(limit),),
        ).fetchall()

    items: List[AdminLoginHistoryItem] = []
    for r in rows:
        items.append(
            AdminLoginHistoryItem(
                id=r["id"],
                admin_email=r["admin_email"],
                ip=r["ip"],
                user_agent=r["user_agent"],
                success=bool(r["success"]),
                created_at=datetime.fromisoformat(r["created_at"]),
            )
        )
    return items


@app.get("/admin/auth/analysis", response_model=AdminLoginAnalysis, tags=["Admin"])
async def admin_login_analysis(_: str = Depends(_get_current_admin_email)):
    _init_db()
    with _db_connect() as conn:
        total = conn.execute("SELECT COUNT(1) AS c FROM admin_logins").fetchone()["c"]
        ok = conn.execute("SELECT COUNT(1) AS c FROM admin_logins WHERE success = 1").fetchone()["c"]
        fail = conn.execute("SELECT COUNT(1) AS c FROM admin_logins WHERE success = 0").fetchone()["c"]
        last = conn.execute(
            "SELECT created_at FROM admin_logins WHERE success = 1 ORDER BY created_at DESC LIMIT 1"
        ).fetchone()

    return AdminLoginAnalysis(
        total_attempts=int(total),
        successful_attempts=int(ok),
        failed_attempts=int(fail),
        last_success_at=datetime.fromisoformat(last["created_at"]) if last else None,
    )

@app.post("/auth/register", response_model=AuthResponse, tags=["Auth"])
async def register(user_data: UserRegister):
    """Register a new user"""
    _init_db()

    email = str(user_data.email).lower().strip() if user_data.email else None
    phone = user_data.phone.strip() if user_data.phone else None

    if not email and not phone:
        raise HTTPException(status_code=400, detail="Email or phone is required")

    if phone and not PHONE_RE.match(phone):
        raise HTTPException(status_code=400, detail="Invalid phone format")

    if email and _get_user_by_email(email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if phone and _get_user_by_phone(phone):
        raise HTTPException(status_code=400, detail="Phone already registered")

    user = _create_user(
        email=email,
        phone=phone,
        username=user_data.username,
        password=user_data.password,
        wilaya_id=user_data.wilaya_id,
    )
    token = _create_access_token(user["id"])
    return {
        "user": User(**{k: v for k, v in user.items() if k != "password_hash"}),
        "token": token,
    }

@app.post("/auth/login", response_model=AuthResponse, tags=["Auth"])
async def login(credentials: UserLogin):
    """Login user"""
    _init_db()

    email = str(credentials.email).lower().strip() if credentials.email else None
    phone = credentials.phone.strip() if credentials.phone else None

    if not email and not phone:
        raise HTTPException(status_code=400, detail="Email or phone is required")

    if phone and not PHONE_RE.match(phone):
        raise HTTPException(status_code=400, detail="Invalid phone format")

    user = _get_user_by_email(email) if email else _get_user_by_phone(phone)  # type: ignore[arg-type]
    if not user or not pwd_context.verify(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = _create_access_token(user["id"])
    return {
        "user": User(**{k: v for k, v in user.items() if k != "password_hash"}),
        "token": token,
    }

@app.get("/auth/me", response_model=User, tags=["Auth"])
async def get_me(user_id: str = Depends(_get_current_user_id)):
    """Get current user"""
    _init_db()
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    return User(**{k: v for k, v in user.items() if k != "password_hash"})

# ============================================================================
# DATA SEEDING ENDPOINT
# ============================================================================

@app.post("/admin/seed", response_model=SeedResponse, tags=["Admin"])
async def seed_data(config: SeedConfig, _: str = Depends(_get_current_admin_email)):
    """
    Generate random test data and write to S3 raw buckets
    
    This endpoint generates:
    - Random users across all wilayas
    - Posts with realistic content
    - Comments from other users
    - Engagement events (views, upvotes, etc.)
    
    Data is written to S3 in CSV/JSON format for pipeline ingestion
    """

    use_s3 = s3_client is not None
    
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
        ("users", generated_users),
        ("posts", generated_posts),
        ("comments", generated_comments),
        ("engagement_events", generated_events),
    ]
    
    for name, data in datasets:
        if not data:
            continue

        # Convert to JSON lines format
        json_data = "\n".join(json.dumps(item) for item in data)

        storage_key = f"raw/{name}/seed_{timestamp}.jsonl"

        if use_s3:
            try:
                s3_client.put_object(
                    Bucket=S3_BUCKET,
                    Key=storage_key,
                    Body=json_data.encode("utf-8"),
                    ContentType="application/json",
                )
                s3_paths.append(f"s3://{S3_BUCKET}/{storage_key}")
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"S3 upload error for {name}: {e}")
        else:
            repo_root = Path(__file__).resolve().parent.parent
            local_root = Path(os.getenv("LOCAL_SEED_DIR", str(repo_root / "local_seed")))
            local_path = local_root / storage_key
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_text(json_data, encoding="utf-8")
            s3_paths.append(str(local_path))
    
    return SeedResponse(
        success=True,
        message=(
            f"Successfully generated {config.users} users, {len(generated_posts)} posts, {len(generated_comments)} comments, {len(generated_events)} events. "
            + ("Written to S3." if use_s3 else "S3 not configured; written to local_seed folder.")
        ),
        stats={
            "users": len(generated_users),
            "posts": len(generated_posts),
            "comments": len(generated_comments),
            "engagement_events": len(generated_events)
        },
        s3_paths=s3_paths
    )

@app.get("/admin/events", response_model=List[ManualEvent], tags=["Admin"])
async def list_manual_events(_: str = Depends(_get_current_admin_email)):
    """List manual events"""
    items = list(manual_events_db.values())
    items.sort(key=lambda e: e["created_at"], reverse=True)
    return [ManualEvent(**e) for e in items]

@app.post("/admin/events", response_model=ManualEvent, tags=["Admin"])
async def create_manual_event(payload: ManualEventCreate, _: str = Depends(_get_current_admin_email)):
    """Create a manual event"""
    event_id = str(uuid.uuid4())
    record = {
        **payload.model_dump(),
        "event_id": event_id,
        "created_at": datetime.now(),
    }
    manual_events_db[event_id] = record
    return ManualEvent(**record)

@app.delete("/admin/events/{event_id}", tags=["Admin"])
async def delete_manual_event(event_id: str, _: str = Depends(_get_current_admin_email)):
    """Delete a manual event"""
    if event_id not in manual_events_db:
        raise HTTPException(status_code=404, detail="Event not found")
    del manual_events_db[event_id]
    return {"success": True}

# ============================================================================
# FEED & CONTENT ENDPOINTS
# ============================================================================

@app.get("/feed", tags=["Feed"])
async def get_feed(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    wilaya_id: Optional[int] = Query(None, ge=1, le=58)
):
    """Get personalized feed.

    Reads curated + staged Iceberg tables via Databricks SQL when configured.
    Falls back to local_seed raw files in local dev.
    """
    items, total = DATA_BACKEND.get_feed(page=page, page_size=page_size, wilaya_id=wilaya_id)

    out: List[FeedPostModel] = []
    for row in items:
        author = _author_for_user_id(str(row.get("user_id") or ""))
        reason_codes = row.get("reason_codes") or []
        if isinstance(reason_codes, str):
            # Sometimes comes back as a stringified array
            try:
                reason_codes = json.loads(reason_codes)
            except Exception:
                reason_codes = [reason_codes]

        metrics = row.get("metrics") or {"views": 0, "upvotes": 0, "comments": 0}
        out.append(
            FeedPostModel(
                post_id=str(row.get("post_id")),
                user_id=str(row.get("user_id")),
                title=str(row.get("title") or ""),
                body=str(row.get("body") or ""),
                created_at=str(row.get("created_at") or datetime.utcnow().isoformat()),
                wilaya_id=int(row.get("wilaya_id") or (wilaya_id or 16)),
                topic_id=str(row.get("topic_id") or "unknown"),
                language=str(row.get("language") or "en"),
                feed_score=float(row.get("feed_score") or 0.0),
                reason_codes=list(reason_codes) if isinstance(reason_codes, list) else [str(reason_codes)],
                author=PostAuthor(**author) if author else None,
                metrics=PostMetrics(**metrics),
            )
        )

    return PaginatedFeedResponse(
        items=out,
        total=int(total),
        page=page,
        page_size=page_size,
        has_more=(page * page_size) < int(total),
    )

@app.get("/trends", tags=["Trends"])
async def get_trends(
    wilaya_id: Optional[int] = Query(None, ge=1, le=58),
    limit: int = Query(10, ge=1, le=100)
):
    """Get trending topics (curated topic_trends_daily when configured)."""
    rows = DATA_BACKEND.get_trends(wilaya_id=wilaya_id, limit=limit)
    # Keep return shape aligned with users_ui types
    out = []
    for r in rows:
        out.append(
            {
                "topic_id": str(r.get("topic_id")),
                "topic_name": str(r.get("topic_name") or r.get("topic_id")),
                "trend_score": float(r.get("trend_score") or 0.0),
                "trend_type": str(r.get("trend_type") or "organic"),
                "post_count": int(r.get("post_count") or 0),
                "wilaya_id": r.get("wilaya_id"),
            }
        )
    return out


# ============================================================================
# POSTS & COMMENTS
# ============================================================================


@app.get("/posts/{post_id}", response_model=PostModel, tags=["Posts"])
async def get_post(post_id: str):
    post = DATA_BACKEND.get_post(post_id=post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    author = _author_for_user_id(str(post.get("user_id") or ""))
    metrics = post.get("metrics") or {"views": 0, "upvotes": 0, "comments": 0}
    return PostModel(
        post_id=str(post.get("post_id")),
        user_id=str(post.get("user_id")),
        title=str(post.get("title") or ""),
        body=str(post.get("body") or ""),
        created_at=str(post.get("created_at") or datetime.utcnow().isoformat()),
        wilaya_id=int(post.get("wilaya_id") or 16),
        topic_id=str(post.get("topic_id") or "unknown"),
        language=str(post.get("language") or "en"),
        author=PostAuthor(**author) if author else None,
        metrics=PostMetrics(**metrics),
        trend_score=post.get("trend_score"),
        emotion_scores=post.get("emotion_scores"),
    )


@app.post("/posts", response_model=PostModel, tags=["Posts"])
async def create_post(payload: CreatePostRequest, user_id: str = Depends(_get_current_user_id)):
    user = _get_user_or_401(user_id)

    record = {
        "post_id": f"post_{uuid.uuid4().hex[:12]}",
        "user_id": user["id"],
        "title": payload.title,
        "body": payload.body,
        "created_at": datetime.utcnow().isoformat(),
        "wilaya_id": int(user.get("wilaya_id") or 16),
        "topic_id": payload.topic_id,
        "language": payload.language,
        "source": "api",
    }
    _write_raw_jsonl("posts", record)

    author = {"username": user.get("username") or "Anonymous", "avatar_url": None}
    return PostModel(
        post_id=record["post_id"],
        user_id=record["user_id"],
        title=record["title"],
        body=record["body"],
        created_at=record["created_at"],
        wilaya_id=record["wilaya_id"],
        topic_id=record["topic_id"],
        language=record["language"],
        author=PostAuthor(**author),
        metrics=PostMetrics(views=0, upvotes=0, comments=0),
    )


@app.get("/posts/{post_id}/comments", response_model=List[CommentModel], tags=["Posts"])
async def get_post_comments(post_id: str):
    rows = DATA_BACKEND.get_comments(post_id=post_id)
    out: List[CommentModel] = []
    for c in rows:
        author = _author_for_user_id(str(c.get("user_id") or ""))
        out.append(
            CommentModel(
                comment_id=str(c.get("comment_id")),
                post_id=str(c.get("post_id")),
                user_id=str(c.get("user_id")),
                body=str(c.get("body") or ""),
                created_at=str(c.get("created_at") or datetime.utcnow().isoformat()),
                author=PostAuthor(**author) if author else None,
            )
        )
    return out


@app.post("/posts/{post_id}/comments", response_model=CommentModel, tags=["Posts"])
async def add_comment(
    post_id: str,
    payload: CreateCommentRequest,
    user_id: str = Depends(_get_current_user_id),
):
    user = _get_user_or_401(user_id)
    record = {
        "comment_id": f"comment_{uuid.uuid4().hex[:12]}",
        "post_id": post_id,
        "user_id": user["id"],
        "body": payload.body,
        "created_at": datetime.utcnow().isoformat(),
        "wilaya_id": int(user.get("wilaya_id") or 16),
        "language": "ar",
        "source": "api",
    }
    _write_raw_jsonl("comments", record)
    author = {"username": user.get("username") or "Anonymous", "avatar_url": None}
    return CommentModel(
        comment_id=record["comment_id"],
        post_id=record["post_id"],
        user_id=record["user_id"],
        body=record["body"],
        created_at=record["created_at"],
        author=PostAuthor(**author),
    )

@app.post("/engagement/view", tags=["Engagement"])
async def track_view(post_id: str = Body(..., embed=True), user_id: str = Depends(_get_current_user_id)):
    """Track post view (writes raw engagement event for pipeline ingestion)."""
    user = _get_user_or_401(user_id)
    record = {
        "event_id": str(uuid.uuid4()),
        "event_type": "view",
        "post_id": post_id,
        "user_id": user["id"],
        "created_at": datetime.utcnow().isoformat(),
        "wilaya_id": int(user.get("wilaya_id") or 16),
        "metadata": {},
        "source": "api",
    }
    _write_raw_jsonl("engagement_events", record)
    return {"success": True}

@app.post("/engagement/upvote", tags=["Engagement"])
async def upvote(post_id: str = Body(..., embed=True), user_id: str = Depends(_get_current_user_id)):
    """Upvote a post (writes raw engagement event)."""
    user = _get_user_or_401(user_id)
    record = {
        "event_id": str(uuid.uuid4()),
        "event_type": "upvote",
        "post_id": post_id,
        "user_id": user["id"],
        "created_at": datetime.utcnow().isoformat(),
        "wilaya_id": int(user.get("wilaya_id") or 16),
        "metadata": {},
        "source": "api",
    }
    _write_raw_jsonl("engagement_events", record)
    return {"success": True}


@app.post("/engagement/downvote", tags=["Engagement"])
async def downvote(post_id: str = Body(..., embed=True), user_id: str = Depends(_get_current_user_id)):
    """Downvote a post (writes raw engagement event)."""
    user = _get_user_or_401(user_id)
    record = {
        "event_id": str(uuid.uuid4()),
        "event_type": "downvote",
        "post_id": post_id,
        "user_id": user["id"],
        "created_at": datetime.utcnow().isoformat(),
        "wilaya_id": int(user.get("wilaya_id") or 16),
        "metadata": {},
        "source": "api",
    }
    _write_raw_jsonl("engagement_events", record)
    return {"success": True}


@app.post("/engagement/report", tags=["Engagement"])
async def report(payload: ReportRequest, user_id: str = Depends(_get_current_user_id)):
    """Report a post (writes raw engagement event)."""
    user = _get_user_or_401(user_id)
    record = {
        "event_id": str(uuid.uuid4()),
        "event_type": "report",
        "post_id": payload.post_id,
        "user_id": user["id"],
        "created_at": datetime.utcnow().isoformat(),
        "wilaya_id": int(user.get("wilaya_id") or 16),
        "metadata": {"reason": payload.reason},
        "source": "api",
    }
    _write_raw_jsonl("engagement_events", record)
    return {"success": True}

# ============================================================================
# ADMIN ENDPOINTS
# ============================================================================

@app.get("/admin/stats", tags=["Admin"])
async def get_admin_stats(_: str = Depends(_get_current_admin_email)):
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
    params: Optional[Dict[str, Any]] = Body(None),
    _: str = Depends(_get_current_admin_email),
):
    """Trigger a data pipeline"""
    # In production, trigger Airflow DAG or Databricks job
    return {
        "success": True,
        "message": f"Pipeline '{pipeline_name}' triggered",
        "run_id": str(uuid.uuid4())
    }

@app.get("/admin/pipelines/runs", tags=["Admin"])
async def get_pipeline_runs(
    limit: int = Query(10, ge=1, le=100),
    _: str = Depends(_get_current_admin_email),
):
    """Get recent pipeline runs"""
    runs = DATA_BACKEND.get_pipeline_runs(limit=limit)
    return {"runs": runs}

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
