#!/bin/bash
set -e

TEST_DIR="${TEST_DIR:-/tests}"

# Install test dependencies
pip install --quiet pytest pyarrow pandas geohash2

# Run tests
pytest "$TEST_DIR/test_outputs.py" -rA

