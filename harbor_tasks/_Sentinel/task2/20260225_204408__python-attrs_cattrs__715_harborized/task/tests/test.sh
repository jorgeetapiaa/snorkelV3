#!/usr/bin/env bash
# Harbor reward safety net — fires on ANY exit (including set -e).
# Only writes if no reward file exists yet (never overwrites LLM logic).
_dflt_reward() { local rc=$?; mkdir -p /logs/verifier; if [ ! -f /logs/verifier/reward.txt ]; then if [ $rc -eq 0 ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi; fi; }
trap _dflt_reward EXIT
set -e
cd /app

# Copy pre-extracted test files into the codebase
cp -rf /tests/files/. /app/

# Create a venv and install dependencies
python3 -m venv /tmp/venv
. /tmp/venv/bin/activate

# Install the project in editable mode with test dependencies
# Initialize a git repo with a tag so hatch-vcs can detect the version
git init -q
git config user.email "test@test.com"
git config user.name "test"
git add -A
git commit -q -m "init"
git tag v0.0.0

pip install -e ".[tomlkit]"
pip install tomli-w tomli
pip install pytest pytest-timeout pytest-benchmark hypothesis pymongo cbor2 msgpack ujson pyyaml tomlkit immutables

set +e
# Run only the tomllib-specific tests from test_preconf.py
python -m pytest tests/test_preconf.py::test_tomllib_converter tests/test_preconf.py::test_tomllib_converter_dumps tests/test_preconf.py::test_tomllib_converter_unstruct_collection_overrides tests/test_preconf.py::test_literal_dicts_tomllib -x -v --no-header --timeout=120 2>&1
EXIT_CODE=$?

# Write Harbor reward file
mkdir -p /logs/verifier
if [ $EXIT_CODE -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit $EXIT_CODE
