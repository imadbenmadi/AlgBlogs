from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx


@dataclass
class AirflowConfig:
    base_url: str
    username: str
    password: str


class AirflowClient:
    def __init__(self, config: AirflowConfig):
        self._config = config

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self._config.base_url.rstrip("/"),
            auth=(self._config.username, self._config.password),
            timeout=httpx.Timeout(10.0),
        )

    def is_available(self) -> bool:
        try:
            with self._client() as c:
                r = c.get("/health")
                return r.status_code == 200
        except Exception:
            return False

    def list_dags(self, *, limit: int = 200) -> List[Dict[str, Any]]:
        with self._client() as c:
            r = c.get("/dags", params={"limit": limit, "only_active": "false"})
            r.raise_for_status()
            return (r.json() or {}).get("dags", [])

    def list_dag_runs(self, *, dag_id: str, limit: int = 25) -> List[Dict[str, Any]]:
        with self._client() as c:
            r = c.get(
                f"/dags/{dag_id}/dagRuns",
                params={"limit": limit, "order_by": "-execution_date"},
            )
            r.raise_for_status()
            return (r.json() or {}).get("dag_runs", [])

    def trigger_dag(self, *, dag_id: str, conf: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        with self._client() as c:
            payload: Dict[str, Any] = {}
            if conf is not None:
                payload["conf"] = conf
            r = c.post(f"/dags/{dag_id}/dagRuns", json=payload)
            r.raise_for_status()
            return r.json()

    def get_dag_run(self, *, dag_id: str, dag_run_id: str) -> Dict[str, Any]:
        with self._client() as c:
            r = c.get(f"/dags/{dag_id}/dagRuns/{dag_run_id}")
            r.raise_for_status()
            return r.json()

    def list_task_instances(self, *, dag_id: str, dag_run_id: str, limit: int = 200) -> List[Dict[str, Any]]:
        with self._client() as c:
            r = c.get(
                f"/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances",
                params={"limit": limit},
            )
            r.raise_for_status()
            return (r.json() or {}).get("task_instances", [])

    def get_task_log(
        self,
        *,
        dag_id: str,
        dag_run_id: str,
        task_id: str,
        try_number: int = 1,
        full_content: bool = True,
    ) -> str:
        with self._client() as c:
            r = c.get(
                f"/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances/{task_id}/logs/{try_number}",
                params={"full_content": "true" if full_content else "false"},
            )
            r.raise_for_status()
            # Airflow usually returns {"content": "..."}, but can sometimes return
            # plain text/HTML (depending on log backend/availability).
            try:
                data = r.json() or {}
                return str(data.get("content") or "")
            except ValueError:
                return r.text


def build_airflow_client() -> Optional[AirflowClient]:
    base = (os.getenv("ALGBLOGS_AIRFLOW_API_URL") or os.getenv("AIRFLOW_API_URL") or "").strip()
    if not base:
        # Common local default when using the official Airflow image.
        base = "http://localhost:8080/api/v1"

    # If user explicitly disabled it.
    if (os.getenv("ALGBLOGS_PIPELINE_BACKEND") or "").strip().lower() in {"none", "off", "disabled"}:
        return None

    # Repo local Airflow init script creates admin/admin.
    user = os.getenv("ALGBLOGS_AIRFLOW_USERNAME") or os.getenv("AIRFLOW_USERNAME") or "admin"
    pwd = os.getenv("ALGBLOGS_AIRFLOW_PASSWORD") or os.getenv("AIRFLOW_PASSWORD") or "admin"

    # base must include /api/v1
    if "/api/" not in base:
        base = base.rstrip("/") + "/api/v1"

    return AirflowClient(AirflowConfig(base_url=base, username=user, password=pwd))
