#!/bin/bash

# Verifier dependencies are installed in environment/Dockerfile.
# test.sh must not install packages or fetch from the network at runtime
# ([environment].allow_internet = false enforces this).

mkdir -p /logs/verifier

python -m pytest \
    -o cache_dir=/tmp/pytest_cache \
    --ctrf /logs/verifier/ctrf.json \
    /tests/test_m1.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
