FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        binutils \
        bison \
        bsdextrautils \
        build-essential \
        flex \
        groff-base \
        libncursesw5-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

RUN mkdir -p /app /logs/verifier /tests

COPY --chmod=0755 test.sh /tests/test.sh
COPY test_outputs.py /tests/test_outputs.py
COPY tight_passage_behavior.c /tests/tight_passage_behavior.c

WORKDIR /app
