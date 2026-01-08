"""
AlgBlogs Daily Batch Pipeline DAG
Orchestrates the complete data pipeline from raw to curated
"""
import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.databricks.operators.databricks import DatabricksSubmitRunOperator
from airflow.operators.python import PythonOperator
from airflow.utils.task_group import TaskGroup


NOTEBOOK_BASE_PATH = os.getenv('DATABRICKS_NOTEBOOK_BASE_PATH', '/Repos/AlgBlogs').rstrip('/')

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
    schedule_interval='0 2 * * *',  # 2 AM daily
    start_date=datetime(2024, 1, 1),
    catchup=False,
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

# Cluster configuration for pipeline tasks
cluster_config = {
    'spark_version': '13.3.x-scala2.12',
    'node_type_id': 'i3.xlarge',
    'driver_node_type_id': 'i3.xlarge',
    'autoscale': {
        'min_workers': 2,
        'max_workers': 8,
    },
    'spark_conf': {
        'spark.sql.adaptive.enabled': 'true',
        'spark.databricks.delta.optimizeWrite.enabled': 'true',
        'spark.sql.catalog.algblogs_catalog': 'org.apache.iceberg.spark.SparkCatalog',
        'spark.sql.catalog.algblogs_catalog.type': 'glue',
    },
    'aws_attributes': {
        'availability': 'SPOT_WITH_FALLBACK',
    },
}

# Task 1: Raw to Staged
raw_to_staged = DatabricksSubmitRunOperator(
    task_id='raw_to_staged',
    databricks_conn_id='databricks_default',
    new_cluster=cluster_config,
    notebook_task={
        'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/raw_to_staged/main",
        'base_parameters': notebook_params,
    },
    dag=dag,
)

# Task 2: Enrichment
enrichment = DatabricksSubmitRunOperator(
    task_id='enrichment',
    databricks_conn_id='databricks_default',
    new_cluster=cluster_config,
    notebook_task={
        'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/enrichment/main",
        'base_parameters': notebook_params,
    },
    dag=dag,
)

# Task Group: Curated Data Products
with TaskGroup('curated_products', dag=dag) as curated_products:
    
    curated_trends = DatabricksSubmitRunOperator(
        task_id='trends',
        databricks_conn_id='databricks_default',
        new_cluster=cluster_config,
        notebook_task={
            'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/curated/trends",
            'base_parameters': notebook_params,
        },
    )
    
    curated_emotion = DatabricksSubmitRunOperator(
        task_id='emotion',
        databricks_conn_id='databricks_default',
        new_cluster=cluster_config,
        notebook_task={
            'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/curated/emotion",
            'base_parameters': notebook_params,
        },
    )
    
    curated_moderation = DatabricksSubmitRunOperator(
        task_id='moderation',
        databricks_conn_id='databricks_default',
        new_cluster=cluster_config,
        notebook_task={
            'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/curated/moderation",
            'base_parameters': notebook_params,
        },
    )
    
    community_health = DatabricksSubmitRunOperator(
        task_id='community_health',
        databricks_conn_id='databricks_default',
        new_cluster=cluster_config,
        notebook_task={
            'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/curated/community_health",
            'base_parameters': notebook_params,
        },
    )

# Task: Feed Generation (depends on trends and emotion)
curated_feed = DatabricksSubmitRunOperator(
    task_id='curated_feed',
    databricks_conn_id='databricks_default',
    new_cluster=cluster_config,
    notebook_task={
        'notebook_path': f"{NOTEBOOK_BASE_PATH}/pipelines/curated/feed",
        'base_parameters': notebook_params,
    },
    dag=dag,
)

# Task: Data Quality Validation
def validate_data_quality(**context):
    """Validate data quality metrics"""
    from pipelines.utils.data_quality import DataQualityValidator
    
    execution_date = context['ds']
    validator = DataQualityValidator(execution_date)
    
    results = validator.run_all_checks()
    
    if not results['passed']:
        raise Exception(f"Data quality checks failed: {results['failures']}")
    
    return results

data_quality_check = PythonOperator(
    task_id='data_quality_validation',
    python_callable=validate_data_quality,
    provide_context=True,
    dag=dag,
)

# Task: Pipeline Metadata Recording
def record_pipeline_run(**context):
    """Record pipeline run metadata"""
    from pipelines.utils.metadata import record_pipeline_metadata
    
    run_info = {
        'run_id': context['run_id'],
        'execution_date': context['ds'],
        'dag_id': context['dag'].dag_id,
        'status': 'SUCCESS',
    }
    
    record_pipeline_metadata(run_info)
    return run_info

record_metadata = PythonOperator(
    task_id='record_pipeline_metadata',
    python_callable=record_pipeline_run,
    provide_context=True,
    dag=dag,
)

# Define task dependencies
raw_to_staged >> enrichment >> curated_products
curated_products >> curated_feed >> data_quality_check >> record_metadata
