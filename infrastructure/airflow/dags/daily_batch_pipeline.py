"""
AlgBlogs Daily Batch Pipeline DAG
Orchestrates the complete data pipeline from raw to curated




used Spark and run it on Databricks.

So the correct answer is:

- Processing engine: Apache Spark (PySpark) — that’s the code doing the transforms (cleansing, joins, scoring, aggregations).
- Execution platform: Databricks — it provides the Spark cluster/runtime and runs the notebooks/jobs.


- “We process data with PySpark. Databricks is the managed platform where that Spark code runs, scheduled by Airflow.”

- Airflow submits Databricks notebook runs: daily_batch_pipeline.py
- The actual Spark pipelines are in PySpark notebooks/scripts: pipelines (e.g., moderation.py)




"""
import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksSubmitRunOperator
from airflow.utils.task_group import TaskGroup


def _default_notebook_base_path() -> str:
    # Databricks Repos paths are typically user-scoped: /Repos/<email>/<repo>
    # Allow explicit override via env vars for other users/workspaces.
    return (
        os.getenv('DATABRICKS_NOTEBOOK_BASE_PATH')
        or os.getenv('DATABRICKS_REPO_PATH')
        or '/Repos/benmadi.imed@gmail.com/AlgBlogs'
    )


NOTEBOOK_BASE_PATH = _default_notebook_base_path().rstrip('/')


def _serverless_submit_payload(*, run_name: str, task_key: str, notebook_path: str, base_parameters: dict) -> dict:
    """Create a Databricks Jobs submit-run payload for serverless-only workspaces.

    This Databricks workspace runs Jobs on serverless compute by default and
    rejects explicit cluster specifications (even those that look like serverless
    clusters). Therefore, the most compatible approach is to omit compute
    configuration entirely and only provide the notebook task.
    """
    return {
        "run_name": run_name,
        "tasks": [
            {
                "task_key": task_key,
                "notebook_task": {
                    "notebook_path": notebook_path,
                    "base_parameters": base_parameters,
                },
            }
        ],
    }

default_args = {
    'owner': 'algblogs-data-team',
    'depends_on_past': False,
    'email_on_failure': True,
    'email_on_retry': False,
    'email': ['data-alerts@algblogs.com'],
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=2),
}

dag = DAG(
    'algblogs_daily_batch_pipeline',
    default_args=default_args,
    description='AlgBlogs daily batch data pipeline',
    schedule_interval='*/10 * * * *',  # every 10 minutes
    start_date=datetime(2024, 1, 1),
    catchup=False,
    # With a 10-minute schedule, avoid overlapping/backlog.
    max_active_runs=1,
    tags=['algblogs', 'batch', 'production'],
)

# Common notebook configuration
notebook_params = {
    'execution_date': '{{ ds }}',
    'execution_ts': '{{ ts }}',
    'environment': 'prod',
    'notebook_base_path': NOTEBOOK_BASE_PATH,
}

# Task 1: Raw to Staged
raw_to_staged = DatabricksSubmitRunOperator(
    task_id='raw_to_staged',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-raw-to-staged',
        task_key='raw_to_staged',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/raw_to_staged/main",
        base_parameters=notebook_params,
    ),
    dag=dag,
)

# Task 2: Enrichment
enrichment = DatabricksSubmitRunOperator(
    task_id='enrichment',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-enrichment',
        task_key='enrichment',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/enrichment/main",
        base_parameters=notebook_params,
    ),
    dag=dag,
)

# Task Group: Curated Data Products
with TaskGroup('curated_products', dag=dag) as curated_products:
    
    curated_trends = DatabricksSubmitRunOperator(
        task_id='trends',
        databricks_conn_id='databricks_default',
        json=_serverless_submit_payload(
            run_name='algblogs-curated-trends',
            task_key='curated_trends',
            notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/trends",
            base_parameters=notebook_params,
        ),
    )
    
    curated_emotion = DatabricksSubmitRunOperator(
        task_id='emotion',
        databricks_conn_id='databricks_default',
        json=_serverless_submit_payload(
            run_name='algblogs-curated-emotion',
            task_key='curated_emotion',
            notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/emotion",
            base_parameters=notebook_params,
        ),
    )
    
    curated_moderation = DatabricksSubmitRunOperator(
        task_id='moderation',
        databricks_conn_id='databricks_default',
        json=_serverless_submit_payload(
            run_name='algblogs-curated-moderation',
            task_key='curated_moderation',
            notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/moderation",
            base_parameters=notebook_params,
        ),
    )
    
    community_health = DatabricksSubmitRunOperator(
        task_id='community_health',
        databricks_conn_id='databricks_default',
        json=_serverless_submit_payload(
            run_name='algblogs-community-health',
            task_key='community_health',
            notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/community_health",
            base_parameters=notebook_params,
        ),
    )

# Task: Feed Generation (depends on trends and emotion)
curated_feed = DatabricksSubmitRunOperator(
    task_id='curated_feed',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-curated-feed',
        task_key='curated_feed',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/feed",
        base_parameters=notebook_params,
    ),
    dag=dag,
)

# Task: Data Quality Validation
data_quality_check = DatabricksSubmitRunOperator(
    task_id='data_quality_validation',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-data-quality',
        task_key='data_quality_validation',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/data_quality/main",
        base_parameters={
            **notebook_params,
            'dag_id': dag.dag_id,
            'run_id': '{{ run_id }}',
        },
    ),
    dag=dag,
)

# Task: Pipeline Metadata Recording
record_metadata = DatabricksSubmitRunOperator(
    task_id='record_pipeline_metadata',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-record-pipeline-metadata',
        task_key='record_pipeline_metadata',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/metadata/main",
        base_parameters={
            **notebook_params,
            'dag_id': dag.dag_id,
            'run_id': '{{ run_id }}',
            'status': 'SUCCESS',
        },
    ),
    dag=dag,
)

# Define task dependencies
raw_to_staged >> enrichment >> curated_products
curated_products >> curated_feed >> data_quality_check >> record_metadata
