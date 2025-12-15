FROM python:3.13-slim-bookworm

WORKDIR /app

# Copy the test cases data
COPY data/ /app/data/

# Copy the regex golf engine
COPY regex_golf_engine.py /app/regex_golf_engine.py
RUN chmod +x /app/regex_golf_engine.py
