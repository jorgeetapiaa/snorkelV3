#!/usr/bin/env bash
# Harbor reward safety net — fires on ANY exit (including set -e).
# Only writes if no reward file exists yet (never overwrites LLM logic).
_dflt_reward() { local rc=$?; mkdir -p /logs/verifier; if [ ! -f /logs/verifier/reward.txt ]; then if [ $rc -eq 0 ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi; fi; }
trap _dflt_reward EXIT
set -e
cd /app

# Copy pre-extracted test files into the codebase
cp -rf /tests/files/. /app/

# Install the project packages (pulser-core + pulser-simulation) in dev mode
pip install -e ./pulser-core 2>/dev/null
pip install -e ./pulser-simulation 2>/dev/null

# Ensure pytest is available
pip install pytest 2>/dev/null

set +e
# Run the two relevant test files
python -m pytest tests/pulser_simulation/test_aggregators.py tests/pulser_simulation/test_qutip_backend_v2.py -x -v 2>&1
EXIT_CODE=$?

# Write Harbor reward file
mkdir -p /logs/verifier
if [ $EXIT_CODE -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit $EXIT_CODE
