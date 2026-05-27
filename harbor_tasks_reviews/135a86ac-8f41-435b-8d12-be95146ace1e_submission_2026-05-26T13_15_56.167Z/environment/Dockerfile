FROM golang:1.23-bookworm@sha256:167053a2bb901972bf2c1611f8f52c44d5fe7e762e5cab213708d82c421614db

# Headless agent harnesses (e.g. terminus-2/tmux) expect tmux, TERM, and a socket dir.
ENV DEBIAN_FRONTEND=noninteractive
ENV TERM=xterm
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8
ENV TMUX_TMPDIR=/var/tmp/tmux
ENV SHELL=/bin/bash
ENV GOTOOLCHAIN=local
ENV GOMAXPROCS=2
ENV GOCACHE=/tmp/go-cache
ENV GOMODCACHE=/tmp/go-mod
ENV PATH=/usr/local/go/bin:/app/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

WORKDIR /app

RUN ln -snf /app /app/environment

# golang:bookworm ships gcc, make, and python3; add harness + verifier packages only.
RUN apt-get update \
    && apt-get install -y --no-install-recommends asciinema=2.2.0-1 build-essential=12.9 ca-certificates=20230311+deb12u1 ncurses-term=6.4-4 python3-venv=3.11.2-1+b1 tmux=3.3a-3 \
&& rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/tmp/tmux /tmp/go-cache /tmp/go-mod /app/output /app/bin /app/var/stage \
    && chmod 1777 /var/tmp/tmux \
    && printf '%s\n' 'export PATH="/usr/local/go/bin:/app/bin:$PATH"' > /etc/profile.d/task-go-path.sh

COPY runtime/tmux.conf /etc/tmux.conf

COPY py-wheels /tmp/py-wheels
RUN python3 -m venv /opt/verifier-venv \
    && /opt/verifier-venv/bin/pip install --no-cache-dir --no-index --find-links=/tmp/py-wheels pytest==8.4.1 pytest-json-ctrf==0.3.5
RUN rm -rf /tmp/py-wheels

COPY go.mod go.sum /app/
RUN go mod download

COPY cmd /app/cmd
COPY internal /app/internal
COPY pkg /app/pkg
COPY src /app/src
COPY scripts /app/scripts
COPY fixtures /app/fixtures
COPY data /app/data

RUN gcc -c -o /tmp/xmit.o /app/src/segment/xmit_layer.c -I/app/src/segment \
    && gcc -c -o /tmp/replay_fence.o /app/src/segment/replay_fence.c -I/app/src/segment \
    && gcc -c -o /tmp/compat.o /app/src/segment/compat_stub.c -I/app/src/segment \
    && ar rcs /app/libsegment.a /tmp/xmit.o /tmp/replay_fence.o /tmp/compat.o \
    && rm -f /tmp/xmit.o /tmp/replay_fence.o /tmp/compat.o

CMD ["sleep", "infinity"]
