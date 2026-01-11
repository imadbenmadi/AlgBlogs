"""Data quality validation utilities.

Note: This module intentionally avoids hard dependencies on Great Expectations.
The project currently implements DQ checks using Spark DataFrame computations
so the pipelines can run in Databricks Serverless environments without
requiring additional libraries.
"""
from pyspark.sql import DataFrame
from typing import Dict, List, Any
import json
from datetime import datetime


class DataQualityValidator:
    """
    Data Quality validator using Great Expectations
    """
    
    def __init__(self, execution_date: str):
        self.execution_date = execution_date
        self.results = []
    
    def validate_staged_posts(self, df: DataFrame) -> Dict[str, Any]:
        """
        Validate staged posts data
        """
        validations = {
            "post_id_not_null": self._check_not_null(df, "post_id"),
            "created_at_not_null": self._check_not_null(df, "created_at"),
            "wilaya_id_valid_range": self._check_wilaya_range(df),
            "duplicate_check": self._check_duplicates(df, "post_id"),
        }
        
        return self._compile_results("staged_posts_clean", validations)
    
    def validate_staged_engagement(self, df: DataFrame) -> Dict[str, Any]:
        """
        Validate staged engagement events
        """
        valid_event_types = ["view", "upvote", "downvote", "report", "comment", "share"]
        
        validations = {
            "event_type_valid": self._check_enum_values(df, "event_type", valid_event_types),
            "event_id_not_null": self._check_not_null(df, "event_id"),
            "created_at_not_null": self._check_not_null(df, "created_at"),
        }
        
        return self._compile_results("staged_engagement_clean", validations)
    
    def validate_curated_trends(self, df: DataFrame) -> Dict[str, Any]:
        """
        Validate curated trends data
        """
        validations = {
            "trend_score_range": self._check_numeric_range(df, "trend_score", 0, 100),
            "completeness": self._check_completeness(df),
        }
        
        return self._compile_results("topic_trends_daily", validations)
    
    def _check_not_null(self, df: DataFrame, column: str) -> Dict[str, Any]:
        """Check for null values in column"""
        total_count = df.count()
        null_count = df.filter(df[column].isNull()).count()
        
        return {
            "passed": null_count == 0,
            "total_count": total_count,
            "null_count": null_count,
            "success_rate": (total_count - null_count) / total_count if total_count > 0 else 0
        }
    
    def _check_wilaya_range(self, df: DataFrame) -> Dict[str, Any]:
        """Check if wilaya_id is in valid range (1-58)"""
        total_count = df.count()
        invalid_count = df.filter(
            (df["wilaya_id"] < 1) | (df["wilaya_id"] > 58)
        ).count()
        
        return {
            "passed": invalid_count == 0,
            "total_count": total_count,
            "invalid_count": invalid_count,
            "success_rate": (total_count - invalid_count) / total_count if total_count > 0 else 0
        }
    
    def _check_duplicates(self, df: DataFrame, column: str) -> Dict[str, Any]:
        """Check for duplicate values"""
        total_count = df.count()
        distinct_count = df.select(column).distinct().count()
        duplicate_count = total_count - distinct_count
        
        duplicate_rate = duplicate_count / total_count if total_count > 0 else 0
        
        return {
            "passed": duplicate_rate < 0.01,  # Less than 1% duplicates
            "total_count": total_count,
            "distinct_count": distinct_count,
            "duplicate_count": duplicate_count,
            "duplicate_rate": duplicate_rate
        }
    
    def _check_enum_values(self, df: DataFrame, column: str, valid_values: List[str]) -> Dict[str, Any]:
        """Check if column values are in allowed enum"""
        total_count = df.count()
        invalid_count = df.filter(~df[column].isin(valid_values)).count()
        
        return {
            "passed": invalid_count == 0,
            "total_count": total_count,
            "invalid_count": invalid_count,
            "success_rate": (total_count - invalid_count) / total_count if total_count > 0 else 0
        }
    
    def _check_numeric_range(self, df: DataFrame, column: str, min_val: float, max_val: float) -> Dict[str, Any]:
        """Check if numeric column is within range"""
        total_count = df.count()
        out_of_range_count = df.filter(
            (df[column] < min_val) | (df[column] > max_val)
        ).count()
        
        return {
            "passed": out_of_range_count == 0,
            "total_count": total_count,
            "out_of_range_count": out_of_range_count,
            "success_rate": (total_count - out_of_range_count) / total_count if total_count > 0 else 0
        }
    
    def _check_completeness(self, df: DataFrame) -> Dict[str, Any]:
        """Check overall data completeness"""
        total_count = df.count()
        
        return {
            "passed": total_count > 0,
            "total_count": total_count
        }
    
    def _compile_results(self, table_name: str, validations: Dict) -> Dict[str, Any]:
        """Compile validation results"""
        all_passed = all(v["passed"] for v in validations.values())
        
        result = {
            "table": table_name,
            "execution_date": self.execution_date,
            "timestamp": datetime.now().isoformat(),
            "passed": all_passed,
            "validations": validations
        }
        
        self.results.append(result)
        return result
    
    def run_all_checks(self) -> Dict[str, Any]:
        """Run all validation checks"""
        return {
            "execution_date": self.execution_date,
            "passed": all(r["passed"] for r in self.results),
            "results": self.results,
            "failures": [r for r in self.results if not r["passed"]]
        }
    
    def save_report(self, s3_path: str):
        """Save DQ report to S3"""
        report = self.run_all_checks()
        report_json = json.dumps(report, indent=2)
        
        # Save to S3
        from pyspark.sql import SparkSession
        spark = SparkSession.getActiveSession()
        sc = spark.sparkContext
        
        rdd = sc.parallelize([report_json])
        rdd.saveAsTextFile(s3_path)
