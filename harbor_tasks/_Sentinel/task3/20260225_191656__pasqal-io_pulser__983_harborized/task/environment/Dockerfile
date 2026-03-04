FROM python:3.11-slim
WORKDIR /app
COPY repo/ .
COPY frozen-requirements.txt /tmp/frozen-requirements.txt
RUN pip install --no-cache-dir -r /tmp/frozen-requirements.txt 2>/dev/null || true
RUN pip install --no-cache-dir -e . 2>/dev/null || pip install --no-cache-dir -r requirements.txt 2>/dev/null || true
RUN pip install pytest 2>/dev/null || true
CMD ["sh", "-c", "python -m pytest"]
RUN mkdir -p /installed-agent
RUN command -v patch >/dev/null 2>&1 || ( (apt-get update && apt-get install -y --no-install-recommends patch && rm -rf /var/lib/apt/lists/*) 2>/dev/null || apk add --no-cache patch 2>/dev/null || yum install -y patch 2>/dev/null || true )
