#!/bin/bash
set -e

# Hint from Snorkel
# Install test-only dependencies that aren't in the solution environment

# Install pytest and pytest-timeout if not already present
pip3 install -q pytest==8.4.1 pytest-timeout==2.1.0 2>/dev/null || true

# If this is the oracle agent, build the required CLI first
if [[ -x /oracle/solution.sh ]]; then
	/bin/bash /oracle/solution.sh
fi

# Run tests from /tests directory with summary
cd /tests
pytest test_outputs.py -rA --timeout=30

