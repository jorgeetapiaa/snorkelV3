FROM python:3.13-slim-bookworm

RUN pip install --no-cache-dir \
    numpy==2.1.1

# Create application directory
RUN mkdir -p /app/output

WORKDIR /app

# Copy word list to container
COPY wordlist.txt /app/wordlist.txt

