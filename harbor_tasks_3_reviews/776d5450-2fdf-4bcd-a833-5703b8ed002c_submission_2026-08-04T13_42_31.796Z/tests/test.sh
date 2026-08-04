#!/bin/bash
# No `set -e`: the pytest exit code is handled explicitly below, and aborting early would
# skip the reward write entirely. `-u` and `pipefail` catch real mistakes.
# The reward file is written on BOTH paths, and the script ends on the `fi`. Do not add
# a trailing `exit` after it (check_test_sh enforces this exact shape).
set -uo pipefail

mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt

python -m pytest /tests/test_outputs.py -rA -p no:cacheprovider \
    --ctrf /logs/verifier/ctrf.json
RC=$?

if [ "$RC" -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
