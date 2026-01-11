"""
AlgBlogs Intelligence Platform API - Enhanced
Complete FastAPI implementation with authentication, data seeding, and full CRUD operations
"""
from fastapi import FastAPI, HTTPException, Depends, Query, status, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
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
import sys
from pathlib import Path

from jose import JWTError, jwt
from passlib.context import CryptContext

from data_backend import build_backend
from pipeline_backend import build_airflow_client
from models import (
    AdminLoginAnalysis,
    AdminLoginHistoryItem,
    AdminLoginRequest,
    AdminPostSummary,
    AdminPostUpdate,
    AdminUserSummary,
    AdminUserUpdate,
    AuthResponse,
    CommentModel,
    CreateCommentRequest,
    CreatePostRequest,
    FeedPostModel,
    ManualEvent,
    ManualEventCreate,
    PaginatedFeedResponse,
    PostAuthor,
    PostMetrics,
    PostModel,
    ReportRequest,
    SeedConfig,
    SeedResponse,
    User,
    UserLogin,
    UserRegister,
    ModerationReportItem,
    UpdateMeRequest,
    ChangePasswordRequest,
)

# Allow importing shared modules (e.g., schemas/) when running with cwd=api.
REPO_ROOT = str(Path(__file__).resolve().parents[1])
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

# Initialize FastAPI
app = FastAPI(
    title="AlgBlogs Intelligence API",
    description="API for AlgBlogs data products and admin operations",
    version="2.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        o.strip()
        for o in os.getenv(
            "ALGBLOGS_CORS_ORIGINS",
            "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001",
        ).split(",")
        if o.strip()
    ],
    allow_origin_regex=os.getenv(
        "ALGBLOGS_CORS_ORIGIN_REGEX",
        r"^https?://(localhost|127\\.0\\.0\\.1)(:\\d+)?$",
    ),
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

JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"
JWT_EXPIRES_DAYS = int(os.getenv("JWT_EXPIRES_DAYS", "30"))

# NOTE: bcrypt is currently broken in this environment. Use pbkdf2_sha256 for stable hashing.
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD").strip()

# In-memory admin stores
manual_events_db: Dict[str, Dict[str, Any]] = {}

# Data access (real tables when configured)
DATA_BACKEND = build_backend()
AIRFLOW = build_airflow_client()

# ============================================================================
# UTILITIES
# ============================================================================

try:
    from schemas.staged.posts_clean_schema import ALGERIA_WILAYAS as WILAYAS
except Exception:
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

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS post_reports (
                id TEXT PRIMARY KEY,
                post_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                reason TEXT,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                resolved_by TEXT
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS post_overrides (
                post_id TEXT PRIMARY KEY,
                title TEXT,
                body TEXT,
                topic_id TEXT,
                language TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                updated_at TEXT NOT NULL,
                updated_by TEXT
            )
            """
        )


def _try_get_admin_email(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[str]:
    if not credentials:
        return None
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        role = payload.get("role")
        sub = payload.get("sub")
        if role == "admin" and isinstance(sub, str) and sub:
            return sub
        return None
    except Exception:
        return None


def _get_post_override(post_id: str) -> Optional[Dict[str, Any]]:
    _init_db()
    with _db_connect() as conn:
        row = conn.execute("SELECT * FROM post_overrides WHERE post_id = ?", (post_id,)).fetchone()
        return dict(row) if row else None


def _apply_post_override(post: Dict[str, Any], override: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not override:
        return post
    out = dict(post)
    for key in ("title", "body", "topic_id", "language"):
        v = override.get(key)
        if v is not None and str(v) != "":
            out[key] = v
    out["moderation_status"] = override.get("status")
    out["moderation_updated_at"] = override.get("updated_at")
    return out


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


def _read_recent_raw_jsonl_local(dataset: str, *, max_files: int = 200, max_records: int = 2000) -> List[Dict[str, Any]]:
    """Read recent raw JSONL records from local_seed/raw/<dataset>/.

    Best-effort utility for immediate UX correctness (showing newly written raw events
    before pipelines promote them).
    """
    try:
        repo_root = Path(__file__).resolve().parent.parent
        local_root = Path(os.getenv("LOCAL_SEED_DIR", str(repo_root / "local_seed")))
        base = local_root / "raw" / dataset
        if not base.exists():
            return []
        files = sorted(base.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:max_files]
        out: List[Dict[str, Any]] = []
        for p in files:
            try:
                for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                    if not line.strip():
                        continue
                    try:
                        out.append(json.loads(line))
                        if len(out) >= max_records:
                            return out
                    except Exception:
                        continue
            except Exception:
                continue
        return out
    except Exception:
        return []


def _read_recent_raw_jsonl_s3(dataset: str, *, max_files: int = 200, max_records: int = 2000) -> List[Dict[str, Any]]:
    """Read recent raw JSONL records from S3 raw/<dataset>/.

    Used to ensure UX is correct even when the configured backend (e.g., Databricks)
    does not yet reflect freshly written raw records.
    """
    if s3_client is None:
        return []
    try:
        prefix = f"raw/{dataset}/"
        resp = s3_client.list_objects_v2(Bucket=S3_BUCKET, Prefix=prefix, MaxKeys=max_files)
        contents = resp.get("Contents") or []
        # Prefer most recent objects.
        contents = sorted(contents, key=lambda o: o.get("LastModified") or datetime.min, reverse=True)[:max_files]
        out: List[Dict[str, Any]] = []
        for obj in contents:
            key = obj.get("Key")
            if not key:
                continue
            try:
                body = s3_client.get_object(Bucket=S3_BUCKET, Key=key)["Body"].read()
                text = body.decode("utf-8", errors="replace")
                for line in text.splitlines():
                    if not line.strip():
                        continue
                    try:
                        out.append(json.loads(line))
                        if len(out) >= max_records:
                            return out
                    except Exception:
                        continue
            except Exception:
                continue
        return out
    except Exception:
        return []


def _read_recent_raw_jsonl(dataset: str, *, max_files: int = 200, max_records: int = 2000) -> List[Dict[str, Any]]:
    # Prefer the same storage backend used for writes.
    if s3_client is not None:
        return _read_recent_raw_jsonl_s3(dataset, max_files=max_files, max_records=max_records)
    return _read_recent_raw_jsonl_local(dataset, max_files=max_files, max_records=max_records)


def _raw_comments_for_post(post_id: str, *, max_files: int = 200, max_records: int = 2000) -> List[Dict[str, Any]]:
    records = _read_recent_raw_jsonl("comments", max_files=max_files, max_records=max_records)
    out = [r for r in records if str(r.get("post_id") or "") == str(post_id)]
    # newest first for quick filtering, caller can sort
    return out


def _raw_metrics_overlay_for_posts(post_ids: List[str], *, max_files: int = 200, max_records: int = 5000) -> Dict[str, Dict[str, int]]:
    """Compute lightweight metrics overlays from recent raw JSONL.

    This makes UX consistent immediately after write endpoints (comments/engagement)
    even when the configured backend doesn't yet include these records.
    """
    wanted = {str(pid) for pid in post_ids if pid}
    if not wanted:
        return {}

    counts: Dict[str, Dict[str, int]] = {pid: {"views": 0, "upvotes": 0, "comments": 0} for pid in wanted}

    # Comments
    for c in _read_recent_raw_jsonl("comments", max_files=max_files, max_records=max_records):
        pid = str(c.get("post_id") or "")
        if pid in counts:
            counts[pid]["comments"] += 1

    # Engagement events
    for e in _read_recent_raw_jsonl("engagement_events", max_files=max_files, max_records=max_records):
        pid = str(e.get("post_id") or "")
        if pid not in counts:
            continue
        et = str(e.get("event_type") or "").lower()
        if et == "view":
            counts[pid]["views"] += 1
        elif et == "upvote":
            counts[pid]["upvotes"] += 1

    return counts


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


@app.get("/admin/users", response_model=List[AdminUserSummary], tags=["Admin"])
async def admin_list_users(
    q: Optional[str] = Query(default=None, min_length=1, max_length=200),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0, le=100000),
    _: str = Depends(_get_current_admin_email),
):
    _init_db()
    query = "SELECT id, email, phone, username, wilaya_id, created_at FROM users"
    params: List[Any] = []
    if q:
        query += " WHERE (LOWER(username) LIKE ? OR LOWER(email) LIKE ? OR phone LIKE ?)"
        like = f"%{q.strip().lower()}%"
        params.extend([like, like, f"%{q.strip()}%"])
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
    params.extend([int(limit), int(offset)])
    with _db_connect() as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
    out: List[AdminUserSummary] = []
    for r in rows:
        out.append(
            AdminUserSummary(
                id=r["id"],
                email=r["email"],
                phone=r["phone"],
                username=r["username"],
                wilaya_id=int(r["wilaya_id"]),
                created_at=datetime.fromisoformat(r["created_at"]),
            )
        )
    return out


@app.get("/admin/users/{user_id}", response_model=AdminUserSummary, tags=["Admin"])
async def admin_get_user(user_id: str, _: str = Depends(_get_current_admin_email)):
    _init_db()
    with _db_connect() as conn:
        r = conn.execute(
            "SELECT id, email, phone, username, wilaya_id, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if not r:
        raise HTTPException(status_code=404, detail="User not found")
    return AdminUserSummary(
        id=r["id"],
        email=r["email"],
        phone=r["phone"],
        username=r["username"],
        wilaya_id=int(r["wilaya_id"]),
        created_at=datetime.fromisoformat(r["created_at"]),
    )


@app.patch("/admin/users/{user_id}", response_model=AdminUserSummary, tags=["Admin"])
async def admin_update_user(
    user_id: str,
    payload: AdminUserUpdate,
    _: str = Depends(_get_current_admin_email),
):
    _init_db()
    updates: Dict[str, Any] = {}
    if payload.email is not None:
        updates["email"] = str(payload.email).strip().lower() if payload.email else None
    if payload.phone is not None:
        updates["phone"] = str(payload.phone).strip() if payload.phone else None
    if payload.username is not None:
        updates["username"] = str(payload.username).strip()
    if payload.wilaya_id is not None:
        updates["wilaya_id"] = int(payload.wilaya_id)
    if payload.password is not None:
        updates["password_hash"] = pwd_context.hash(payload.password)

    if not updates:
        return await admin_get_user(user_id, _)

    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    params = list(updates.values()) + [user_id]
    try:
        with _db_connect() as conn:
            cur = conn.execute(f"UPDATE users SET {set_clause} WHERE id = ?", tuple(params))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="User not found")
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Email/phone already exists")

    return await admin_get_user(user_id, _)


@app.get("/admin/posts", response_model=List[AdminPostSummary], tags=["Admin"])
async def admin_list_posts(
    q: Optional[str] = Query(default=None, min_length=1, max_length=200),
    page: int = Query(default=1, ge=1, le=100000),
    page_size: int = Query(default=20, ge=1, le=200),
    _: str = Depends(_get_current_admin_email),
):
    items, _total = DATA_BACKEND.get_feed(page=page, page_size=page_size, wilaya_id=None)

    out: List[AdminPostSummary] = []
    for row in items:
        post_id = str(row.get("post_id") or "")
        override = _get_post_override(post_id) if post_id else None
        merged = _apply_post_override(row, override)
        title = str(merged.get("title") or "")
        if q:
            needle = q.strip().lower()
            if needle not in title.lower() and needle not in str(merged.get("topic_id") or "").lower():
                continue
        out.append(
            AdminPostSummary(
                post_id=post_id,
                user_id=str(merged.get("user_id") or ""),
                title=title,
                created_at=str(merged.get("created_at") or ""),
                wilaya_id=int(merged.get("wilaya_id") or 16),
                topic_id=str(merged.get("topic_id") or "unknown"),
                language=str(merged.get("language") or "en"),
                moderation_status=str(merged.get("moderation_status") or "active"),
            )
        )
    return out


@app.patch("/admin/posts/{post_id}", tags=["Admin"])
async def admin_update_post(
    post_id: str,
    payload: AdminPostUpdate,
    admin_email: str = Depends(_get_current_admin_email),
):
    _init_db()
    existing = _get_post_override(post_id) or {}
    now = datetime.utcnow().isoformat()

    status = payload.moderation_status
    if status is not None:
        status = str(status).strip().lower()
        if status not in {"active", "hidden", "deleted"}:
            raise HTTPException(status_code=400, detail="Invalid moderation_status (active|hidden|deleted)")

    record = {
        "post_id": post_id,
        "title": payload.title if payload.title is not None else existing.get("title"),
        "body": payload.body if payload.body is not None else existing.get("body"),
        "topic_id": payload.topic_id if payload.topic_id is not None else existing.get("topic_id"),
        "language": payload.language if payload.language is not None else existing.get("language"),
        "status": status if status is not None else (existing.get("status") or "active"),
        "updated_at": now,
        "updated_by": admin_email,
    }

    with _db_connect() as conn:
        conn.execute(
            """
            INSERT INTO post_overrides (post_id, title, body, topic_id, language, status, updated_at, updated_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(post_id) DO UPDATE SET
                title=excluded.title,
                body=excluded.body,
                topic_id=excluded.topic_id,
                language=excluded.language,
                status=excluded.status,
                updated_at=excluded.updated_at,
                updated_by=excluded.updated_by
            """,
            (
                record["post_id"],
                record["title"],
                record["body"],
                record["topic_id"],
                record["language"],
                record["status"],
                record["updated_at"],
                record["updated_by"],
            ),
        )

    return {"success": True, "post_id": post_id, "moderation_status": record["status"], "updated_at": now}


@app.get("/admin/moderation/reports", response_model=List[ModerationReportItem], tags=["Admin"])
async def admin_list_reports(
    limit: int = Query(default=50, ge=1, le=500),
    _: str = Depends(_get_current_admin_email),
):
    _init_db()
    with _db_connect() as conn:
        rows = conn.execute(
            """
            SELECT post_id,
                   COUNT(1) AS reports,
                   MAX(created_at) AS last_reported_at
            FROM post_reports
            WHERE status = 'open'
            GROUP BY post_id
            ORDER BY last_reported_at DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()

        # Fetch last reason per post (small N)
        reasons: Dict[str, str] = {}
        for r in rows:
            pid = r["post_id"]
            rr = conn.execute(
                "SELECT reason FROM post_reports WHERE status = 'open' AND post_id = ? ORDER BY created_at DESC LIMIT 1",
                (pid,),
            ).fetchone()
            if rr:
                reasons[pid] = rr["reason"]

    out: List[ModerationReportItem] = []
    for r in rows:
        pid = str(r["post_id"])
        override = _get_post_override(pid) or {}
        moderation_status = str(override.get("status") or "active")
        post_title = None
        try:
            post = DATA_BACKEND.get_post(post_id=pid)
            if post:
                merged = _apply_post_override(post, override)
                post_title = str(merged.get("title") or "")
        except Exception:
            post_title = None

        out.append(
            ModerationReportItem(
                post_id=pid,
                reports=int(r["reports"]),
                last_reason=reasons.get(pid),
                last_reported_at=str(r["last_reported_at"] or ""),
                post_title=post_title,
                moderation_status=moderation_status,
            )
        )
    return out


@app.post("/admin/moderation/reports/{post_id}/resolve", tags=["Admin"])
async def admin_resolve_reports(
    post_id: str,
    _: str = Depends(_get_current_admin_email),
):
    _init_db()
    now = datetime.utcnow().isoformat()
    with _db_connect() as conn:
        conn.execute(
            "UPDATE post_reports SET status = 'resolved', resolved_at = ? WHERE post_id = ? AND status = 'open'",
            (now, post_id),
        )
    return {"success": True, "post_id": post_id, "resolved_at": now}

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


@app.patch("/users/me", response_model=User, tags=["Users"])
async def update_me(payload: UpdateMeRequest, user_id: str = Depends(_get_current_user_id)):
    """Allow a logged-in user to update their own profile fields."""
    _init_db()
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    email = str(payload.email).lower().strip() if payload.email else None
    phone = payload.phone.strip() if payload.phone else None

    if payload.email is not None and email:
        existing = _get_user_by_email(email)
        if existing and existing["id"] != user_id:
            raise HTTPException(status_code=400, detail="Email already registered")
    if payload.phone is not None and phone:
        if not PHONE_RE.match(phone):
            raise HTTPException(status_code=400, detail="Invalid phone format")
        existing = _get_user_by_phone(phone)
        if existing and existing["id"] != user_id:
            raise HTTPException(status_code=400, detail="Phone already registered")

    updates: Dict[str, Any] = {}
    if payload.email is not None:
        updates["email"] = email
    if payload.phone is not None:
        updates["phone"] = phone
    if payload.username is not None:
        updates["username"] = payload.username
    if payload.wilaya_id is not None:
        updates["wilaya_id"] = int(payload.wilaya_id)

    if updates:
        cols = ", ".join([f"{k} = ?" for k in updates.keys()])
        vals = list(updates.values())
        with _db_connect() as conn:
            conn.execute(f"UPDATE users SET {cols} WHERE id = ?", (*vals, user_id))

    updated = _get_user_by_id(user_id)
    if not updated:
        raise HTTPException(status_code=500, detail="Failed to update user")
    return User(**{k: v for k, v in updated.items() if k != "password_hash"})


@app.post("/users/me/change-password", tags=["Users"])
async def change_password(payload: ChangePasswordRequest, user_id: str = Depends(_get_current_user_id)):
    """Change password for the current user."""
    _init_db()
    user = _get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if not pwd_context.verify(payload.current_password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid current password")

    new_hash = pwd_context.hash(payload.new_password)
    with _db_connect() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
    return {"success": True}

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
    wilaya_id: Optional[int] = Query(None, ge=1, le=58),
    topic_id: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    admin_email: Optional[str] = Depends(_try_get_admin_email),
):
    """Get personalized feed.

    Reads curated + staged Iceberg tables via Databricks SQL when configured.
    Falls back to local_seed raw files in local dev.
    """
    # If caller is not admin, filter hidden/deleted posts via overrides.
    # To keep pagination usable, we may fetch additional pages until we have enough visible items.
    is_admin = admin_email is not None

    collected: List[Dict[str, Any]] = []
    total = 0
    fetch_page = page
    max_page_hops = 5
    while len(collected) < page_size and max_page_hops > 0:
        items, total = DATA_BACKEND.get_feed(
            page=fetch_page,
            page_size=page_size,
            wilaya_id=wilaya_id,
            topic_id=topic_id,
            user_id=user_id,
            q=q,
        )
        for row in items:
            post_id = str(row.get("post_id") or "")
            override = _get_post_override(post_id) if post_id else None
            status = str((override or {}).get("status") or "active").lower()
            if (not is_admin) and status in {"hidden", "deleted"}:
                continue
            collected.append(_apply_post_override(row, override))
            if len(collected) >= page_size:
                break
        fetch_page += 1
        max_page_hops -= 1

    out: List[FeedPostModel] = []

    # Overlay raw metrics for the posts we are returning.
    post_ids = [str(r.get("post_id") or "") for r in collected]
    raw_overlay = _raw_metrics_overlay_for_posts(post_ids)

    for row in collected:
        author = _author_for_user_id(str(row.get("user_id") or ""))
        reason_codes = row.get("reason_codes") or []
        if isinstance(reason_codes, str):
            # Sometimes comes back as a stringified array
            try:
                reason_codes = json.loads(reason_codes)
            except Exception:
                reason_codes = [reason_codes]

        base_metrics = row.get("metrics") or {"views": 0, "upvotes": 0, "comments": 0}
        pid = str(row.get("post_id") or "")
        overlay = raw_overlay.get(pid) or {"views": 0, "upvotes": 0, "comments": 0}
        metrics = {
            "views": max(int(base_metrics.get("views") or 0), int(overlay.get("views") or 0)),
            "upvotes": max(int(base_metrics.get("upvotes") or 0), int(overlay.get("upvotes") or 0)),
            "comments": max(int(base_metrics.get("comments") or 0), int(overlay.get("comments") or 0)),
        }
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
async def get_post(post_id: str, admin_email: Optional[str] = Depends(_try_get_admin_email)):
    post = DATA_BACKEND.get_post(post_id=post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    override = _get_post_override(post_id)
    status = str((override or {}).get("status") or "active").lower()
    if admin_email is None and status in {"hidden", "deleted"}:
        raise HTTPException(status_code=404, detail="Post not found")
    post = _apply_post_override(post, override)

    author = _author_for_user_id(str(post.get("user_id") or ""))
    base_metrics = post.get("metrics") or {"views": 0, "upvotes": 0, "comments": 0}
    overlay = _raw_metrics_overlay_for_posts([post_id]).get(str(post_id)) or {"views": 0, "upvotes": 0, "comments": 0}
    metrics = {
        "views": max(int(base_metrics.get("views") or 0), int(overlay.get("views") or 0)),
        "upvotes": max(int(base_metrics.get("upvotes") or 0), int(overlay.get("upvotes") or 0)),
        "comments": max(int(base_metrics.get("comments") or 0), int(overlay.get("comments") or 0)),
    }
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
    # Primary source: configured backend (curated/staged/etc)
    rows = DATA_BACKEND.get_comments(post_id=post_id)

    # Overlay: freshly written raw comments (local/S3) so UX stays consistent even
    # before pipelines promote the data into the backend.
    raw_rows = _raw_comments_for_post(post_id)

    merged: Dict[str, Dict[str, Any]] = {}
    for c in rows:
        cid = str(c.get("comment_id") or "")
        if not cid:
            continue
        merged[cid] = dict(c)
    for c in raw_rows:
        cid = str(c.get("comment_id") or "")
        if not cid:
            continue
        merged[cid] = dict(c)

    def _created_at(v: Dict[str, Any]) -> str:
        return str(v.get("created_at") or "")

    out: List[CommentModel] = []
    for c in sorted(merged.values(), key=_created_at):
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
    _init_db()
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

    # Also store in SQLite for immediate moderation queue visibility.
    try:
        with _db_connect() as conn:
            conn.execute(
                "INSERT INTO post_reports (id, post_id, user_id, reason, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    record["event_id"],
                    str(payload.post_id),
                    str(user["id"]),
                    str(payload.reason),
                    "open",
                    record["created_at"],
                ),
            )
    except Exception:
        # Non-fatal: raw event is still written for pipeline ingestion.
        pass
    return {"success": True}

# ============================================================================
# ADMIN ENDPOINTS
# ============================================================================

@app.get("/admin/stats", tags=["Admin"])
async def get_admin_stats(_: str = Depends(_get_current_admin_email)):
    """Get platform statistics"""
    _init_db()
    with _db_connect() as conn:
        users_count = conn.execute("SELECT COUNT(1) AS c FROM users").fetchone()["c"]
        moderation_queue = conn.execute(
            "SELECT COUNT(1) AS c FROM post_reports WHERE status = 'open'"
        ).fetchone()["c"]

    # Posts count comes from the data backend (Databricks/staged/S3 raw fallback).
    # We intentionally request a single row and use the backend's reported total.
    try:
        _, posts_total = DATA_BACKEND.get_feed(page=1, page_size=1)
        posts_count = int(posts_total)
    except Exception:
        posts_count = 0

    try:
        trending_count = len(DATA_BACKEND.get_trends(limit=100))
    except Exception:
        trending_count = 0

    return {
        "posts_count": int(posts_count),
        "users_count": int(users_count),
        "trending_count": int(trending_count),
        "moderation_queue": int(moderation_queue),
    }


@app.get("/admin/config", tags=["Admin"])
async def get_admin_config(_: str = Depends(_get_current_admin_email)):
    """Return sanitized runtime configuration for the admin Settings page."""
    airflow_available = bool(AIRFLOW and AIRFLOW.is_available())
    return {
        "data_backend": (os.getenv("ALGBLOGS_DATA_BACKEND") or "auto"),
        "s3_bucket": os.getenv("ALGBLOGS_S3_BUCKET"),
        "databricks_host": os.getenv("DATABRICKS_SERVER_HOSTNAME")
        or os.getenv("DATABRICKS_HOST")
        or os.getenv("ALGBLOGS_DATABRICKS_HOST"),
        "airflow_api_url": os.getenv("ALGBLOGS_AIRFLOW_API_URL")
        or os.getenv("AIRFLOW_API_URL")
        or "http://localhost:8080/api/v1",
        "airflow_available": airflow_available,
    }


@app.get("/admin/pipelines", tags=["Admin"])
async def list_pipelines(_: str = Depends(_get_current_admin_email)):
    """List available pipelines (Airflow DAGs when reachable)."""
    if AIRFLOW and AIRFLOW.is_available():
        try:
            dags = AIRFLOW.list_dags(limit=200)
            return {
                "pipelines": [
                    {
                        "pipeline_id": d.get("dag_id"),
                        "description": d.get("description"),
                        "is_paused": d.get("is_paused"),
                        "tags": d.get("tags") or [],
                        "source": "airflow",
                    }
                    for d in dags
                    if d.get("dag_id")
                ]
            }
        except Exception as e:
            # Common local failure: Airflow API auth backend not enabled.
            msg = str(e)
            if "401" in msg or "403" in msg:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Airflow API authentication failed (401/403). "
                        "If running the bundled Airflow stack, set AIRFLOW__API__AUTH_BACKENDS=airflow.api.auth.backend.basic_auth "
                        "and restart Airflow."
                    ),
                )
            raise

    # Fallback: known logical DAG ids present in this repo.
    return {
        "pipelines": [
            {
                "pipeline_id": "algblogs_daily_batch_pipeline",
                "description": "Daily batch pipeline (raw→staged→enrichment→curated)",
                "is_paused": False,
                "tags": ["fallback"],
                "source": "fallback",
            },
            {
                "pipeline_id": "algblogs_backfill_pipeline",
                "description": "Backfill historical days",
                "is_paused": False,
                "tags": ["fallback"],
                "source": "fallback",
            },
        ]
    }

@app.post("/admin/pipelines/trigger", tags=["Admin"])
async def trigger_pipeline(
    pipeline_name: str = Body(...),
    params: Optional[Dict[str, Any]] = Body(None),
    _: str = Depends(_get_current_admin_email),
):
    """Trigger a data pipeline (Airflow DAG run when Airflow is reachable)."""

    alias = {
        "daily_batch_pipeline": "algblogs_daily_batch_pipeline",
        "backfill_pipeline": "algblogs_backfill_pipeline",
    }
    dag_id = alias.get(pipeline_name, pipeline_name)

    if AIRFLOW and AIRFLOW.is_available():
        try:
            run = AIRFLOW.trigger_dag(dag_id=dag_id, conf=params or {})
            return {
                "success": True,
                "message": f"Pipeline '{dag_id}' triggered",
                "run_id": run.get("dag_run_id") or run.get("run_id") or str(uuid.uuid4()),
            }
        except Exception as e:
            msg = str(e)
            if "401" in msg or "403" in msg:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Airflow API authentication failed (401/403). "
                        "Enable Basic Auth for Airflow's REST API (AIRFLOW__API__AUTH_BACKENDS=airflow.api.auth.backend.basic_auth) "
                        "or configure valid credentials via ALGBLOGS_AIRFLOW_USERNAME/ALGBLOGS_AIRFLOW_PASSWORD."
                    ),
                )
            raise HTTPException(status_code=500, detail=f"Failed to trigger Airflow DAG: {e}")

    return {"success": True, "message": f"Pipeline '{dag_id}' triggered (fallback)", "run_id": str(uuid.uuid4())}

@app.get("/admin/pipelines/runs", tags=["Admin"])
async def get_pipeline_runs(
    limit: int = Query(10, ge=1, le=100),
    _: str = Depends(_get_current_admin_email),
):
    """Get recent pipeline runs"""
    if AIRFLOW and AIRFLOW.is_available():
        try:
            dags = AIRFLOW.list_dags(limit=50)
        except Exception:
            dags = []

        all_runs: List[Dict[str, Any]] = []
        for d in dags:
            dag_id = str(d.get("dag_id") or "")
            if not dag_id:
                continue
            try:
                runs = AIRFLOW.list_dag_runs(dag_id=dag_id, limit=min(limit, 25))
                for r in runs:
                    all_runs.append(
                        {
                            "run_id": r.get("dag_run_id") or r.get("run_id"),
                            "pipeline_name": dag_id,
                            "status": str(r.get("state") or "").upper(),
                            "start_time": r.get("start_date") or r.get("execution_date") or "",
                            "duration_seconds": 0,
                        }
                    )
            except Exception:
                continue

        all_runs = sorted(all_runs, key=lambda x: str(x.get("start_time") or ""), reverse=True)[:limit]
        return {"runs": all_runs}

    runs = DATA_BACKEND.get_pipeline_runs(limit=limit)
    return {"runs": runs}


@app.get("/admin/pipelines/{pipeline_id}/runs", tags=["Admin"])
async def get_pipeline_runs_for_pipeline(
    pipeline_id: str,
    limit: int = Query(25, ge=1, le=200),
    _: str = Depends(_get_current_admin_email),
):
    if not (AIRFLOW and AIRFLOW.is_available()):
        return {"runs": []}
    try:
        runs = AIRFLOW.list_dag_runs(dag_id=pipeline_id, limit=limit)
        out = []
        for r in runs:
            out.append(
                {
                    "run_id": r.get("dag_run_id") or r.get("run_id"),
                    "pipeline_name": pipeline_id,
                    "status": str(r.get("state") or "").upper(),
                    "start_time": r.get("start_date") or r.get("execution_date") or "",
                    "end_time": r.get("end_date") or "",
                }
            )
        return {"runs": out}
    except Exception as e:
        msg = str(e)
        if "401" in msg or "403" in msg:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Airflow API authentication failed (401/403). "
                    "Enable Basic Auth for Airflow's REST API and restart Airflow."
                ),
            )
        raise HTTPException(status_code=500, detail=f"Failed to fetch Airflow DAG runs: {e}")


@app.get("/admin/pipelines/{pipeline_id}/runs/{run_id}", tags=["Admin"])
async def get_pipeline_run_detail(
    pipeline_id: str,
    run_id: str,
    _: str = Depends(_get_current_admin_email),
):
    if not (AIRFLOW and AIRFLOW.is_available()):
        raise HTTPException(status_code=503, detail="Airflow not available")
    try:
        run = AIRFLOW.get_dag_run(dag_id=pipeline_id, dag_run_id=run_id)
        tasks = AIRFLOW.list_task_instances(dag_id=pipeline_id, dag_run_id=run_id)
        return {"run": run, "tasks": tasks}
    except Exception as e:
        msg = str(e)
        if "401" in msg or "403" in msg:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Airflow API authentication failed (401/403). "
                    "Enable Basic Auth for Airflow's REST API and restart Airflow."
                ),
            )
        raise HTTPException(status_code=500, detail=f"Failed to fetch run details: {e}")


@app.get("/admin/pipelines/{pipeline_id}/runs/{run_id}/tasks/{task_id}/logs", tags=["Admin"])
async def get_pipeline_task_log(
    pipeline_id: str,
    run_id: str,
    task_id: str,
    try_number: int = Query(1, ge=1, le=1000),
    _: str = Depends(_get_current_admin_email),
):
    if not (AIRFLOW and AIRFLOW.is_available()):
        raise HTTPException(status_code=503, detail="Airflow not available")
    try:
        content = AIRFLOW.get_task_log(
            dag_id=pipeline_id,
            dag_run_id=run_id,
            task_id=task_id,
            try_number=try_number,
        )
        # Avoid returning huge payloads to the browser.
        max_chars = 20000
        if len(content) > max_chars:
            content = content[-max_chars:]
        return {"task_id": task_id, "try_number": try_number, "content": content}
    except Exception as e:
        msg = str(e)
        if "401" in msg or "403" in msg:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Airflow API authentication failed (401/403). "
                    "Enable Basic Auth for Airflow's REST API and restart Airflow."
                ),
            )
        raise HTTPException(status_code=500, detail=f"Failed to fetch task log: {e}")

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
