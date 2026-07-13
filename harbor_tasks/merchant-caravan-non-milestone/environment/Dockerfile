FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
  asciinema \
  tmux \
  && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/caravan-verifier \
  && /opt/caravan-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

ENV PATH="/opt/caravan-verifier/bin:${PATH}" \
    PYTHONPATH="/app"

COPY caravan_rules/ /app/caravan_rules/
COPY trading-manual/ /app/trading-manual/
COPY market-data/ /app/market-data/
COPY examples/ /app/examples/
COPY --chmod=0755 bin/replay-caravan /app/bin/replay-caravan

CMD ["sleep", "infinity"]
