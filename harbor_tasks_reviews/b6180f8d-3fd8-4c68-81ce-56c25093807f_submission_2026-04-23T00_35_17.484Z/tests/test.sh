#!/bin/bash
set -euo pipefail

mkdir -p /logs/verifier

write_early_reward() {
  local status=$?
  if [ "$status" -ne 0 ] && [ ! -f /logs/verifier/reward.txt ]; then
    echo 0 > /logs/verifier/reward.txt
  fi
}

trap write_early_reward EXIT

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
  exit 1
fi

TEST_FILES=(/tests/test_m1.py /tests/test_m2.py)
MILESTONE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --milestone)
      if [[ $# -lt 2 ]]; then
        echo "Missing value for --milestone" >&2
        exit 2
      fi
      MILESTONE="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -n "$MILESTONE" ]]; then
  case "$MILESTONE" in
    1|2)
      TEST_FILES=("/tests/test_m${MILESTONE}.py")
      ;;
    *)
      echo "Invalid milestone: $MILESTONE" >&2
      exit 2
      ;;
  esac
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-venv curl

python3 -m venv /tmp/verifier-venv
source /tmp/verifier-venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pytest==8.4.1 pytest-json-ctrf==0.3.5 playwright==1.55.0
python -m playwright install --with-deps chromium

set +e
pytest --ctrf /logs/verifier/ctrf.json "${TEST_FILES[@]}" -rA
TEST_STATUS=$?
trap - EXIT

if [ "$TEST_STATUS" -eq 0 ]; then
  true
else
  false
fi
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
