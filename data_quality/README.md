# Data Quality Framework

This directory contains **reference** Great Expectations expectation suites.

The current Databricks pipelines run data quality checks via `pipelines.utils.DataQualityValidator` and also write reports to S3.

## Structure

```
data_quality/
├── expectations/       # Expectation suites (validation rules)
│   ├── posts_clean_suite.json
│   ├── engagement_clean_suite.json
│   └── topic_trends_daily_suite.json
└── checkpoints/       # Checkpoints (validation execution config)
```

## Expectation Suites

### posts_clean_suite

Validates staged posts data:

-   `post_id` is unique and not null
-   `created_at` is not null
-   `wilaya_id` is between 1-58
-   `language` is in ["ar", "fr", "en"]
-   Content metrics are integers

### engagement_clean_suite

Validates engagement events:

-   `event_id` is unique
-   `event_type` is in valid set
-   Required fields are not null
-   `wilaya_id` is in valid range

### topic_trends_daily_suite

Validates trend data:

-   `trend_score` is between 0-100
-   `trend_type` is "event" or "organic"
-   Metrics are proper integers
-   Row count is reasonable

## Usage

### In PySpark Pipeline

```python
from pipelines.utils import DataQualityValidator

# Create validator
validator = DataQualityValidator(execution_date)

# Validate staged data
result = validator.validate_staged_posts(df_posts)

if not result['passed']:
    raise Exception(f"DQ checks failed: {result['failures']}")
```

### Manual Validation (optional)

```python
from great_expectations.data_context import DataContext
from pyspark.sql import SparkSession

# Initialize
context = DataContext()
spark = SparkSession.builder.getOrCreate()

# Load data
df = spark.table("algblogs_catalog.staged.posts_clean")

# Run validation
results = context.run_checkpoint(
    checkpoint_name="posts_clean_checkpoint",
    batch_request={
        "runtime_parameters": {
            "batch_data": df
        }
    }
)

# Check results
if results["success"]:
    print("Validation passed!")
else:
    print("Validation failed!")
    print(results)
```

## Adding New Expectations

1. **Create expectation suite**:

```json
{
    "suite_name": "my_new_suite",
    "expectations": [
        {
            "expectation_type": "expect_column_to_exist",
            "kwargs": {
                "column": "my_column"
            }
        }
    ]
}
```

2. **Test the suite**:

```python
validator.validate_new_table(df_new_table)
```

3. **Add to pipeline**:

```python
# In pipeline code
dq_result = validator.validate_new_table(df)
if not dq_result['passed']:
    raise Exception("DQ failed")
```

## Common Expectations

### Column Existence

```json
{
    "expectation_type": "expect_column_to_exist",
    "kwargs": { "column": "column_name" }
}
```

### Not Null

```json
{
    "expectation_type": "expect_column_values_to_not_be_null",
    "kwargs": { "column": "column_name" }
}
```

### Unique Values

```json
{
    "expectation_type": "expect_column_values_to_be_unique",
    "kwargs": { "column": "column_name" }
}
```

### Value Range

```json
{
    "expectation_type": "expect_column_values_to_be_between",
    "kwargs": {
        "column": "column_name",
        "min_value": 0,
        "max_value": 100
    }
}
```

### Value Set

```json
{
    "expectation_type": "expect_column_values_to_be_in_set",
    "kwargs": {
        "column": "column_name",
        "value_set": ["value1", "value2", "value3"]
    }
}
```

### Data Type

```json
{
    "expectation_type": "expect_column_values_to_be_of_type",
    "kwargs": {
        "column": "column_name",
        "type_": "IntegerType"
    }
}
```

## DQ Reports

Failed validations generate reports stored in S3:

```
s3://algblogs-lakehouse-prod/dq-reports/
├── posts_clean/
│   └── 2024-01-15/
│       └── validation_report.json
├── engagement_clean/
│   └── 2024-01-15/
│       └── validation_report.json
└── topic_trends_daily/
    └── 2024-01-15/
        └── validation_report.json
```

## Best Practices

1. **Start Simple**: Begin with basic expectations (not null, exists)
2. **Add Gradually**: Expand expectations as you understand the data
3. **Document**: Add notes explaining why each expectation exists
4. **Review Regularly**: Update expectations as data evolves
5. **Don't Over-validate**: Focus on critical business rules
6. **Test Locally**: Validate expectations on sample data first
7. **Monitor**: Track DQ trends over time

## Troubleshooting

### High False Positive Rate

-   Review expectation thresholds
-   Adjust for data seasonality
-   Consider using quantiles instead of fixed values

### Performance Issues

-   Validate on sample data first
-   Use partition-level validation
-   Run less critical checks less frequently

### Failed Expectations

1. Check if data issue or expectation issue
2. Review recent data changes
3. Check upstream pipeline logs
4. Document and escalate if needed
