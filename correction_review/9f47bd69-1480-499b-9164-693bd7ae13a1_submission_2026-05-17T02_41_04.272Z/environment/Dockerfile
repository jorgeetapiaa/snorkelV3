FROM python:3.13-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC

RUN apt-get update && apt-get install -y \
    cron \
    net-tools \
    netcat-openbsd \
    curl \
    wget \
    iptables \
    procps \
    lsof \
    iproute2 \
    psmisc \
    jq \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    cryptography==44.0.0 \
    pyjwt==2.10.1 \
    requests==2.32.3

RUN mkdir -p /var/log /tmp /app \
    /etc/systemd/system \
    /logs/verifier

WORKDIR /app

COPY generate_attack.py /app/generate_attack.py
COPY ai_agent_sim.py /app/ai_agent_sim.py
COPY ivanti_epmm.py /app/ivanti_epmm.py
COPY panos_sim.py /app/panos_sim.py
COPY fortios_sim.py /app/fortios_sim.py
COPY entrypoint.sh /app/entrypoint.sh

RUN chmod +x /app/entrypoint.sh

RUN python3 /app/generate_attack.py

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["/bin/bash"]
