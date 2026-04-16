#!/bin/bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

set -euo pipefail

MILESTONE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --milestone)
      shift
      MILESTONE="${1:-}"
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
  shift
done

apt-get update -qq
apt-get install -y --no-install-recommends curl ca-certificates

curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source "$HOME/.local/bin/env"

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set." >&2
  exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1 pytest-json-ctrf==0.3.5

case "$MILESTONE" in
  "" )
    TEST_TARGETS="/tests/test_m1.py /tests/test_m2.py"
    ;;
  1 )
    TEST_TARGETS="/tests/test_m1.py"
    ;;
  2 )
    TEST_TARGETS="/tests/test_m2.py"
    ;;
  * )
    echo "Unknown milestone: $MILESTONE" >&2
    exit 2
    ;;
esac

set +e
PYTHONPATH=/app uv run pytest $TEST_TARGETS -rA --ctrf /logs/verifier/ctrf.json
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
