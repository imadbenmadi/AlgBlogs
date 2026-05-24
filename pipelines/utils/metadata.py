"""
Pipeline metadata tracking utilities
"""
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, TimestampType, IntegerType, BooleanType
from datetime import datetime
from typing import Dict, Any
import uuid


def record_pipeline_metadata(run_info: Dict[str, Any]):
    """
    Record pipeline run metadata to tracking table
    
    Args:
        run_info: Dictionary containing run information
    """
    spark = SparkSession.getActiveSession()

    # Ensure tracking table exists
    try:
        from schemas.curated.pipeline_runs_schema import pipeline_runs_ddl
        spark.sql(pipeline_runs_ddl)
    except Exception as e:
        print(f"Warning: could not ensure pipeline_runs table exists: {e}")
    
    def _normalize_status(value: Any) -> str:
        if value is None:
            return "running"
        s = str(value).strip().lower()
        if s in {"success", "succeeded", "ok", "passed", "true", "1"}:
            return "success"
        if s in {"failed", "failure", "error", "false", "0"}:
            return "failed"
        if s in {"running", "in_progress", "in-progress", "started"}:
            return "running"
        # Backwards compatibility for prior DAGs
        if s == "success":
            return "success"
        if s == "failed":
            return "failed"
        return s

    # Create metadata record
    metadata = {
        "run_id": run_info.get("run_id", str(uuid.uuid4())),
        "pipeline_name": run_info.get("pipeline_name", "unknown"),
        "start_time": run_info.get("start_time", datetime.now()),
        "end_time": run_info.get("end_time"),
        "status": _normalize_status(run_info.get("status", "running")),
        "rows_in": run_info.get("rows_in"),
        "rows_out": run_info.get("rows_out"),
        "dq_passed": run_info.get("dq_passed"),
        "dq_report_path": run_info.get("dq_report_path"),
        "error_message": run_info.get("error_message"),
    }
    
    # Create DataFrame
    schema = StructType([
        StructField("run_id", StringType(), False),
        StructField("pipeline_name", StringType(), False),
        StructField("start_time", TimestampType(), False),
        StructField("end_time", TimestampType(), True),
        StructField("status", StringType(), False),
        StructField("rows_in", IntegerType(), True),
        StructField("rows_out", IntegerType(), True),
        StructField("dq_passed", BooleanType(), True),
        StructField("dq_report_path", StringType(), True),
        StructField("error_message", StringType(), True),
    ])
    
    df = spark.createDataFrame([metadata], schema)
    
    # Write to metadata table
    try:
        df.writeTo("algblogs_catalog.metadata.pipeline_runs").append()
    except Exception as e:
        print(f"Failed to record pipeline metadata: {e}")


class PipelineContext:
    """
    Context manager for pipeline execution with automatic metadata recording
    """
    
    def __init__(self, pipeline_name: str, run_id: str | None = None):
        self.pipeline_name = pipeline_name
        self.run_id = run_id or str(uuid.uuid4())
        self.start_time = None
        self.end_time = None
        self.rows_in = None
        self.rows_out = None
        self.dq_passed = None
        self.dq_report_path = None
        self.error_message = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        print(f"Starting pipeline: {self.pipeline_name}")
        print(f"Run ID: {self.run_id}")
        
        # Record start
        record_pipeline_metadata({
            "run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "start_time": self.start_time,
            "status": "running"
        })
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = datetime.now()
        
        if exc_type is not None:
            status = "failed"
            self.error_message = str(exc_val)
        else:
            status = "success"
        
        # Record completion
        record_pipeline_metadata({
            "run_id": self.run_id,
            "pipeline_name": self.pipeline_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": status,
            "rows_in": self.rows_in,
            "rows_out": self.rows_out,
            "dq_passed": self.dq_passed,
            "dq_report_path": self.dq_report_path,
            "error_message": self.error_message,
        })
        
        duration = (self.end_time - self.start_time).total_seconds()
        print(f"Pipeline completed: {status}")
        print(f"Duration: {duration:.2f} seconds")
        
        # Don't suppress exceptions
        return False
    
    def set_metrics(self, rows_in: int, rows_out: int):
        """Set row count metrics"""
        self.rows_in = rows_in
        self.rows_out = rows_out
    
    def set_dq_results(self, passed: bool, report_path: str):
        """Set data quality results"""
        self.dq_passed = passed
        self.dq_report_path = report_path
