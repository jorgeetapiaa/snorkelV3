#!/bin/bash
# Verifier: JUnit (Maven) + pytest (CTRF) + benchmark JAR + jq. Deps are in environment/Dockerfile only.
set -uo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Set WORKDIR in Dockerfile."
  echo 0 > /logs/verifier/reward.txt
  exit 1
fi

run_verifier() {
  command -v jq >/dev/null 2>&1 || { echo "verifier: jq not on PATH" >&2; return 1; }
  command -v python3 >/dev/null 2>&1 || { echo "verifier: python3 not on PATH" >&2; return 1; }
  python3 -m pytest --version >/dev/null 2>&1 \
    || { echo "verifier: pytest not on PATH (install in environment/Dockerfile)" >&2; return 1; }

  mkdir -p /app/src/test/java/com/acme/secretrepl/integration
  cp /tests/*.java /app/src/test/java/com/acme/secretrepl/integration/ \
    || { echo "verifier: FAILED copying JUnit sources from /tests" >&2; return 1; }

  cd /app || { echo "verifier: FAILED cd /app" >&2; return 1; }
  mvn -o -q -DskipTests package || { echo "verifier: FAILED mvn -o -DskipTests package" >&2; return 1; }
  mvn -o -q -DskipTests=false test || { echo "verifier: FAILED mvn -o test (JUnit)" >&2; return 1; }
  test -d /app/target/surefire-reports || { echo "verifier: FAILED missing surefire-reports" >&2; return 1; }
  ls /app/target/surefire-reports/TEST-*SecretReplIntegrationTest*.xml >/dev/null 2>&1 \
    || { echo "verifier: FAILED SecretReplIntegrationTest not in surefire output" >&2; return 1; }

  python3 -m pytest -o cache_dir=/tmp/pytest_cache \
    --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -v -rA \
    || { echo "verifier: FAILED pytest test_outputs.py" >&2; return 1; }

  mkdir -p /app/output || { echo "verifier: FAILED mkdir /app/output" >&2; return 1; }
  java -jar /app/target/secret-repl-1.0.0.jar /app/output/secret_repl_report.json \
    || { echo "verifier: FAILED benchmark jar" >&2; return 1; }
  local f=/app/output/secret_repl_report.json
  test -f "$f" || { echo "verifier: FAILED missing $f" >&2; return 1; }
  jq -e '(keys | sort) == ["summary"]' "$f" >/dev/null \
    || { echo "verifier: FAILED jq top-level keys" >&2; return 1; }
  jq -e '(.summary | keys | sort) == ["failover_resurrection_ok","propagation_order_ok","rotation_determinism_ok","tombstone_authority_ok"]' "$f" >/dev/null \
    || { echo "verifier: FAILED jq summary keys" >&2; return 1; }
  jq -e '.summary.tombstone_authority_ok == true and .summary.rotation_determinism_ok == true and .summary.failover_resurrection_ok == true and .summary.propagation_order_ok == true' "$f" >/dev/null \
    || { echo "verifier: FAILED jq summary booleans" >&2; return 1; }
}

run_verifier
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
