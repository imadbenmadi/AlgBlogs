import json
import os
import random
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass
class HttpResult:
    ok: bool
    status: int
    body: str


def http_json(method: str, url: str, headers: Optional[Dict[str, str]] = None, body_obj: Any = None, timeout: int = 30) -> HttpResult:
    payload = None
    hdrs = {"Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    if body_obj is not None:
        payload = json.dumps(body_obj).encode("utf-8")
        hdrs["Content-Type"] = "application/json"

    req = Request(url=url, method=method.upper(), data=payload, headers=hdrs)
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return HttpResult(ok=True, status=getattr(resp, "status", 200), body=raw)
    except HTTPError as e:
        raw = (e.read().decode("utf-8", errors="replace") if hasattr(e, "read") else str(e))
        return HttpResult(ok=False, status=getattr(e, "code", 0) or 0, body=raw)
    except URLError as e:
        return HttpResult(ok=False, status=0, body=str(e))
    except Exception as e:
        return HttpResult(ok=False, status=0, body=f"{type(e).__name__}: {e}")


def load_openapi(base: str) -> Dict[str, Any]:
    timeout = int(os.getenv("OPENAPI_SWEEP_TIMEOUT", "30"))
    r = http_json("GET", f"{base}/openapi.json", timeout=timeout)
    if not r.ok:
        raise RuntimeError(f"Failed to fetch /openapi.json: status={r.status} body={r.body[:300]}")
    return json.loads(r.body)


def deref_schema(openapi: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(schema, dict):
        return {}
    ref = schema.get("$ref")
    if ref and ref.startswith("#/components/schemas/"):
        name = ref.split("/")[-1]
        return openapi.get("components", {}).get("schemas", {}).get(name, {})
    return schema


def sample_from_schema(openapi: Dict[str, Any], schema: Dict[str, Any]) -> Any:
    schema = deref_schema(openapi, schema)
    if not isinstance(schema, dict):
        return None

    if "enum" in schema and isinstance(schema["enum"], list) and schema["enum"]:
        return schema["enum"][0]

    t = schema.get("type")
    fmt = schema.get("format")

    if t == "string":
        if fmt in ("date-time", "datetime"):
            return utc_now_iso()
        if fmt == "uuid":
            return str(uuid.uuid4())
        if fmt == "email":
            return f"u{random.randint(1000, 999999)}@example.com"
        if fmt in ("uri", "url"):
            return "http://example.com"
        return schema.get("example") or "test"

    if t == "integer":
        return schema.get("example") or 1

    if t == "number":
        return schema.get("example") or 1.0

    if t == "boolean":
        return schema.get("example") if "example" in schema else True

    if t == "array":
        items = schema.get("items", {})
        return [sample_from_schema(openapi, items)]

    if t == "object" or ("properties" in schema):
        props = schema.get("properties", {})
        required = schema.get("required", []) or []
        out: Dict[str, Any] = {}
        for k in required:
            if k in props:
                out[k] = sample_from_schema(openapi, props[k])
            else:
                out[k] = "test"
        # add a couple optional props if present and trivial
        for k, v in props.items():
            if k in out:
                continue
            # keep bodies minimal
            if len(out) >= max(2, len(required)):
                break
            out[k] = sample_from_schema(openapi, v)
        return out

    # oneOf/anyOf: pick the first
    for key in ("oneOf", "anyOf"):
        if key in schema and isinstance(schema[key], list) and schema[key]:
            return sample_from_schema(openapi, schema[key][0])

    return None


def op_requires_auth(op: Dict[str, Any]) -> bool:
    # In FastAPI OpenAPI, security=[] means explicitly no auth
    if "security" in op:
        return bool(op.get("security"))
    return False


def fill_path_params(path: str, known_ids: Dict[str, str]) -> str:
    # minimal heuristic for known IDs
    out = path
    for key, val in known_ids.items():
        out = out.replace("{" + key + "}", val)
    # fill any remaining {param} with a safe placeholder
    while True:
        start = out.find("{")
        end = out.find("}", start + 1)
        if start == -1 or end == -1:
            break
        pname = out[start + 1 : end]
        out = out[:start] + (known_ids.get(pname) or "test") + out[end + 1 :]
    return out


def build_query(params: List[Dict[str, Any]]) -> Dict[str, str]:
    q: Dict[str, str] = {}
    for p in params:
        if p.get("in") != "query":
            continue
        name = p.get("name")
        if not name:
            continue
        required = bool(p.get("required"))
        schema = p.get("schema", {})
        if required:
            val = sample_from_schema({}, schema)  # no $ref for query primitives
            if val is None:
                val = 1
            q[name] = str(val)
        else:
            # keep optional queries light
            if name in ("limit", "page_size"):
                q[name] = "2"
            if name == "page":
                q[name] = "1"
    return q


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    print(f"OPENAPI_SWEEP base={base}")

    # Wait briefly for API if needed
    for _ in range(20):
        h = http_json("GET", f"{base}/health")
        if h.ok and h.status == 200:
            break
        time.sleep(1)
    else:
        print("FAIL: API not healthy")
        return 2

    openapi = load_openapi(base)
    paths: Dict[str, Any] = openapi.get("paths", {})

    # Acquire tokens
    admin_email = "admin@admin.com"
    admin_password = "admin1234"
    admin_login = http_json("POST", f"{base}/admin/auth/login", body_obj={"email": admin_email, "password": admin_password})
    if not admin_login.ok:
        print(f"FAIL: admin login status={admin_login.status} body={admin_login.body[:200]}")
        return 2
    admin_token = json.loads(admin_login.body).get("token")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    r = random.randint(1000, 9999999)
    user_email = f"sweep{r}@example.com"
    user_password = "passw0rd!"
    user_reg = http_json(
        "POST",
        f"{base}/auth/register",
        body_obj={"email": user_email, "username": f"sweep{r}", "password": user_password, "wilaya_id": 16},
    )
    if not user_reg.ok:
        print(f"FAIL: user register status={user_reg.status} body={user_reg.body[:200]}")
        return 2
    user_token = json.loads(user_reg.body).get("token")
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # IDs for path parameters
    known_ids: Dict[str, str] = {
        # Sensible default so pipeline drilldowns don't use the placeholder 'test'.
        "pipeline_id": "algblogs_daily_batch_pipeline",
    }

    # Capture user_id for /admin/users/{user_id} etc
    me = http_json("GET", f"{base}/auth/me", headers=user_headers)
    if me.ok:
        try:
            known_ids["user_id"] = str(json.loads(me.body).get("id") or "")
        except Exception:
            pass

    # Create a post so /posts/{post_id} and comments routes can be exercised
    post_create = http_json(
        "POST",
        f"{base}/posts",
        headers=user_headers,
        body_obj={"title": "OpenAPI Sweep Post", "body": "Sweep body", "topic_id": "general", "language": "en"},
    )
    if post_create.ok:
        try:
            known_ids["post_id"] = str(json.loads(post_create.body).get("post_id") or "")
        except Exception:
            pass

    # Create an event to obtain event_id for path params
    # Use ISO timestamps the API accepts
    _start = utc_now_iso()
    _end = utc_now_iso()
    event_create = http_json(
        "POST",
        f"{base}/admin/events",
        headers=admin_headers,
        body_obj={
            "event_type": "football",
            "title": "OpenAPI Sweep Event",
            "start_time": _start,
            "end_time": _end,
            "wilaya_id": 16,
            "keywords": ["sweep"],
            "priority": 1,
        },
    )
    if event_create.ok:
        try:
            known_ids["event_id"] = json.loads(event_create.body).get("event_id") or "test"
        except Exception:
            known_ids["event_id"] = "test"

    # Run sweep
    allow_methods = {"get", "post", "put", "patch", "delete"}
    method_order = ["get", "post", "put", "patch", "delete"]

    failures: List[Tuple[str, str, int, str]] = []
    total = 0

    for path, item in sorted(paths.items()):
        if not isinstance(item, dict):
            continue
        for method in method_order:
            op = item.get(method)
            if op is None:
                continue
            if method.lower() not in allow_methods:
                continue
            if not isinstance(op, dict):
                continue

            # Skip docs/openapi itself
            if path in ("/openapi.json", "/docs", "/redoc"):
                continue

            total += 1
            op_id = op.get("operationId") or ""
            full_path = fill_path_params(path, known_ids)

            params = op.get("parameters", []) or []
            query = build_query(params)
            url = base + full_path
            if query:
                url = url + ("?" + urlencode(query))

            # Choose auth header: admin for /admin/*, user for /auth/me, otherwise none unless required
            headers: Dict[str, str] = {}
            if full_path.startswith("/admin/"):
                headers = admin_headers
            elif full_path.startswith("/auth/"):
                # register/login are public; /auth/me needs user auth
                if full_path == "/auth/me":
                    headers = user_headers
            else:
                if op_requires_auth(op):
                    # best-effort: use user token
                    headers = user_headers

            body_obj = None
            pending_user_password: Optional[str] = None
            if method.lower() in {"post", "put", "patch"}:
                rb = (op.get("requestBody") or {})
                content = (rb.get("content") or {})
                app_json = content.get("application/json")
                if isinstance(app_json, dict):
                    schema = app_json.get("schema") or {}
                    body_obj = sample_from_schema(openapi, schema)

                # Override a few known endpoints with valid minimal payloads
                if full_path == "/admin/auth/login":
                    body_obj = {"email": admin_email, "password": admin_password}
                if full_path == "/auth/register":
                    rr = random.randint(1000, 9999999)
                    body_obj = {"email": f"sweep{rr}@example.com", "username": f"sweep{rr}", "password": "passw0rd!", "wilaya_id": 16}
                if full_path == "/auth/login":
                    body_obj = {"email": user_email, "password": user_password}

                # Avoid mutating sweep user's email/phone (keeps subsequent /auth/login stable)
                if full_path == "/users/me":
                    body_obj = {"username": "sweep_me"}

                # Keep /auth/login stable by tracking password changes
                if full_path == "/users/me/change-password":
                    pending_user_password = f"{user_password}!"
                    body_obj = {
                        "current_password": user_password,
                        "new_password": pending_user_password,
                    }
                if full_path == "/admin/seed":
                    body_obj = {"users": 2, "posts_per_user": 1, "comments_per_post": 1, "engagement_multiplier": 1}
                if full_path == "/admin/events":
                    body_obj = {
                        "event_type": "football",
                        "title": "OpenAPI Sweep Event",
                        "start_time": utc_now_iso(),
                        "end_time": utc_now_iso(),
                        "wilaya_id": 16,
                        "keywords": ["sweep"],
                        "priority": 1,
                    }

                if full_path == "/admin/pipelines/trigger":
                    body_obj = {
                        "pipeline_name": known_ids.get("pipeline_id")
                        or "algblogs_daily_batch_pipeline",
                        "params": {},
                    }

                if full_path == "/admin/automod/rules":
                    # Must satisfy server-side validation.
                    body_obj = {
                        "pattern": "sweep_test",
                        "applies_to": "posts",
                        "action": "flag",
                        "enabled": True,
                    }

                if full_path.startswith("/admin/posts/") and full_path.endswith("/lock"):
                    # Avoid side-effects that break later comment tests.
                    body_obj = {"locked": False}

                # Avoid mutating sweep user's password/email (keeps subsequent /auth/login stable)
                if method.lower() == "patch" and full_path.startswith("/admin/users/"):
                    body_obj = {"username": "sweep_edit"}

                # Avoid hiding/deleting the sweep post during the sweep
                if method.lower() == "patch" and full_path.startswith("/admin/posts/"):
                    body_obj = {"status": "active"}

            print(f"CALL {method.upper()} {full_path}", flush=True)
            res = http_json(method.upper(), url, headers=headers, body_obj=body_obj)

            if full_path == "/users/me/change-password" and res.ok and pending_user_password:
                user_password = pending_user_password

            # Capture pipeline/run/task ids so drilldowns use real IDs
            if method.lower() == "get" and full_path == "/admin/pipelines" and res.ok:
                try:
                    data = json.loads(res.body or "{}")
                    pipes = data.get("pipelines") or []
                    if pipes:
                        pid = pipes[0].get("pipeline_id")
                        if pid:
                            known_ids["pipeline_id"] = str(pid)
                except Exception:
                    pass

            if method.lower() == "post" and full_path == "/admin/pipelines/trigger" and res.ok:
                try:
                    data = json.loads(res.body or "{}")
                    rid = data.get("run_id")
                    if rid:
                        known_ids["run_id"] = str(rid)
                except Exception:
                    pass

            if method.lower() == "post" and full_path == "/admin/automod/rules" and res.ok:
                try:
                    data = json.loads(res.body or "{}")
                    rid = data.get("id")
                    if rid:
                        known_ids["rule_id"] = str(rid)
                except Exception:
                    pass

            if method.lower() == "get" and "/admin/pipelines/" in full_path and "/runs/" in full_path and "/tasks/" not in full_path and res.ok:
                # This matches /admin/pipelines/{pipeline_id}/runs/{run_id}
                try:
                    data = json.loads(res.body or "{}")
                    tasks = data.get("tasks") or []
                    if tasks:
                        tid = tasks[0].get("task_id")
                        if tid:
                            known_ids["task_id"] = str(tid)
                except Exception:
                    pass

            # Treat 405/422 as failures (means endpoint not usable with our args), but keep report
            ok = res.ok or (res.status in (200, 201, 204))
            if not ok:
                failures.append((method.upper(), full_path, res.status, (res.body or "")[:200]))

            # Capture IDs when possible
            if method.lower() == "post" and full_path == "/admin/events" and res.ok:
                try:
                    eid = json.loads(res.body).get("event_id")
                    if eid:
                        known_ids["event_id"] = eid
                except Exception:
                    pass

    # Cleanup event if created
    eid = known_ids.get("event_id")
    if eid and eid != "test":
        http_json("DELETE", f"{base}/admin/events/{eid}", headers=admin_headers)

    print(f"TOTAL_ENDPOINTS={total}")
    print(f"FAILURES={len(failures)}")
    if failures:
        print("FAILURE_DETAILS=")
        for m, p, s, b in failures:
            print(f"- {m} {p} -> {s} {b}")
        return 1

    print("OPENAPI_SWEEP_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
