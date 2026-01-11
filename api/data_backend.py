from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
import json
import os
import uuid
from urllib.parse import urlparse


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _today_utc_iso() -> str:
    return _utc_now().date().isoformat()


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except Exception:
        return default


def _row_dicts(cursor) -> List[Dict[str, Any]]:
    columns = [c[0] for c in cursor.description]
    rows = cursor.fetchall()
    return [dict(zip(columns, row)) for row in rows]


class DataBackend:
    """Backend used by the API to read/write product data.

    Two modes:
    - Databricks SQL (real Iceberg tables via UC)
    - local_seed fallback (dev/offline)
    """

    def get_feed(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int] = None,
        for_date: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        raise NotImplementedError

    def get_trends(
        self,
        *,
        wilaya_id: Optional[int] = None,
        limit: int = 20,
        for_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def get_post(self, *, post_id: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    def get_comments(self, *, post_id: str) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def create_post(self, *, user: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError

    def create_comment(
        self,
        *,
        user: Dict[str, Any],
        post_id: str,
        body: str,
    ) -> Dict[str, Any]:
        raise NotImplementedError

    def create_engagement_event(
        self,
        *,
        user: Dict[str, Any],
        post_id: str,
        event_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError

    def get_pipeline_runs(self, *, limit: int = 20) -> List[Dict[str, Any]]:
        raise NotImplementedError


@dataclass
class DatabricksSqlConfig:
    server_hostname: str
    http_path: str
    access_token: str


class DatabricksSqlBackend(DataBackend):
    def __init__(self, config: DatabricksSqlConfig):
        self._config = config

    def _connect(self):
        import importlib

        sql = importlib.import_module("databricks.sql")
        return sql.connect(
            server_hostname=self._config.server_hostname,
            http_path=self._config.http_path,
            access_token=self._config.access_token,
        )

    def _query(self, sql_text: str, params: Sequence[Any] | None = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql_text, params or ())
                if cursor.description is None:
                    return []
                return _row_dicts(cursor)

    def get_feed(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int] = None,
        for_date: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        feed_date = for_date or _today_utc_iso()
        offset = max(page - 1, 0) * page_size

        where_parts = ["f.date = ?"]
        params: List[Any] = [feed_date]

        # Very rough segment mapping: if wilaya_id is provided, use it as the segment key prefix.
        # The pipeline segment_id is documented as "wilaya_id:interest_cluster".
        if wilaya_id is not None:
            where_parts.append("f.segment_id LIKE ?")
            params.append(f"{wilaya_id}:%")

        where_sql = " AND ".join(where_parts)

        total_row = self._query(
            f"""
            SELECT COUNT(1) AS total
            FROM algblogs_catalog.curated.feed_candidates_daily f
            WHERE {where_sql}
            """,
            params,
        )
        total = _safe_int(total_row[0]["total"], 0) if total_row else 0

        items = self._query(
            f"""
            SELECT
              f.post_id,
              f.rank,
              f.reason_codes,
              (f.base_score + f.trend_score + f.geo_weight + f.emotion_balance + f.freshness_score) AS feed_score,
              p.user_id,
              CAST(p.created_at AS STRING) AS created_at,
              p.wilaya_id,
              p.topic_id,
              p.language,
              p.title,
              p.body
            FROM algblogs_catalog.curated.feed_candidates_daily f
            JOIN algblogs_catalog.staged.posts_clean p
              ON f.post_id = p.post_id
            WHERE {where_sql}
            ORDER BY f.rank ASC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        )

        post_ids = [r["post_id"] for r in items]
        metrics_by_post = self._get_metrics(post_ids)

        for row in items:
            metrics = metrics_by_post.get(row["post_id"], {"views": 0, "upvotes": 0, "comments": 0})
            row["metrics"] = metrics
        return items, total

    def _get_metrics(self, post_ids: List[str]) -> Dict[str, Dict[str, int]]:
        if not post_ids:
            return {}

        placeholders = ",".join(["?"] * len(post_ids))

        views = self._query(
            f"""
            SELECT post_id, COUNT(1) AS views
            FROM algblogs_catalog.staged.engagement_clean
            WHERE event_type = 'view' AND post_id IN ({placeholders})
            GROUP BY post_id
            """,
            post_ids,
        )
        upvotes = self._query(
            f"""
            SELECT post_id, COUNT(1) AS upvotes
            FROM algblogs_catalog.staged.engagement_clean
            WHERE event_type = 'upvote' AND post_id IN ({placeholders})
            GROUP BY post_id
            """,
            post_ids,
        )
        comments = self._query(
            f"""
            SELECT post_id, COUNT(1) AS comments
            FROM algblogs_catalog.staged.comments_clean
            WHERE post_id IN ({placeholders})
            GROUP BY post_id
            """,
            post_ids,
        )

        out: Dict[str, Dict[str, int]] = {pid: {"views": 0, "upvotes": 0, "comments": 0} for pid in post_ids}
        for row in views:
            out[row["post_id"]]["views"] = _safe_int(row["views"], 0)
        for row in upvotes:
            out[row["post_id"]]["upvotes"] = _safe_int(row["upvotes"], 0)
        for row in comments:
            out[row["post_id"]]["comments"] = _safe_int(row["comments"], 0)
        return out

    def get_trends(
        self,
        *,
        wilaya_id: Optional[int] = None,
        limit: int = 20,
        for_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        trends_date = for_date or _today_utc_iso()

        where_parts = ["date = ?"]
        params: List[Any] = [trends_date]
        if wilaya_id is not None:
            where_parts.append("(wilaya_id = ? OR wilaya_id IS NULL)")
            params.append(wilaya_id)

        where_sql = " AND ".join(where_parts)
        rows = self._query(
            f"""
            SELECT
              topic_id,
              trend_score,
              trend_type,
              post_count,
              wilaya_id
            FROM algblogs_catalog.curated.topic_trends_daily
            WHERE {where_sql}
            ORDER BY trend_score DESC
            LIMIT ?
            """,
            [*params, limit],
        )
        for r in rows:
            r["topic_name"] = r.get("topic_id")
        return rows

    def get_post(self, *, post_id: str) -> Optional[Dict[str, Any]]:
        rows = self._query(
            """
            SELECT
              post_id,
              user_id,
              title,
              body,
              CAST(created_at AS STRING) AS created_at,
              wilaya_id,
              topic_id,
              language
            FROM algblogs_catalog.staged.posts_clean
            WHERE post_id = ?
            LIMIT 1
            """,
            [post_id],
        )
        if not rows:
            return None
        post = rows[0]
        post["metrics"] = self._get_metrics([post_id]).get(post_id, {"views": 0, "upvotes": 0, "comments": 0})
        return post

    def get_comments(self, *, post_id: str) -> List[Dict[str, Any]]:
        rows = self._query(
            """
            SELECT
              comment_id,
              post_id,
              user_id,
              body,
              CAST(created_at AS STRING) AS created_at
            FROM algblogs_catalog.staged.comments_clean
            WHERE post_id = ?
            ORDER BY created_at ASC
            """,
            [post_id],
        )
        return rows

    def create_post(self, *, user: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
        # API writes raw events; pipeline will pick up.
        raise NotImplementedError("Writes should go to raw storage; use LocalSeedBackend or S3 writer.")

    def create_comment(self, *, user: Dict[str, Any], post_id: str, body: str) -> Dict[str, Any]:
        raise NotImplementedError("Writes should go to raw storage; use LocalSeedBackend or S3 writer.")

    def create_engagement_event(
        self,
        *,
        user: Dict[str, Any],
        post_id: str,
        event_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError("Writes should go to raw storage; use LocalSeedBackend or S3 writer.")

        def get_pipeline_runs(self, *, limit: int = 20) -> List[Dict[str, Any]]:
                rows = self._query(
                        """
                        SELECT
                            run_id,
                            pipeline_name,
                            status,
                            CAST(start_time AS STRING) AS start_time,
                            CASE
                                WHEN end_time IS NULL THEN NULL
                                ELSE (unix_timestamp(end_time) - unix_timestamp(start_time))
                            END AS duration_seconds
                        FROM algblogs_catalog.metadata.pipeline_runs
                        ORDER BY start_time DESC
                        LIMIT ?
                        """,
                        [limit],
                )
                return rows


class LocalSeedBackend(DataBackend):
    def __init__(self, root: Path):
        self._root = root

    def _iter_jsonl(self, folder: Path) -> Iterable[Dict[str, Any]]:
        if not folder.exists():
            return
        for p in folder.rglob("*.jsonl"):
            try:
                for line in p.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    yield json.loads(line)
            except Exception:
                continue

    def _write_single_jsonl(self, folder: Path, record: Dict[str, Any]) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        key = f"{_utc_now().strftime('%Y%m%dT%H%M%S')}_{uuid.uuid4().hex}.jsonl"
        (folder / key).write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")

    def get_feed(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int] = None,
        for_date: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        # Best-effort: return raw posts sorted by created_at desc.
        posts = list(self._iter_jsonl(self._root / "raw" / "posts"))
        if wilaya_id is not None:
            posts = [p for p in posts if _safe_int(p.get("wilaya_id"), -1) == wilaya_id]

        def _created(v: Any) -> float:
            try:
                return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
            except Exception:
                return 0.0

        posts.sort(key=lambda p: _created(p.get("created_at")), reverse=True)
        total = len(posts)
        start = max(page - 1, 0) * page_size
        end = start + page_size
        items: List[Dict[str, Any]] = []
        for p in posts[start:end]:
            items.append(
                {
                    "post_id": p.get("post_id"),
                    "user_id": p.get("user_id"),
                    "title": p.get("title"),
                    "body": p.get("body"),
                    "created_at": p.get("created_at"),
                    "wilaya_id": p.get("wilaya_id"),
                    "topic_id": p.get("topic_id"),
                    "language": p.get("language"),
                    "feed_score": 0.0,
                    "reason_codes": ["local_seed"],
                    "metrics": {"views": 0, "upvotes": 0, "comments": 0},
                }
            )
        return items, total

    def get_trends(
        self,
        *,
        wilaya_id: Optional[int] = None,
        limit: int = 20,
        for_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        # Simple frequency-based trends from raw posts.
        posts = list(self._iter_jsonl(self._root / "raw" / "posts"))
        if wilaya_id is not None:
            posts = [p for p in posts if _safe_int(p.get("wilaya_id"), -1) == wilaya_id]

        counts: Dict[str, int] = {}
        for p in posts:
            tid = p.get("topic_id") or "unknown"
            counts[str(tid)] = counts.get(str(tid), 0) + 1

        ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:limit]
        return [
            {
                "topic_id": tid,
                "topic_name": tid,
                "trend_score": float(c),
                "trend_type": "organic",
                "post_count": c,
                "wilaya_id": wilaya_id,
            }
            for tid, c in ranked
        ]

    def get_post(self, *, post_id: str) -> Optional[Dict[str, Any]]:
        for p in self._iter_jsonl(self._root / "raw" / "posts"):
            if str(p.get("post_id")) == post_id:
                return {
                    "post_id": p.get("post_id"),
                    "user_id": p.get("user_id"),
                    "title": p.get("title"),
                    "body": p.get("body"),
                    "created_at": p.get("created_at"),
                    "wilaya_id": p.get("wilaya_id"),
                    "topic_id": p.get("topic_id"),
                    "language": p.get("language"),
                    "metrics": {"views": 0, "upvotes": 0, "comments": 0},
                }
        return None

    def get_comments(self, *, post_id: str) -> List[Dict[str, Any]]:
        comments = [c for c in self._iter_jsonl(self._root / "raw" / "comments") if str(c.get("post_id")) == post_id]
        comments.sort(key=lambda c: str(c.get("created_at") or ""))
        return [
            {
                "comment_id": c.get("comment_id"),
                "post_id": c.get("post_id"),
                "user_id": c.get("user_id"),
                "body": c.get("body"),
                "created_at": c.get("created_at"),
            }
            for c in comments
        ]

    def create_post(self, *, user: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
        post_id = f"post_{uuid.uuid4().hex[:12]}"
        created_at = _utc_now().isoformat()
        record = {
            "post_id": post_id,
            "user_id": user["id"],
            "created_at": created_at,
            "wilaya_id": user.get("wilaya_id"),
            "title": payload.get("title"),
            "body": payload.get("body"),
            "topic_id": payload.get("topic_id"),
            "language": payload.get("language"),
            "source": "api",
        }
        self._write_single_jsonl(self._root / "raw" / "posts", record)
        return record

    def create_comment(self, *, user: Dict[str, Any], post_id: str, body: str) -> Dict[str, Any]:
        comment_id = f"comment_{uuid.uuid4().hex[:12]}"
        created_at = _utc_now().isoformat()
        record = {
            "comment_id": comment_id,
            "post_id": post_id,
            "user_id": user["id"],
            "created_at": created_at,
            "wilaya_id": user.get("wilaya_id"),
            "body": body,
            "language": "ar",
            "source": "api",
        }
        self._write_single_jsonl(self._root / "raw" / "comments", record)
        return record

    def create_engagement_event(
        self,
        *,
        user: Dict[str, Any],
        post_id: str,
        event_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        event_id = f"evt_{uuid.uuid4().hex[:12]}"
        created_at = _utc_now().isoformat()
        record = {
            "event_id": event_id,
            "event_type": event_type,
            "post_id": post_id,
            "user_id": user["id"],
            "created_at": created_at,
            "wilaya_id": user.get("wilaya_id"),
            "metadata": metadata or {},
            "source": "api",
        }
        self._write_single_jsonl(self._root / "raw" / "engagement_events", record)
        return record

    def get_pipeline_runs(self, *, limit: int = 20) -> List[Dict[str, Any]]:
        # No local metadata pipeline runs currently.
        return []


def build_backend() -> DataBackend:
    backend = (os.getenv("ALGBLOGS_DATA_BACKEND") or "").strip().lower()

    # Defaults: prefer local_seed when present.
    repo_root = Path(__file__).resolve().parents[1]
    local_seed_root = repo_root / "local_seed"

    if backend in {"databricks", "databricks_sql", "sql"}:
        host = os.getenv("DATABRICKS_SERVER_HOSTNAME") or os.getenv("ALGBLOGS_DATABRICKS_HOST")
        if not host:
            raw_host = os.getenv("DATABRICKS_HOST")
            if raw_host:
                parsed = urlparse(raw_host)
                host = parsed.netloc or parsed.path
        http_path = os.getenv("DATABRICKS_HTTP_PATH") or os.getenv("ALGBLOGS_DATABRICKS_HTTP_PATH")
        token = os.getenv("DATABRICKS_TOKEN") or os.getenv("DATABRICKS_ACCESS_TOKEN") or os.getenv("ALGBLOGS_DATABRICKS_TOKEN")
        if not host or not http_path or not token:
            raise RuntimeError(
                "Databricks backend selected but missing DATABRICKS_SERVER_HOSTNAME, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN"
            )
        return DatabricksSqlBackend(DatabricksSqlConfig(server_hostname=host, http_path=http_path, access_token=token))

    if backend in {"local_seed", "local", "seed"} or local_seed_root.exists():
        return LocalSeedBackend(local_seed_root)

    # Fallback to local_seed anyway (empty feed/trends is better than random mock data).
    return LocalSeedBackend(local_seed_root)
