FROM python:3.13-slim-bookworm

WORKDIR /app

RUN pip install --no-cache-dir \
    uv==0.7.13 \
    pytest==8.4.1

COPY harness.py /app/harness.py
COPY levels/ /app/levels/
