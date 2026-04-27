#!/bin/bash
set -euo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

MILESTONE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --milestone) MILESTONE="$2"; shift 2 ;;
    --milestone=*) MILESTONE="${1#*=}"; shift ;;
    *) shift ;;
  esac
done

case "$MILESTONE" in
  1) TEST_FILES="/tests/test_m1.py" ;;
  2) TEST_FILES="/tests/test_m2.py" ;;
  3) TEST_FILES="/tests/test_m3.py" ;;
  "") TEST_FILES="/tests/test_m1.py /tests/test_m2.py /tests/test_m3.py" ;;
  *)
    echo "Error: unknown milestone '$MILESTONE'"
    exit 1
    ;;
esac

run_all() {
  if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set."
    return 1
  fi

  apt-get update -qq
  apt-get install -y --no-install-recommends curl ca-certificates >/dev/null 2>&1

  curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh
  source $HOME/.local/bin/env

  rm -f /app/data/api.db /app/logs/api.log
  mkdir -p /app/data /app/logs
  /app/bin/api-admin bootstrap-admin admin admin-pw >/dev/null 2>&1 || true
  API_PORT=${API_PORT:-8080} /app/bin/api-server &
  SERVER_PID=$!

  for _ in $(seq 1 60); do
    curl -sf "http://127.0.0.1:${API_PORT:-8080}/health" >/dev/null 2>&1 && break
    sleep 0.5
  done

  uvx \
    -p 3.13 \
    -w pytest==8.4.1 \
    -w pytest-json-ctrf==0.3.5 \
    -w requests==2.32.3 \
    pytest --ctrf /logs/verifier/ctrf.json $TEST_FILES -rA
  TEST_EXIT=$?

  kill "$SERVER_PID" 2>/dev/null || true
  return $TEST_EXIT
}

set +e
run_all
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
