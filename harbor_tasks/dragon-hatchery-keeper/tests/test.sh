#!/bin/bash
set -uo pipefail

# Verifier dependencies are installed in environment/Dockerfile.
if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
  mkdir -p /logs/verifier
  echo 0 > /logs/verifier/reward.txt
  exit 0
fi

mkdir -p /logs/verifier

# Keep hidden verifier state out of reach of the unprivileged replay account.
chmod 700 /logs/verifier
chmod -R go-rwx /tests 2>/dev/null || true
[ -d /solution ] && chmod -R go-rwx /solution 2>/dev/null || true

python -I -m pytest \
  -o cache_dir=/tmp/pytest_cache \
  --ctrf /logs/verifier/ctrf.json \
  /tests/test_outputs.py -rA
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
