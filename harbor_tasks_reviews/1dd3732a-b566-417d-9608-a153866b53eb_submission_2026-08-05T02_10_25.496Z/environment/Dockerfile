FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        asciinema \
        bison \
        bsdextrautils \
        build-essential \
        flex \
        groff-base \
        libncursesw5-dev \
        tmux \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY app/nethack/ /app/nethack/

RUN cd /app/nethack \
    && python -c "from pathlib import Path; [p.write_bytes(data.replace(b'\r\n', b'\n')) for p in Path('.').rglob('*') if p.is_file() and b'\r\n' in (data := p.read_bytes()) and b'\0' not in data]" \
    && sed -i '/NHCFLAGS+=-DDLB/d' sys/unix/hints/linux.370 \
    && sed -i 's/^WIZARDS=.*/WIZARDS=*/' sys/unix/sysconf \
    && sed -i 's|^GDBPATH=.*|GDBPATH=/bin/true|' sys/unix/sysconf \
    && sed -i 's/^PANICTRACE_GDB=.*/PANICTRACE_GDB=0/' sys/unix/sysconf \
    && cd sys/unix \
    && sh setup.sh hints/linux.370 \
    && cd ../.. \
    && make all \
    && make install

WORKDIR /app
