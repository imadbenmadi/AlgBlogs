# Databricks notebook source
# MAGIC %md
# MAGIC # Enrichment Pipeline - Emotion Classification
# MAGIC 
# MAGIC This notebook applies emotion classification to posts and comments:
# MAGIC - Load pre-trained emotion model
# MAGIC - Classify content into emotions: anger, joy, fear, sadness, neutral
# MAGIC - Store emotion scores for downstream analytics

# COMMAND ----------

from pyspark.sql.functions import col, udf, struct, explode
from pyspark.sql.types import ArrayType, StructType, StructField, StringType, FloatType
import sys

# Databricks provides `dbutils` in the notebook runtime. Keep a safe fallback for non-Databricks execution.
dbutils = globals().get("dbutils")


def _add_repo_to_syspath():
    candidates = []
    try:
        base = dbutils.widgets.get("notebook_base_path") if dbutils is not None else None
        if base:
            candidates.append(f"/Workspace{base}")
    except Exception:
        pass
    candidates.append('/Workspace/Repos/AlgBlogs')
    for candidate in candidates:
        if candidate and candidate not in sys.path:
            sys.path.append(candidate)


_add_repo_to_syspath()

from pipelines.utils import (
    get_spark_session, get_execution_date, read_from_iceberg,
    write_to_iceberg, PipelineContext
)

from schemas.enriched.posts_enriched_schema import posts_enriched_ddl
from schemas.enriched.comments_enriched_schema import comments_enriched_ddl


def _get_widget(name: str, default: str | None = None):
    try:
        if dbutils is not None:
            return dbutils.widgets.get(name)
    except Exception:
        pass
    return default


run_id = _get_widget("run_id")
dag_id = _get_widget("dag_id")
task_id = _get_widget("task_id")
pipeline_prefix = f"{dag_id}.{task_id}" if dag_id and task_id else None

# COMMAND ----------

execution_date = get_execution_date()
print(f"Execution Date: {execution_date}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Emotion Classification Model

# COMMAND ----------

from transformers import pipeline
import torch

# Load cached model
model_cache_dir = "/dbfs/mnt/models/emotion_classifier"

emotion_classifier = pipeline(
    "text-classification",
    model="j-hartmann/emotion-english-distilroberta-base",
    top_k=None,
    device=0 if torch.cuda.is_available() else -1,
    cache_dir=model_cache_dir
)

print("Emotion model loaded successfully")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define UDF for Emotion Classification

# COMMAND ----------

def classify_emotion_batch(texts):
    """
    Classify emotions for a batch of texts
    Returns list of emotion scores
    """
    try:
        results = emotion_classifier(texts)
        
        emotion_scores = []
        for result in results:
            scores = {item['label']: item['score'] for item in result}
            emotion_scores.append({
                'anger': scores.get('anger', 0.0),
                'joy': scores.get('joy', 0.0),
                'fear': scores.get('fear', 0.0),
                'sadness': scores.get('sadness', 0.0),
                'neutral': scores.get('neutral', 0.0),
            })
        
        return emotion_scores
    except Exception as e:
        print(f"Error in emotion classification: {e}")
        return [{'anger': 0.0, 'joy': 0.0, 'fear': 0.0, 'sadness': 0.0, 'neutral': 1.0}] * len(texts)

# Register UDF
emotion_schema = StructType([
    StructField("anger", FloatType(), False),
    StructField("joy", FloatType(), False),
    StructField("fear", FloatType(), False),
    StructField("sadness", FloatType(), False),
    StructField("neutral", FloatType(), False),
])

emotion_udf = udf(lambda text: classify_emotion_batch([text])[0], emotion_schema)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Posts

# COMMAND ----------

spark = get_spark_session("Emotion Enrichment")

# Ensure target tables exist
spark.sql(posts_enriched_ddl)
spark.sql(comments_enriched_ddl)

with PipelineContext(f"{pipeline_prefix}.posts" if pipeline_prefix else "emotion_enrichment_posts", run_id=run_id) as ctx:
    
    # Read staged posts
    df_posts = read_from_iceberg(
        spark,
        catalog="algblogs_catalog",
        database="staged",
        table="posts_clean",
        date_filter=execution_date
    )
    
    input_count = df_posts.count()
    print(f"Processing {input_count} posts")
    
    # Apply emotion classification
    df_with_emotion = df_posts.withColumn(
        "emotion_scores",
        emotion_udf(col("body"))
    )
    
    # Expand emotion scores into separate columns
    df_enriched = df_with_emotion \
        .withColumn("anger", col("emotion_scores.anger")) \
        .withColumn("joy", col("emotion_scores.joy")) \
        .withColumn("fear", col("emotion_scores.fear")) \
        .withColumn("sadness", col("emotion_scores.sadness")) \
        .withColumn("neutral", col("emotion_scores.neutral")) \
        .drop("emotion_scores")
    
    # Write to enriched table
    write_to_iceberg(
        df_enriched,
        catalog="algblogs_catalog",
        database="enriched",
        table="posts_enriched",
        mode="overwrite",
        partition_by=["date"]
    )
    
    ctx.set_metrics(input_count, input_count)
    print(f"Successfully enriched {input_count} posts with emotion scores")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Process Comments

# COMMAND ----------

with PipelineContext(f"{pipeline_prefix}.comments" if pipeline_prefix else "emotion_enrichment_comments", run_id=run_id) as ctx:
    
    # Read staged comments
    df_comments = read_from_iceberg(
        spark,
        catalog="algblogs_catalog",
        database="staged",
        table="comments_clean",
        date_filter=execution_date
    )
    
    input_count = df_comments.count()
    print(f"Processing {input_count} comments")
    
    # Apply emotion classification
    df_with_emotion = df_comments.withColumn(
        "emotion_scores",
        emotion_udf(col("body"))
    )
    
    # Expand emotion scores
    df_enriched = df_with_emotion \
        .withColumn("anger", col("emotion_scores.anger")) \
        .withColumn("joy", col("emotion_scores.joy")) \
        .withColumn("fear", col("emotion_scores.fear")) \
        .withColumn("sadness", col("emotion_scores.sadness")) \
        .withColumn("neutral", col("emotion_scores.neutral")) \
        .drop("emotion_scores")
    
    # Write to enriched table
    write_to_iceberg(
        df_enriched,
        catalog="algblogs_catalog",
        database="enriched",
        table="comments_enriched",
        mode="overwrite",
        partition_by=["date"]
    )
    
    ctx.set_metrics(input_count, input_count)
    print(f"Successfully enriched {input_count} comments with emotion scores")

# COMMAND ----------

if dbutils is not None:
    dbutils.notebook.exit("Success: Emotion enrichment completed")
print("Success: Emotion enrichment completed")
