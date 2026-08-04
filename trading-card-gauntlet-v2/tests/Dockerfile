FROM public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    python3 \
    python3-venv \
 && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/gauntlet-verifier \
 && /opt/gauntlet-verifier/bin/pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5
ENV PATH="/opt/gauntlet-verifier/bin:${PATH}"

# Bake the sealed game engine into /app so the verifier can replay the uploaded
# policy against it. Harbor uploads only /app/duelist.ts on top of this tree.
COPY sealed/ /app/

# Separate-mode verifiers do not receive an upload of tests/, so the image owns /tests.
COPY . /tests/
