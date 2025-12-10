# Base Dockerfile that sets up the environment for BERT inference service
FROM python:3.11-slim-bookworm

WORKDIR /app

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install ML libraries (Pinned versions for stability)
RUN pip install --no-cache-dir \
    torch==2.2.0 \
    transformers==4.37.2 \
    onnx==1.15.0 \
    onnxruntime==1.17.0 \
    numpy==1.26.4

# Pre-download a tiny BERT model to avoid network timeouts during tests
RUN python3 -c "from transformers import AutoTokenizer, AutoModelForSequenceClassification; \
    name='prajjwal1/bert-tiny'; \
    AutoTokenizer.from_pretrained(name).save_pretrained('/app/model_source'); \
    AutoModelForSequenceClassification.from_pretrained(name, num_labels=2).save_pretrained('/app/model_source')"

RUN chmod 777 /app