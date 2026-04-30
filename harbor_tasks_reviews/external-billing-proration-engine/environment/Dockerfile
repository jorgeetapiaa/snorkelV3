FROM python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

WORKDIR /app

COPY app/ /app/

RUN tar czf /baseline_nonmutable.tgz -C /app app.py \
    && chown root:root /baseline_nonmutable.tgz \
    && chmod 444 /baseline_nonmutable.tgz \
    && (chattr +i /baseline_nonmutable.tgz 2>/dev/null || true)

CMD ["bash"]
