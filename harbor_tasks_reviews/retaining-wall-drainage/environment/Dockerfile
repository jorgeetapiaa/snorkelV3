FROM python:3.13.2-slim-bookworm@sha256:6b3223eb4d93718828223966ad316909c39813dee3ee9395204940500792b740

WORKDIR /app

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      default-jre-headless \
      derby-tools \
      libderby-java \
      nim \
      build-essential \
      ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV DERBY_HOME=/usr/share/java
ENV CLASSPATH=/usr/share/java/derby.jar:/usr/share/java/derbyclient.jar:/usr/share/java/derbyshared.jar:/usr/share/java/derbytools.jar:/usr/share/java/derbynet.jar:/usr/share/java/derbyoptionaltools.jar

RUN mkdir -p /app/bin /app/src /app/out

COPY data /app/data
