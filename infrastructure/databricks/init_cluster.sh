#!/bin/bash
# Databricks cluster initialization script
# This script runs when a cluster starts

set -e

echo "Starting AlgBlogs cluster initialization..."

# Install additional system packages
sudo apt-get update
sudo apt-get install -y jq curl

# Install Python packages
/databricks/python/bin/pip install --upgrade pip
/databricks/python/bin/pip install \
    great-expectations==0.18.0 \
    pydantic==2.0.0 \
    transformers==4.35.0 \
    torch==2.1.0 \
    scikit-learn==1.3.0 \
    pandas==2.1.0 \
    pyarrow==14.0.0

# Download and cache emotion classification models
echo "Downloading emotion classification models..."
python3 << 'PYTHON_SCRIPT'
from transformers import pipeline
import os

# Cache directory
cache_dir = "/dbfs/mnt/models/emotion_classifier"
os.makedirs(cache_dir, exist_ok=True)

# Load and cache the model
classifier = pipeline(
    "text-classification",
    model="j-hartmann/emotion-english-distilroberta-base",
    top_k=None,
    cache_dir=cache_dir
)
print("Emotion model cached successfully")
PYTHON_SCRIPT

echo "Cluster initialization completed successfully!"
