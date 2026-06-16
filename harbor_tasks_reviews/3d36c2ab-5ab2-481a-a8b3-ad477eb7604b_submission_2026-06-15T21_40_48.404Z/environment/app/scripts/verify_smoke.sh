#!/bin/bash
set -euo pipefail
cd /app
mvn -q -DskipTests package
java -jar /app/target/secret-repl-1.0.0.jar /app/output/secret_repl_report.json
