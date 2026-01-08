#!/usr/bin/env bash
set -euo pipefail

airflow db migrate

# Create default admin user (idempotent)
airflow users create \
  --username admin \
  --password admin \
  --firstname Admin \
  --lastname User \
  --role Admin \
  --email admin@algblogs.com \
  >/dev/null 2>&1 || true

# Optionally configure Databricks connection if env vars are provided.
# This keeps local Airflow usable even when Databricks isn't configured yet.
if [[ -n "${DATABRICKS_HOST:-}" && -n "${DATABRICKS_TOKEN:-}" ]]; then
  if ! airflow connections get databricks_default >/dev/null 2>&1; then
    airflow connections add databricks_default \
      --conn-type databricks \
      --conn-host "${DATABRICKS_HOST}" \
      --conn-extra "{\"token\": \"${DATABRICKS_TOKEN}\"}" \
      >/dev/null
  fi
fi
