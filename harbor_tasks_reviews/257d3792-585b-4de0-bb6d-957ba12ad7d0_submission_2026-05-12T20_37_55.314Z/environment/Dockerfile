FROM debian:bookworm-slim@sha256:67b30a61dc87758f0caf819646104f29ecbda97d920aaf5edc834128ac8493d3

WORKDIR /opt/bdd-engine

# GHC 9.0.2 — version pinned via base image digest above
RUN apt-get update && apt-get install -y --no-install-recommends \
        ghc=9.0.2-4 \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /opt/bdd-engine/src /opt/bdd-engine/bin /srv/bdd-spec /var/lib/bdd-engine

COPY spec/spec.json /srv/bdd-spec/spec.json
COPY spec/SPEC.md /srv/bdd-spec/SPEC.md

RUN chmod -R 755 /opt/bdd-engine /srv/bdd-spec /var/lib/bdd-engine

CMD ["sleep", "infinity"]
