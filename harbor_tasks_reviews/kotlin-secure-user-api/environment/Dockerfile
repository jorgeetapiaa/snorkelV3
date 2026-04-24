FROM eclipse-temurin:21-jdk-jammy@sha256:25d1276565738d3c805e632a4542c3a7598866ef967f4def6544c15de3a74b14

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    unzip=6.0-26ubuntu3.2 \
    curl=7.81.0-1ubuntu1.23 \
    ca-certificates=20240203~22.04.1 \
    sqlite3=3.37.2-2ubuntu0.5 \
  && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL https://github.com/JetBrains/kotlin/releases/download/v1.9.25/kotlin-compiler-1.9.25.zip -o /tmp/kotlin.zip \
  && unzip -q /tmp/kotlin.zip -d /opt \
  && rm /tmp/kotlin.zip \
  && ln -s /opt/kotlinc/bin/kotlinc /usr/local/bin/kotlinc \
  && ln -s /opt/kotlinc/bin/kotlin /usr/local/bin/kotlin

RUN curl -fsSL https://repo1.maven.org/maven2/org/xerial/sqlite-jdbc/3.42.0.0/sqlite-jdbc-3.42.0.0.jar \
    -o /opt/sqlite-jdbc.jar

WORKDIR /app
COPY app/ /app/
