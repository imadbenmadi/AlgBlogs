"""
AlgBlogs Backfill DAG
Supports backfilling historical data for specific date ranges
"""
import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksSubmitRunOperator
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


def _serverless_submit_payload(*, run_name: str, task_key: str, notebook_path: str, base_parameters: dict) -> dict:
    """Create a Databricks Jobs submit-run payload for serverless-only workspaces.

    This Databricks workspace runs Jobs on serverless compute by default and
    rejects explicit cluster specifications. Omit compute configuration entirely
    and only provide the notebook task.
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
    'email': ['data-alerts@algblogs.com'],
    'retries': 1,
    'retry_delay': timedelta(minutes=10),
}

dag = DAG(
    'algblogs_backfill_pipeline',
    default_args=default_args,
    description='Backfill pipeline for historical data',
    schedule_interval=None,  # Manual trigger only
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=['algblogs', 'backfill', 'adhoc'],
)

def validate_backfill_params(**context):
    """Validate backfill parameters"""
    conf = context['dag_run'].conf
    
    required_params = ['start_date', 'end_date']
    for param in required_params:
        if param not in conf:
            raise ValueError(f"Missing required parameter: {param}")
    
    # Validate date format
    try:
        start = datetime.strptime(conf['start_date'], '%Y-%m-%d')
        end = datetime.strptime(conf['end_date'], '%Y-%m-%d')
        
        if start > end:
            raise ValueError("start_date must be before end_date")
        
        if (end - start).days > 90:
            raise ValueError("Backfill range cannot exceed 90 days")
            
    except ValueError as e:
        raise ValueError(f"Invalid date format. Use YYYY-MM-DD: {e}")
    
    return conf

validate_params = PythonOperator(
    task_id='validate_backfill_params',
    python_callable=validate_backfill_params,
    provide_context=True,
    dag=dag,
)


backfill_notebook_params = {
    'start_date': "{{ dag_run.conf.get('start_date') }}",
    'end_date': "{{ dag_run.conf.get('end_date') }}",
    'mode': 'backfill',
    'notebook_base_path': NOTEBOOK_BASE_PATH,
    'environment': ENVIRONMENT,
    'dag_id': '{{ dag.dag_id }}',
    'run_id': '{{ run_id }}',
    'task_id': '{{ task.task_id }}',
}

# Backfill tasks
backfill_raw_to_staged = DatabricksSubmitRunOperator(
    task_id='backfill_raw_to_staged',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-backfill-raw-to-staged',
        task_key='backfill_raw_to_staged',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/raw_to_staged/main",
        base_parameters=backfill_notebook_params,
    ),
    dag=dag,
)

backfill_enrichment = DatabricksSubmitRunOperator(
    task_id='backfill_enrichment',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-backfill-enrichment',
        task_key='backfill_enrichment',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/enrichment/main",
        base_parameters=backfill_notebook_params,
    ),
    dag=dag,
)

backfill_curated = DatabricksSubmitRunOperator(
    task_id='backfill_curated',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-backfill-curated',
        task_key='backfill_curated',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/curated/backfill_all",
        base_parameters=backfill_notebook_params,
    ),
    dag=dag,
)


def compute_final_status(**context):
    dag_run = context.get("dag_run")
    if dag_run is None:
        return {"status": "failed", "failed_tasks": ["missing_dag_run"]}

    skip_task_ids = {"compute_final_status", "record_pipeline_metadata"}
    tis = [ti for ti in dag_run.get_task_instances() if ti.task_id not in skip_task_ids]
    failed = [ti for ti in tis if ti.state in {State.FAILED, State.UPSTREAM_FAILED}]
    return {
        "status": "failed" if failed else "success",
        "failed_tasks": [ti.task_id for ti in failed][:50],
    }


compute_status = PythonOperator(
    task_id="compute_final_status",
    python_callable=compute_final_status,
    trigger_rule=TriggerRule.ALL_DONE,
    dag=dag,
)


record_metadata = DatabricksSubmitRunOperator(
    task_id='record_pipeline_metadata',
    databricks_conn_id='databricks_default',
    json=_serverless_submit_payload(
        run_name='algblogs-record-backfill-metadata',
        task_key='record_pipeline_metadata',
        notebook_path=f"{NOTEBOOK_BASE_PATH}/pipelines/metadata/main",
        base_parameters={
            **backfill_notebook_params,
            'status': "{{ ti.xcom_pull(task_ids='compute_final_status')['status'] }}",
        },
    ),
    trigger_rule=TriggerRule.ALL_DONE,
    dag=dag,
)

# Dependencies
validate_params >> backfill_raw_to_staged >> backfill_enrichment >> backfill_curated

[validate_params, backfill_raw_to_staged, backfill_enrichment, backfill_curated] >> compute_status >> record_metadata
