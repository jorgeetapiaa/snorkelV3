#!/bin/bash
set -euo pipefail

echo "[SETUP] Installing dependencies..."
apt-get update && apt-get install -y curl python3 python3-pip

echo "[SETUP] Installing uv..."
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
source $HOME/.local/bin/env

echo "[SETUP] Creating virtual environment with uv..."
uv venv .venv
source .venv/bin/activate

echo "[SETUP] Installing Python test runner (pytest)..."
uv pip install pytest==8.4.1

# NOTE: The reference solution.sh is NOT run here because it should not be in the agent's container.
# The agent must create their own solution. Only the oracle agent test copies solution.sh.

echo "[SETUP] Copying tests to temporary location before cleanup"
mkdir -p /tmp/tests
if [ -d "/tests" ]; then
    cp -r /tests/* /tmp/tests/ 2>/dev/null || true
elif [ -d "./tests" ]; then
    cp -r ./tests/* /tmp/tests/ 2>/dev/null || true
fi

echo "[CLEANUP] Pruning /app to only the expected artifacts"
# Remove everything in /app except the five expected output files and .venv so tests validating /app contents pass
find /app -maxdepth 1 -mindepth 1 \
    ! -name 'tamper_report.json' \
    ! -name 'detection_patterns.json' \
    ! -name 'mass_events.json' \
    ! -name 'timeline.json' \
    ! -name 'risk_assessment.json' \
    ! -name '.venv' \
    -exec rm -rf -- {} + || true

echo "[RUN] Running tests..."
# Run pytest against the copied tests (outside /app) so /app can be pruned to expected files
.venv/bin/python -m pytest /tmp/tests/test_outputs.py -rA

echo "[SUCCESS] All tests completed successfully!"
