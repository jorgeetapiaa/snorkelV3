#!/bin/bash
set -e

# Create a virtual environment and install test dependencies using uv.
# Use --clear to avoid prompts if venv already exists.
uv venv --clear
source .venv/bin/activate
uv pip install pytest==8.4.1

# Set TEST_DIR if not already set
TEST_DIR="${TEST_DIR:-tests}"

# Run pytest by invoking the python3 interpreter directly with the pytest module.
# The -rA flag shows a test summary for all tests (passed and failed).
python3 -m pytest -v -rA "$TEST_DIR/test_outputs.py"

