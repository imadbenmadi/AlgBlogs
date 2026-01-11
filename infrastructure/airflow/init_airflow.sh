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
  # Airflow Databricks provider expects host WITHOUT scheme, e.g. dbc-xxxx.cloud.databricks.com
  host_no_scheme="${DATABRICKS_HOST}"
  host_no_scheme="${host_no_scheme#http://}"
  host_no_scheme="${host_no_scheme#https://}"
  host_no_scheme="${host_no_scheme%/}"

  # Recreate to avoid leaving tokens in `extra` (and to keep configuration updated).
  airflow connections delete databricks_default >/dev/null 2>&1 || true
  airflow connections add databricks_default \
    --conn-type databricks \
    --conn-host "${host_no_scheme}" \
    --conn-password "${DATABRICKS_TOKEN}" \
    >/dev/null
fi
