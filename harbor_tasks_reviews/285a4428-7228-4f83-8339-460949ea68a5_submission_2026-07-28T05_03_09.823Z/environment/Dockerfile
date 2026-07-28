FROM public.ecr.aws/docker/library/golang:1.24-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac

# Runtime tools the task and the agent runtime require.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        asciinema \
        ca-certificates \
        curl \
        jq \
        procps \
        tmux \
    && rm -rf /var/lib/apt/lists/*

# uv (version-pinned, sha256-verified).
ARG UV_VERSION=0.5.13
ARG UV_SHA256=0127da50d3c361d094545aab32921bbce856b3fcc24f1d10436a6426b3f16330
RUN curl -fsSL "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/uv-x86_64-unknown-linux-gnu.tar.gz" -o /tmp/uv.tar.gz \
    && echo "${UV_SHA256}  /tmp/uv.tar.gz" | sha256sum -c - \
    && tar -xzf /tmp/uv.tar.gz -C /usr/local/bin --strip-components=1 \
    && rm /tmp/uv.tar.gz \
    && uv --version

# Install pytest as a uv tool with its runtime extras baked in, so the
# checks can run with no network access.
RUN uv tool install --python 3.13 \
        --with pytest-json-ctrf==0.3.5 \
        pytest==8.4.1 \
    && /root/.local/share/uv/tools/pytest/bin/pytest --version
ENV PATH="/root/.local/bin:/usr/local/go/bin:${PATH}"
RUN ln -sf /usr/local/go/bin/go /usr/local/bin/go \
    && ln -sf /usr/local/go/bin/gofmt /usr/local/bin/gofmt \
    && ln -sf /root/.local/bin/pytest /usr/local/bin/pytest

WORKDIR /app

# Copy the project source. Everything is pure standard library, so there is
# no module download step.
COPY app/ /app/

# Pre-build ip6plan so the audit starts from a working install.
RUN go build -o /usr/local/bin/ip6plan ./cmd/ip6plan \
    && chmod +x /app/scripts/*.sh \
    && mkdir -p /output /app/logs
