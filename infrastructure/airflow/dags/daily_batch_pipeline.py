"""AlgBlogs Daily Batch Pipeline DAG.

Orchestrates the medallion flow (raw -> staged -> enriched -> curated) on Databricks,
with Airflow providing scheduling, retries, and dependency management.

Stages:
- Raw -> Staged (cleaning + normalization)
- Enrichment (ML/NLP)
- Curated products (trends, emotion, moderation flags, community health, analytics marts)
- Feed candidates generation
- Data quality gate
- Final metadata recording (success/failed + dq report path)
"""
import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksSubmitRunOperator
from airflow.utils.task_group import TaskGroup
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule
from airflow.utils.state import State


def _default_notebook_base_path() -> str:
    # Databricks Repos paths are typically user-scoped: /Repos/<email>/<repo>
    # Allow explicit override via env vars for other users/workspaces.
    return (
        os.getenv('DATABRICKS_NOTEBOOK_BASE_PATH')
        or os.getenv('DATABRICKS_REPO_PATH')
        or '/Repos/benmadi.imed@gmail.com/AlgBlogs'
    )


NOTEBOOK_BASE_PATH = _default_notebook_base_path().rstrip('/')


ENVIRONMENT = os.getenv("ALGBLOGS_ENV", "prod")
SCHEDULE_INTERVAL = os.getenv("ALGBLOGS_DAILY_SCHEDULE_CRON", "0 2 * * *")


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
    schedule_interval=SCHEDULE_INTERVAL,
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
    'environment': ENVIRONMENT,
    'mode': 'daily',
    'notebook_base_path': NOTEBOOK_BASE_PATH,
    'dag_id': '{{ dag.dag_id }}',
    'run_id': '{{ run_id }}',
    'task_id': '{{ task.task_id }}',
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

    analytics_marts = DatabricksSubmitRunOperator(
        task_id='analytics_marts',
        databricks_conn_id='databricks_default',
        json=_serverless_submit_payload(
            run_name='algblogs-analytics-marts',
            task_key='analytics_marts',
            notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/analytics_marts",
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
        base_parameters=notebook_params,
    ),
    dag=dag,
)

# Compute end-to-end status (runs even when upstream fails)
def compute_final_status(**context):
    dag_run = context.get("dag_run")
    if dag_run is None:
        return {
            "status": "failed",
            "dq_passed": None,
            "dq_report_path": None,
            "failed_tasks": ["missing_dag_run"],
        }

    skip_task_ids = {"compute_final_status", "record_pipeline_metadata"}
    tis = [ti for ti in dag_run.get_task_instances() if ti.task_id not in skip_task_ids]

    failed = [ti for ti in tis if ti.state in {State.FAILED, State.UPSTREAM_FAILED}]
    status = "failed" if failed else "success"

    dq_ti = dag_run.get_task_instance("data_quality_validation")
    if dq_ti is None:
        dq_passed = None
    elif dq_ti.state == State.SUCCESS:
        dq_passed = True
    elif dq_ti.state == State.FAILED:
        dq_passed = False
    else:
        dq_passed = None

    ds = context.get("ds") or "unknown"
    dq_report_path = f"s3://algblogs-lakehouse-prod/dq-reports/{ds}/daily_batch"

    return {
        "status": status,
        "dq_passed": dq_passed,
        "dq_report_path": dq_report_path,
        "failed_tasks": [ti.task_id for ti in failed][:50],
    }


compute_status = PythonOperator(
    task_id="compute_final_status",
    python_callable=compute_final_status,
    trigger_rule=TriggerRule.ALL_DONE,
    dag=dag,
)

# Task: Pipeline Metadata Recording (runs even when upstream fails)
record_metadata = DatabricksSubmitRunOperator(
    task_id='record_pipeline_metadata',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-record-pipeline-metadata',
        task_key='record_pipeline_metadata',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/metadata/main",
        base_parameters={
            **notebook_params,
            'status': "{{ ti.xcom_pull(task_ids='compute_final_status')['status'] }}",
            'dq_passed': "{{ ti.xcom_pull(task_ids='compute_final_status')['dq_passed'] }}",
            'dq_report_path': "{{ ti.xcom_pull(task_ids='compute_final_status')['dq_report_path'] }}",
        },
    ),
    trigger_rule=TriggerRule.ALL_DONE,
    dag=dag,
)

# Define task dependencies
_ = raw_to_staged >> enrichment >> curated_products
_ = curated_products >> curated_feed >> data_quality_check
_ = [raw_to_staged, enrichment, curated_products, curated_feed, data_quality_check] >> compute_status >> record_metadata
