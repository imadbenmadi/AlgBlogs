from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime, timezone
import io
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
import json
import os
import sys
import uuid
from urllib.parse import urlparse


# Allow importing shared modules (e.g., schemas/) when running with cwd=api.
REPO_ROOT = str(Path(__file__).resolve().parents[1])
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

try:
    from schemas.staged.posts_clean_schema import POSTS_CLEAN_COLUMNS
except Exception:
    POSTS_CLEAN_COLUMNS = None

STAGED_POST_API_COLUMNS = ["post_id", "user_id", "wilaya_id", "topic_id", "language", "title", "body"]
if isinstance(POSTS_CLEAN_COLUMNS, list) and POSTS_CLEAN_COLUMNS:
    STAGED_POST_API_COLUMNS = [c for c in STAGED_POST_API_COLUMNS if c in POSTS_CLEAN_COLUMNS]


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
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        q: Optional[str] = None,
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

    def get_emotion_analytics(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def get_community_health(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        raise NotImplementedError


@dataclass
class DatabricksSqlConfig:
    server_hostname: str
    http_path: str
    access_token: str


class DatabricksSqlBackend(DataBackend):
    def __init__(self, config: DatabricksSqlConfig):
        self._config = config
        self._s3 = None
        self._s3_bucket = os.getenv("ALGBLOGS_S3_BUCKET", "algblogs-lakehouse-prod")
        self._s3_region = os.getenv("AWS_REGION", "eu-central-1")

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

    def _attach_ai_metadata(self, rows: List[Dict[str, Any]], *, for_date: Optional[str] = None) -> None:
        """Best-effort enrichment for API responses.

        Attaches:
        - emotion_scores (from enriched.posts_enriched)
        - moderation_decision (from curated.moderation_flags)

        No-ops when tables are missing.
        """
        if not rows:
            return

        post_ids = [str(r.get("post_id") or "") for r in rows if str(r.get("post_id") or "")]
        if not post_ids:
            return

        placeholders = ",".join(["?"] * len(post_ids))

        enriched_posts = "algblogs_catalog.enriched.posts_enriched"
        if self._table_exists(enriched_posts):
            try:
                emo_rows = self._query(
                    f"""
                    WITH latest AS (
                      SELECT
                        post_id,
                        anger,
                        joy,
                        fear,
                        sadness,
                        neutral,
                        ROW_NUMBER() OVER (PARTITION BY post_id ORDER BY date DESC) AS rn
                      FROM {enriched_posts}
                      WHERE post_id IN ({placeholders})
                    )
                    SELECT post_id, anger, joy, fear, sadness, neutral
                    FROM latest
                    WHERE rn = 1
                    """,
                    post_ids,
                )
                emo_by_post = {
                    str(r.get("post_id")): {
                        "anger": float(r.get("anger") or 0.0),
                        "joy": float(r.get("joy") or 0.0),
                        "fear": float(r.get("fear") or 0.0),
                        "sadness": float(r.get("sadness") or 0.0),
                        "neutral": float(r.get("neutral") or 1.0),
                    }
                    for r in emo_rows
                    if r.get("post_id") is not None
                }
                for r in rows:
                    pid = str(r.get("post_id") or "")
                    if pid in emo_by_post:
                        r["emotion_scores"] = emo_by_post[pid]
            except Exception:
                pass

        moderation_flags = "algblogs_catalog.curated.moderation_flags"
        if self._table_exists(moderation_flags):
            try:
                date_filter = ""
                params: List[Any] = []
                if for_date:
                    date_filter = "AND date <= ?"
                    params.append(for_date)
                mod_rows = self._query(
                    f"""
                    WITH latest AS (
                      SELECT
                        content_id,
                        decision,
                        ROW_NUMBER() OVER (PARTITION BY content_id ORDER BY date DESC, created_at DESC) AS rn
                      FROM {moderation_flags}
                      WHERE content_type = 'post'
                        AND content_id IN ({placeholders})
                        {date_filter}
                    )
                    SELECT content_id, decision
                    FROM latest
                    WHERE rn = 1
                    """,
                    [*post_ids, *params],
                )
                decision_by_post = {
                    str(r.get("content_id")): str(r.get("decision") or "") for r in mod_rows if r.get("content_id") is not None
                }
                for r in rows:
                    pid = str(r.get("post_id") or "")
                    if pid in decision_by_post:
                        r["moderation_decision"] = decision_by_post[pid]
            except Exception:
                pass

    def _table_exists(self, full_name: str) -> bool:
        """Best-effort existence check for a fully-qualified table name."""
        parts = [p.strip("`") for p in full_name.split(".")]
        if len(parts) != 3:
            return False

        catalog, schema, table = parts
        try:
            rows = self._query(
                f"SHOW TABLES IN `{catalog}`.`{schema}` LIKE ?",
                [table],
            )
            return any(
                str(r.get("tableName") or r.get("table_name") or "").lower() == table.lower() for r in rows
            )
        except Exception:
            return False

    def _get_s3_client(self):
        if self._s3 is not None:
            return self._s3

        try:
            import boto3  # type: ignore

            aws_access_key_id = os.getenv("AWS_ACCESS_KEY_ID")
            aws_secret_access_key = os.getenv("AWS_SECRET_ACCESS_KEY")
            kwargs: Dict[str, Any] = {"region_name": self._s3_region}
            if aws_access_key_id and aws_secret_access_key:
                kwargs.update(
                    {
                        "aws_access_key_id": aws_access_key_id,
                        "aws_secret_access_key": aws_secret_access_key,
                    }
                )
            self._s3 = boto3.client("s3", **kwargs)
            return self._s3
        except Exception:
            self._s3 = None
            return None

    def _read_s3_jsonl_records(self, prefix: str, *, max_objects: int = 5, max_records: int = 50000) -> List[Dict[str, Any]]:
        s3 = self._get_s3_client()
        if s3 is None:
            return []

        try:
            resp = s3.list_objects_v2(Bucket=self._s3_bucket, Prefix=prefix)
            contents = resp.get("Contents") or []
            contents = sorted(contents, key=lambda x: x.get("LastModified"), reverse=True)
        except Exception:
            return []

        out: List[Dict[str, Any]] = []
        for obj in contents[:max_objects]:
            key = obj.get("Key")
            if not key:
                continue
            try:
                body = s3.get_object(Bucket=self._s3_bucket, Key=key)["Body"].read()
                # JSONL is UTF-8; tolerate BOM/oddities.
                text = body.decode("utf-8", errors="replace")
                for line in io.StringIO(text):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        continue
                    if len(out) >= max_records:
                        return out
            except Exception:
                continue
        return out

    def _feed_from_s3_raw(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int],
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        q: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        records = self._read_s3_jsonl_records("raw/posts/", max_objects=10, max_records=200000)
        if wilaya_id is not None:
            records = [r for r in records if _safe_int(r.get("wilaya_id"), -1) == wilaya_id]

        if topic_id is not None:
            records = [r for r in records if str(r.get("topic_id") or "") == str(topic_id)]

        if user_id is not None:
            records = [r for r in records if str(r.get("user_id") or "") == str(user_id)]

        if q:
            ql = str(q).lower()
            records = [
                r
                for r in records
                if ql in str(r.get("title") or "").lower() or ql in str(r.get("body") or "").lower()
            ]

        records = sorted(records, key=lambda r: str(r.get("created_at") or ""), reverse=True)
        total = len(records)
        offset = max(page - 1, 0) * page_size
        page_rows = records[offset : offset + page_size]

        post_ids = [str(r.get("post_id") or r.get("id") or "") for r in page_rows]
        metrics_by_post = self._metrics_from_s3_raw(post_ids)

        items: List[Dict[str, Any]] = []
        for r in page_rows:
            pid = str(r.get("post_id") or r.get("id") or "")
            items.append(
                {
                    "post_id": pid,
                    "user_id": r.get("user_id"),
                    "created_at": r.get("created_at"),
                    "wilaya_id": r.get("wilaya_id"),
                    "topic_id": r.get("topic_id"),
                    "language": r.get("language"),
                    "title": r.get("title"),
                    "body": r.get("body"),
                    "feed_score": 0.0,
                    "reason_codes": ["s3_raw_fallback"],
                    "metrics": metrics_by_post.get(pid, {"views": 0, "upvotes": 0, "comments": 0}),
                }
            )
        return items, total

    def _metrics_from_s3_raw(self, post_ids: List[str]) -> Dict[str, Dict[str, int]]:
        ids = {str(pid) for pid in post_ids if str(pid)}
        if not ids:
            return {}

        views: Dict[str, int] = {pid: 0 for pid in ids}
        up: Dict[str, int] = {pid: 0 for pid in ids}
        down: Dict[str, int] = {pid: 0 for pid in ids}
        comments: Dict[str, int] = {pid: 0 for pid in ids}

        events = self._read_s3_jsonl_records("raw/engagement_events/", max_objects=25, max_records=200000)
        for e in events:
            pid = str(e.get("post_id") or "")
            if pid not in ids:
                continue
            et = str(e.get("event_type") or "")
            if et == "view":
                views[pid] = views.get(pid, 0) + 1
            elif et == "upvote":
                up[pid] = up.get(pid, 0) + 1
            elif et == "downvote":
                down[pid] = down.get(pid, 0) + 1

        comment_records = self._read_s3_jsonl_records("raw/comments/", max_objects=25, max_records=200000)
        for c in comment_records:
            pid = str(c.get("post_id") or "")
            if pid not in ids:
                continue
            comments[pid] = comments.get(pid, 0) + 1

        out: Dict[str, Dict[str, int]] = {}
        for pid in ids:
            net_up = max(up.get(pid, 0) - down.get(pid, 0), 0)
            out[pid] = {
                "views": int(views.get(pid, 0)),
                "upvotes": int(net_up),
                "comments": int(comments.get(pid, 0)),
            }
        return out

    def _get_post_from_s3_raw(self, post_id: str) -> Optional[Dict[str, Any]]:
        records = self._read_s3_jsonl_records("raw/posts/", max_objects=25, max_records=200000)
        for r in records:
            rid = str(r.get("post_id") or r.get("id") or "")
            if rid == post_id:
                metrics = self._metrics_from_s3_raw([rid]).get(rid, {"views": 0, "upvotes": 0, "comments": 0})
                return {
                    "post_id": rid,
                    "user_id": r.get("user_id"),
                    "title": r.get("title"),
                    "body": r.get("body"),
                    "created_at": r.get("created_at"),
                    "wilaya_id": r.get("wilaya_id"),
                    "topic_id": r.get("topic_id"),
                    "language": r.get("language"),
                    "metrics": metrics,
                    "reason_codes": ["s3_raw_fallback"],
                }
        return None

    def get_post(self, *, post_id: str) -> Optional[Dict[str, Any]]:
        staged_posts = "algblogs_catalog.staged.posts_clean"

        staged_select_cols = ",\n                  ".join(STAGED_POST_API_COLUMNS)
        rows = self._query(
            f"""
            SELECT
              {staged_select_cols},
              CAST(created_at AS STRING) AS created_at
            FROM {staged_posts}
            WHERE post_id = ?
            LIMIT 1
            """,
            [post_id],
        )

        if not rows:
            return self._get_post_from_s3_raw(post_id)

        post = rows[0]
        metrics_by_post = self._get_metrics([post_id])
        post["metrics"] = metrics_by_post.get(post_id, {"views": 0, "upvotes": 0, "comments": 0})
        post["reason_codes"] = ["staged_lookup"]

        self._attach_ai_metadata([post], for_date=_today_utc_iso())
        return post

    def _get_comments_from_s3_raw(self, post_id: str) -> List[Dict[str, Any]]:
        records = self._read_s3_jsonl_records("raw/comments/", max_objects=25, max_records=200000)
        out: List[Dict[str, Any]] = []
        for r in records:
            if str(r.get("post_id") or "") != post_id:
                continue
            out.append(
                {
                    "comment_id": r.get("comment_id") or r.get("id"),
                    "post_id": r.get("post_id"),
                    "user_id": r.get("user_id"),
                    "body": r.get("body"),
                    "created_at": r.get("created_at"),
                }
            )
        out.sort(key=lambda x: str(x.get("created_at") or ""))
        return out

    def get_feed(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int] = None,
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        q: Optional[str] = None,
        for_date: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        feed_date = for_date or _today_utc_iso()
        offset = max(page - 1, 0) * page_size

        curated_feed = "algblogs_catalog.curated.feed_candidates_daily"
        staged_posts = "algblogs_catalog.staged.posts_clean"

        # If curated feed table isn't present yet, fall back to staged posts.
        if not self._table_exists(curated_feed):
            where_parts = ["1=1"]
            params: List[Any] = []
            if wilaya_id is not None:
                where_parts.append("wilaya_id = ?")
                params.append(wilaya_id)
            if topic_id is not None:
                where_parts.append("topic_id = ?")
                params.append(topic_id)
            if user_id is not None:
                where_parts.append("user_id = ?")
                params.append(user_id)
            if q:
                where_parts.append("(lower(title) LIKE ? OR lower(body) LIKE ?)")
                ql = f"%{str(q).lower()}%"
                params.extend([ql, ql])
            where_sql = " AND ".join(where_parts)

            total_row = self._query(
                f"SELECT COUNT(1) AS total FROM {staged_posts} WHERE {where_sql}",
                params,
            )
            total = _safe_int(total_row[0]["total"], 0) if total_row else 0

            if total == 0:
                s3_items, s3_total = self._feed_from_s3_raw(
                    page=page,
                    page_size=page_size,
                    wilaya_id=wilaya_id,
                    topic_id=topic_id,
                    user_id=user_id,
                    q=q,
                )
                if s3_total > 0:
                    return s3_items, s3_total

            staged_select_cols = ",\n                  ".join(STAGED_POST_API_COLUMNS)

            rows = self._query(
                f"""
                SELECT
                  {staged_select_cols},
                  CAST(created_at AS STRING) AS created_at
                FROM {staged_posts}
                WHERE {where_sql}
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
                """,
                [*params, page_size, offset],
            )

            post_ids = [r["post_id"] for r in rows]
            metrics_by_post = self._get_metrics(post_ids)
            for r in rows:
                r["feed_score"] = 0.0
                r["reason_codes"] = ["staged_fallback"]
                r["metrics"] = metrics_by_post.get(r["post_id"], {"views": 0, "upvotes": 0, "comments": 0})
            self._attach_ai_metadata(rows, for_date=feed_date)
            return rows, total

        where_parts = ["f.date = ?"]
        params: List[Any] = [feed_date]

        # Very rough segment mapping: if wilaya_id is provided, use it as the segment key prefix.
        # The pipeline segment_id is documented as "wilaya_id:interest_cluster".
        if wilaya_id is not None:
            where_parts.append("f.segment_id LIKE ?")
            params.append(f"{wilaya_id}:%")

        if topic_id is not None:
            where_parts.append("p.topic_id = ?")
            params.append(topic_id)

        if user_id is not None:
            where_parts.append("p.user_id = ?")
            params.append(user_id)

        if q:
            where_parts.append("(lower(p.title) LIKE ? OR lower(p.body) LIKE ?)")
            ql = f"%{str(q).lower()}%"
            params.extend([ql, ql])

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

        order_sql = "ORDER BY f.rank ASC"
        if wilaya_id is None:
            order_sql = "ORDER BY feed_score DESC"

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
                        {order_sql}
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        )

        post_ids = [r["post_id"] for r in items]
        metrics_by_post = self._get_metrics(post_ids)

        for row in items:
            metrics = metrics_by_post.get(row["post_id"], {"views": 0, "upvotes": 0, "comments": 0})
            row["metrics"] = metrics
        self._attach_ai_metadata(items, for_date=feed_date)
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

        curated_trends = "algblogs_catalog.curated.topic_trends_daily"
        staged_posts = "algblogs_catalog.staged.posts_clean"

        if not self._table_exists(curated_trends):
            # Fallback: compute from staged posts frequency.
            where_parts = ["1=1"]
            params: List[Any] = []
            if wilaya_id is not None:
                where_parts.append("wilaya_id = ?")
                params.append(wilaya_id)
            where_sql = " AND ".join(where_parts)
            rows = self._query(
                f"""
                SELECT
                  topic_id,
                  COUNT(1) AS post_count
                FROM {staged_posts}
                WHERE {where_sql}
                GROUP BY topic_id
                ORDER BY post_count DESC
                LIMIT ?
                """,
                [*params, limit],
            )

            if not rows:
                # Second fallback: raw posts from S3.
                records = self._read_s3_jsonl_records("raw/posts/", max_objects=10, max_records=200000)
                if wilaya_id is not None:
                    records = [r for r in records if _safe_int(r.get("wilaya_id"), -1) == wilaya_id]
                counts: Dict[Any, int] = {}
                for r in records:
                    tid = r.get("topic_id")
                    if tid is None:
                        continue
                    counts[tid] = counts.get(tid, 0) + 1
                top = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:limit]
                return [
                    {
                        "topic_id": tid,
                        "topic_name": tid,
                        "trend_score": float(cnt),
                        "trend_type": "organic",
                        "post_count": int(cnt),
                        "wilaya_id": wilaya_id,
                    }
                    for tid, cnt in top
                ]
            out = []
            for r in rows:
                out.append(
                    {
                        "topic_id": r.get("topic_id"),
                        "topic_name": r.get("topic_id"),
                        "trend_score": float(r.get("post_count") or 0),
                        "trend_type": "organic",
                        "post_count": int(r.get("post_count") or 0),
                        "wilaya_id": wilaya_id,
                    }
                )
            return out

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
        try:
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
            if rows:
                post = rows[0]
                post["metrics"] = self._get_metrics([post_id]).get(post_id, {"views": 0, "upvotes": 0, "comments": 0})
                return post
        except Exception:
            pass

        # Fallback: allow post details even if pipeline tables aren't ready yet.
        return self._get_post_from_s3_raw(post_id)

    def get_comments(self, *, post_id: str) -> List[Dict[str, Any]]:
                try:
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
                except Exception:
                        return self._get_comments_from_s3_raw(post_id)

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
        try:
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
        except Exception:
            return []

    def get_emotion_analytics(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        d = for_date or _today_utc_iso()
        table = "algblogs_catalog.curated.topic_emotion_daily"
        if not self._table_exists(table):
            return []

        where_parts = ["date = ?"]
        params: List[Any] = [d]
        if wilaya_id is not None:
            where_parts.append("wilaya_id = ?")
            params.append(int(wilaya_id))
        where_sql = " AND ".join(where_parts)

        try:
            return self._query(
                f"""
                SELECT
                  date,
                  topic_id,
                  wilaya_id,
                  wilaya_name,
                  anger,
                  joy,
                  fear,
                  sadness,
                  neutral,
                  emotion_volatility,
                  narrative_shift_flag,
                  sample_size
                FROM {table}
                WHERE {where_sql}
                ORDER BY emotion_volatility DESC
                LIMIT ?
                """,
                [*params, int(limit)],
            )
        except Exception:
            return []

    def get_community_health(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        d = for_date or _today_utc_iso()
        table = "algblogs_catalog.curated.community_health_daily"
        if not self._table_exists(table):
            return []

        where_parts = ["date = ?"]
        params: List[Any] = [d]
        if wilaya_id is not None:
            where_parts.append("wilaya_id = ?")
            params.append(int(wilaya_id))
        where_sql = " AND ".join(where_parts)

        try:
            return self._query(
                f"""
                SELECT
                  date,
                  wilaya_id,
                  wilaya_name,
                  toxicity_rate,
                  polarization_score,
                  emotion_variance,
                  avg_engagement_per_post,
                  active_users,
                  total_posts,
                  total_comments,
                  flagged_content_count,
                  alerts_json
                FROM {table}
                WHERE {where_sql}
                ORDER BY toxicity_rate DESC
                LIMIT ?
                """,
                [*params, int(limit)],
            )
        except Exception:
            return []


class LocalSeedBackend(DataBackend):
    def __init__(self, root: Path):
        self._root = root

    def _estimate_emotion_scores(self, text: str) -> Dict[str, float]:
        """Very small heuristic emotion signal for local/offline mode."""
        t = (text or "").lower()
        anger_words = ["angry", "hate", "furious", "rage", "insult", "stupid", "idiot"]
        fear_words = ["fear", "scared", "terror", "bomb", "attack", "threat"]
        sadness_words = ["sad", "depressed", "cry", "loss", "funeral"]
        joy_words = ["happy", "joy", "love", "win", "success", "celebrate"]

        def score(words: List[str]) -> float:
            hits = sum(1 for w in words if w in t)
            return min(1.0, hits / 3.0)

        anger = score(anger_words)
        fear = score(fear_words)
        sadness = score(sadness_words)
        joy = score(joy_words)
        neutral = max(0.0, 1.0 - max(anger, fear, sadness, joy))
        return {
            "anger": float(anger),
            "joy": float(joy),
            "fear": float(fear),
            "sadness": float(sadness),
            "neutral": float(neutral),
        }

    def _estimate_moderation_decision(self, text: str) -> str:
        t = (text or "").lower()
        # Minimal sensitive keywords for local mode.
        sensitive = ["nsfw", "sex", "porn", "nude", "violence", "gore"]
        if any(w in t for w in sensitive):
            return "flagged"
        return "approved"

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

    def _metrics_from_raw(self, post_ids: List[str]) -> Dict[str, Dict[str, int]]:
        ids = {str(pid) for pid in post_ids if str(pid)}
        if not ids:
            return {}

        views: Dict[str, int] = {pid: 0 for pid in ids}
        up: Dict[str, int] = {pid: 0 for pid in ids}
        down: Dict[str, int] = {pid: 0 for pid in ids}
        comments: Dict[str, int] = {pid: 0 for pid in ids}

        for e in self._iter_jsonl(self._root / "raw" / "engagement_events"):
            pid = str(e.get("post_id") or "")
            if pid not in ids:
                continue
            et = str(e.get("event_type") or "")
            if et == "view":
                views[pid] = views.get(pid, 0) + 1
            elif et == "upvote":
                up[pid] = up.get(pid, 0) + 1
            elif et == "downvote":
                down[pid] = down.get(pid, 0) + 1

        for c in self._iter_jsonl(self._root / "raw" / "comments"):
            pid = str(c.get("post_id") or "")
            if pid not in ids:
                continue
            comments[pid] = comments.get(pid, 0) + 1

        out: Dict[str, Dict[str, int]] = {}
        for pid in ids:
            net_up = max(up.get(pid, 0) - down.get(pid, 0), 0)
            out[pid] = {
                "views": int(views.get(pid, 0)),
                "upvotes": int(net_up),
                "comments": int(comments.get(pid, 0)),
            }
        return out

    def get_feed(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int] = None,
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        q: Optional[str] = None,
        for_date: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        # Best-effort: return raw posts sorted by a simple score.
        posts = list(self._iter_jsonl(self._root / "raw" / "posts"))
        if wilaya_id is not None:
            posts = [p for p in posts if _safe_int(p.get("wilaya_id"), -1) == wilaya_id]
        if topic_id is not None:
            posts = [p for p in posts if str(p.get("topic_id") or "") == str(topic_id)]
        if user_id is not None:
            posts = [p for p in posts if str(p.get("user_id") or "") == str(user_id)]
        if q:
            ql = str(q).lower()
            posts = [
                p
                for p in posts
                if ql in str(p.get("title") or "").lower() or ql in str(p.get("body") or "").lower()
            ]

        def _created(v: Any) -> float:
            try:
                return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
            except Exception:
                return 0.0

        posts.sort(key=lambda p: _created(p.get("created_at")), reverse=True)
        total = len(posts)
        start = max(page - 1, 0) * page_size
        end = start + page_size

        page_posts = posts[start:end]
        post_ids = [str(p.get("post_id") or "") for p in page_posts]
        metrics_by_post = self._metrics_from_raw(post_ids)

        items: List[Dict[str, Any]] = []
        for p in page_posts:
            pid = str(p.get("post_id") or "")
            body = str(p.get("body") or "")
            emotions = self._estimate_emotion_scores(body)
            decision = self._estimate_moderation_decision(body)

            # Simple recommendation score: geo + emotion balance + safety.
            score = 0.0
            reasons = ["local_seed"]

            if wilaya_id is not None and _safe_int(p.get("wilaya_id"), -1) == int(wilaya_id):
                score += 0.35
                reasons.append("geo:wilaya")

            emotion_balance = 1.0 - ((emotions["anger"] + emotions["fear"] + emotions["sadness"]) / 3.0)
            score += max(-0.5, min(0.5, emotion_balance - 0.5))
            if emotion_balance >= 0.70:
                reasons.append("emotion:balanced")
            elif max(emotions["anger"], emotions["fear"], emotions["sadness"]) >= 0.75:
                reasons.append("emotion:negative")

            if decision == "flagged":
                score -= 1.0
                reasons.append("safety:flagged")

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
                    "feed_score": float(score),
                    "reason_codes": reasons,
                    "metrics": metrics_by_post.get(pid, {"views": 0, "upvotes": 0, "comments": 0}),
                    "emotion_scores": emotions,
                    "moderation_decision": decision,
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

    def get_emotion_analytics(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        # Local/offline: approximate by averaging heuristic emotion scores across raw posts.
        posts = list(self._iter_jsonl(self._root / "raw" / "posts"))
        if wilaya_id is not None:
            posts = [p for p in posts if _safe_int(p.get("wilaya_id"), -1) == int(wilaya_id)]

        buckets: Dict[tuple[str, int], Dict[str, Any]] = {}
        for p in posts:
            tid = str(p.get("topic_id") or "unknown")
            wid = _safe_int(p.get("wilaya_id"), 0)
            key = (tid, wid)
            b = buckets.get(key)
            if b is None:
                b = {
                    "date": for_date or _today_utc_iso(),
                    "topic_id": tid,
                    "wilaya_id": wid if wid != 0 else None,
                    "wilaya_name": None,
                    "anger": 0.0,
                    "joy": 0.0,
                    "fear": 0.0,
                    "sadness": 0.0,
                    "neutral": 0.0,
                    "emotion_volatility": 0.0,
                    "narrative_shift_flag": False,
                    "sample_size": 0,
                }
                buckets[key] = b

            scores = self._estimate_emotion_scores(str(p.get("body") or ""))
            b["anger"] += float(scores["anger"])
            b["joy"] += float(scores["joy"])
            b["fear"] += float(scores["fear"])
            b["sadness"] += float(scores["sadness"])
            b["neutral"] += float(scores["neutral"])
            b["sample_size"] += 1

        out: List[Dict[str, Any]] = []
        for b in buckets.values():
            n = int(b.get("sample_size") or 0)
            if n <= 0:
                continue
            for k in ["anger", "joy", "fear", "sadness", "neutral"]:
                b[k] = float(b[k]) / float(n)
            out.append(b)

        out.sort(key=lambda r: float(r.get("anger") or 0.0) + float(r.get("fear") or 0.0) + float(r.get("sadness") or 0.0), reverse=True)
        return out[: int(limit)]

    def get_community_health(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        # Local/offline: basic counters + flagged ratio.
        d = for_date or _today_utc_iso()
        posts = list(self._iter_jsonl(self._root / "raw" / "posts"))
        comments = list(self._iter_jsonl(self._root / "raw" / "comments"))

        def wid(v: Any) -> int:
            return _safe_int(v, 0)

        if wilaya_id is not None:
            posts = [p for p in posts if wid(p.get("wilaya_id")) == int(wilaya_id)]
            comments = [c for c in comments if wid(c.get("wilaya_id")) == int(wilaya_id)]

        by_w: Dict[int, Dict[str, Any]] = {}

        for p in posts:
            w = wid(p.get("wilaya_id"))
            b = by_w.get(w)
            if b is None:
                b = {
                    "date": d,
                    "wilaya_id": w if w != 0 else None,
                    "wilaya_name": None,
                    "toxicity_rate": 0.0,
                    "polarization_score": 0.0,
                    "emotion_variance": 0.0,
                    "avg_engagement_per_post": 0.0,
                    "active_users": 0,
                    "total_posts": 0,
                    "total_comments": 0,
                    "flagged_content_count": 0,
                    "alerts_json": "{}",
                }
                by_w[w] = b
            b["total_posts"] += 1
            body = str(p.get("body") or "")
            if self._estimate_moderation_decision(body) != "approved":
                b["flagged_content_count"] += 1

        for c in comments:
            w = wid(c.get("wilaya_id"))
            b = by_w.get(w)
            if b is None:
                b = {
                    "date": d,
                    "wilaya_id": w if w != 0 else None,
                    "wilaya_name": None,
                    "toxicity_rate": 0.0,
                    "polarization_score": 0.0,
                    "emotion_variance": 0.0,
                    "avg_engagement_per_post": 0.0,
                    "active_users": 0,
                    "total_posts": 0,
                    "total_comments": 0,
                    "flagged_content_count": 0,
                    "alerts_json": "{}",
                }
                by_w[w] = b
            b["total_comments"] += 1

        out: List[Dict[str, Any]] = []
        for b in by_w.values():
            denom = float(int(b.get("total_posts") or 0) + int(b.get("total_comments") or 0))
            if denom > 0:
                b["toxicity_rate"] = float(int(b.get("flagged_content_count") or 0)) / denom
            out.append(b)

        out.sort(key=lambda r: float(r.get("toxicity_rate") or 0.0), reverse=True)
        return out[: int(limit)]

    def get_post(self, *, post_id: str) -> Optional[Dict[str, Any]]:
        for p in self._iter_jsonl(self._root / "raw" / "posts"):
            if str(p.get("post_id")) == post_id:
                metrics = self._metrics_from_raw([post_id]).get(post_id, {"views": 0, "upvotes": 0, "comments": 0})
                body = str(p.get("body") or "")
                return {
                    "post_id": p.get("post_id"),
                    "user_id": p.get("user_id"),
                    "title": p.get("title"),
                    "body": p.get("body"),
                    "created_at": p.get("created_at"),
                    "wilaya_id": p.get("wilaya_id"),
                    "topic_id": p.get("topic_id"),
                    "language": p.get("language"),
                    "metrics": metrics,
                    "emotion_scores": self._estimate_emotion_scores(body),
                    "moderation_decision": self._estimate_moderation_decision(body),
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


class FailoverBackend(DataBackend):
    """Delegates to a primary backend, falling back to another on errors.

    This is meant for local/dev usage where cloud credentials may be present but
    invalid (e.g. demo tokens). In production you should prefer explicit failure.
    """

    def __init__(self, primary: DataBackend, fallback: DataBackend):
        self._primary = primary
        self._fallback = fallback

    def _call(self, method: str, *args, **kwargs):
        fn = getattr(self._primary, method)
        try:
            return fn(*args, **kwargs)
        except Exception:
            return getattr(self._fallback, method)(*args, **kwargs)

    def get_feed(
        self,
        *,
        page: int,
        page_size: int,
        wilaya_id: Optional[int] = None,
        topic_id: Optional[str] = None,
        user_id: Optional[str] = None,
        q: Optional[str] = None,
        for_date: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        return self._call(
            "get_feed",
            page=page,
            page_size=page_size,
            wilaya_id=wilaya_id,
            topic_id=topic_id,
            user_id=user_id,
            q=q,
            for_date=for_date,
        )

    def get_trends(
        self,
        *,
        wilaya_id: Optional[int] = None,
        limit: int = 20,
        for_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        return self._call("get_trends", wilaya_id=wilaya_id, limit=limit, for_date=for_date)

    def get_post(self, *, post_id: str) -> Optional[Dict[str, Any]]:
        return self._call("get_post", post_id=post_id)

    def get_comments(self, *, post_id: str) -> List[Dict[str, Any]]:
        return self._call("get_comments", post_id=post_id)

    def create_post(self, *, user: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._call("create_post", user=user, payload=payload)

    def create_comment(self, *, user: Dict[str, Any], post_id: str, body: str) -> Dict[str, Any]:
        return self._call("create_comment", user=user, post_id=post_id, body=body)

    def create_engagement_event(
        self,
        *,
        user: Dict[str, Any],
        post_id: str,
        event_type: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._call(
            "create_engagement_event",
            user=user,
            post_id=post_id,
            event_type=event_type,
            metadata=metadata,
        )

    def get_pipeline_runs(self, *, limit: int = 20) -> List[Dict[str, Any]]:
        return self._call("get_pipeline_runs", limit=limit)

    def get_emotion_analytics(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        return self._call("get_emotion_analytics", for_date=for_date, wilaya_id=wilaya_id, limit=limit)

    def get_community_health(
        self,
        *,
        for_date: Optional[str] = None,
        wilaya_id: Optional[int] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        return self._call("get_community_health", for_date=for_date, wilaya_id=wilaya_id, limit=limit)


def build_backend() -> DataBackend:
    backend = (os.getenv("ALGBLOGS_DATA_BACKEND") or "").strip().lower()

    env_name = (os.getenv("ALGBLOGS_ENV") or os.getenv("ENV") or "").strip().lower()
    is_prod_env = env_name in {"prod", "production"}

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
        fallback = LocalSeedBackend(local_seed_root)
        if not host or not http_path or not token:
            if is_prod_env:
                raise RuntimeError(
                    "Databricks backend selected but missing DATABRICKS_SERVER_HOSTNAME, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN"
                )
            return fallback

        primary = DatabricksSqlBackend(
            DatabricksSqlConfig(server_hostname=host, http_path=http_path, access_token=token)
        )
        if not is_prod_env and local_seed_root.exists():
            return FailoverBackend(primary, fallback)
        return primary

    if backend in {"local_seed", "local", "seed"} or local_seed_root.exists():
        return LocalSeedBackend(local_seed_root)

    # Fallback to local_seed anyway (empty feed/trends is better than random mock data).
    return LocalSeedBackend(local_seed_root)
