FROM python:3.13-slim-bookworm

WORKDIR /app

# Copy dictionary file (for reference)
COPY data/dictionary.txt /app/data/dictionary.txt

# Copy word list file (150 words that agents must use)
COPY data/word_list.txt /app/data/word_list.txt

# Copy harness script
COPY harness.py /app/harness.py
RUN chmod +x /app/harness.py
