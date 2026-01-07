"""
Staged posts clean schema definition
Cleaned and standardized posts data
"""
from pyspark.sql.types import (
    StructType, StructField, StringType, TimestampType,
    IntegerType, ArrayType, DoubleType
)

posts_clean_schema = StructType([
    StructField("post_id", StringType(), nullable=False),
    StructField("user_id", StringType(), nullable=False),
    StructField("created_at", TimestampType(), nullable=False),
    StructField("date", StringType(), nullable=False),  # YYYY-MM-DD for partitioning
    StructField("wilaya_id", IntegerType(), nullable=False),
    StructField("wilaya_name", StringType(), nullable=False),
    StructField("topic_id", StringType(), nullable=True),
    StructField("tags", ArrayType(StringType()), nullable=True),
    StructField("title", StringType(), nullable=False),
    StructField("body", StringType(), nullable=False),
    StructField("language", StringType(), nullable=False),
    StructField("source", StringType(), nullable=False),
    StructField("content_length", IntegerType(), nullable=False),
    StructField("word_count", IntegerType(), nullable=False),
    StructField("processing_timestamp", TimestampType(), nullable=False),
])

posts_clean_table_properties = {
    "format-version": "2",
    "write.format.default": "parquet",
    "write.parquet.compression-codec": "snappy",
}

posts_clean_partition_spec = ["date"]

posts_clean_description = """
Cleaned and standardized posts data.
Deduplication applied, timestamps normalized, wilaya names added.
"""

posts_clean_ddl = """
CREATE TABLE IF NOT EXISTS algblogs_catalog.staged.posts_clean (
    post_id STRING NOT NULL,
    user_id STRING NOT NULL,
    created_at TIMESTAMP NOT NULL,
    date STRING NOT NULL,
    wilaya_id INT NOT NULL,
    wilaya_name STRING NOT NULL,
    topic_id STRING,
    tags ARRAY<STRING>,
    title STRING NOT NULL,
    body STRING NOT NULL,
    language STRING NOT NULL,
    source STRING NOT NULL,
    content_length INT NOT NULL,
    word_count INT NOT NULL,
    processing_timestamp TIMESTAMP NOT NULL
)
USING iceberg
PARTITIONED BY (date)
TBLPROPERTIES (
    'format-version' = '2',
    'write.format.default' = 'parquet',
    'write.parquet.compression-codec' = 'snappy'
)
LOCATION 's3://algblogs-lakehouse-prod/staged/posts_clean/'
"""

# Algeria wilayas reference (1-58)
ALGERIA_WILAYAS = {
    1: "Adrar", 2: "Chlef", 3: "Laghouat", 4: "Oum El Bouaghi", 5: "Batna",
    6: "Béjaïa", 7: "Biskra", 8: "Béchar", 9: "Blida", 10: "Bouira",
    11: "Tamanrasset", 12: "Tébessa", 13: "Tlemcen", 14: "Tiaret", 15: "Tizi Ouzou",
    16: "Algiers", 17: "Djelfa", 18: "Jijel", 19: "Sétif", 20: "Saïda",
    21: "Skikda", 22: "Sidi Bel Abbès", 23: "Annaba", 24: "Guelma", 25: "Constantine",
    26: "Médéa", 27: "Mostaganem", 28: "M'Sila", 29: "Mascara", 30: "Ouargla",
    31: "Oran", 32: "El Bayadh", 33: "Illizi", 34: "Bordj Bou Arréridj", 35: "Boumerdès",
    36: "El Tarf", 37: "Tindouf", 38: "Tissemsilt", 39: "El Oued", 40: "Khenchela",
    41: "Souk Ahras", 42: "Tipaza", 43: "Mila", 44: "Aïn Defla", 45: "Naâma",
    46: "Aïn Témouchent", 47: "Ghardaïa", 48: "Relizane", 49: "Timimoun", 50: "Bordj Badji Mokhtar",
    51: "Ouled Djellal", 52: "Béni Abbès", 53: "In Salah", 54: "In Guezzam", 55: "Touggourt",
    56: "Djanet", 57: "El M'Ghair", 58: "El Meniaa"
}
