#!/bin/bash
# Verifier deps are baked offline in environment/Dockerfile (/opt/verifier-venv)
# per docs/DOCKERFILE_BEST_PRACTICES.md §7 — test.sh must not pip/apt install here.

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile."
    exit 1
fi

trap '[ "$(cat /logs/verifier/reward.txt 2>/dev/null || echo 0)" = "1" ] || exit 1' EXIT

/opt/verifier-venv/bin/python -m pytest -o cache_dir=/tmp/pytest_cache \
    --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
