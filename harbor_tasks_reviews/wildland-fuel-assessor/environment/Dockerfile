FROM python:3.13.2-slim-bookworm@sha256:6b3223eb4d93718828223966ad316909c39813dee3ee9395204940500792b740

ENV DEBIAN_FRONTEND=noninteractive \
    JAVA_HOME=/usr/lib/jvm/temurin-17-jdk-amd64 \
    PATH=/usr/lib/jvm/temurin-17-jdk-amd64/bin:/usr/local/sbt/bin:$PATH \
    SBT_OPTS="-Xmx1g -Dsbt.color=false -Dsbt.supershell=false"

WORKDIR /app

# Core tooling: wget/curl for downloads, gnupg/ca-certificates for the Adoptium repo.
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ca-certificates curl wget gnupg2 unzip tar && \
    rm -rf /var/lib/apt/lists/*

# Eclipse Temurin JDK 17 via Adoptium apt repo.
RUN wget -qO /usr/share/keyrings/adoptium.asc https://packages.adoptium.net/artifactory/api/gpg/key/public && \
    echo "deb [signed-by=/usr/share/keyrings/adoptium.asc] https://packages.adoptium.net/artifactory/deb bookworm main" \
        > /etc/apt/sources.list.d/adoptium.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends temurin-17-jdk && \
    rm -rf /var/lib/apt/lists/*

# sbt launcher (pinned).
RUN curl -fsSL -o /tmp/sbt.tgz https://github.com/sbt/sbt/releases/download/v1.10.1/sbt-1.10.1.tgz && \
    tar -xzf /tmp/sbt.tgz -C /usr/local/ && \
    rm /tmp/sbt.tgz

RUN mkdir -p /app/output /app/src /app/data /app/docs

COPY build.sbt /app/build.sbt
COPY project/ /app/project/
COPY src/     /app/src/
COPY data/    /app/data/
COPY docs/    /app/docs/

# Prime the sbt cache: fetch dependencies and compile the skeletons so later agent
# rebuilds are fast. The skeletons are deliberately stubbed, so running the app
# would throw; we only compile here.
RUN cd /app && sbt --batch update compile
