#!/bin/bash

# Test harness for ESLint plugin validation
# Runs the plugin against sample files and captures results for pytest verification

set -e

apt-get update -qq && apt-get install -y -qq curl > /dev/null 2>&1

# Install uv for Python dependency management
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh > /dev/null 2>&1
source $HOME/.local/bin/env

# Set up test environment
cd /app

# Verify plugin structure exists
if [ ! -f "/app/eslint-plugin-arch/package.json" ]; then
    echo "ERROR: Plugin package.json not found"
    echo 0 > /logs/verifier/reward.txt
    exit 1
fi

if [ ! -f "/app/eslint-plugin-arch/index.js" ]; then
    echo "ERROR: Plugin index.js not found"
    echo 0 > /logs/verifier/reward.txt
    exit 1
fi

if [ ! -f "/app/eslint-plugin-arch/rules/no-direct-http.js" ]; then
    echo "ERROR: Rule implementation not found"
    echo 0 > /logs/verifier/reward.txt
    exit 1
fi

# Create output directory for test artifacts
mkdir -p /app/test-output

# Run ESLint on sample project and capture output (expect failures)
cd /app/sample-project

echo "Running ESLint to detect violations..."
npx eslint --no-config-lookup -c eslint.config.js src/ --format json > /app/test-output/lint-results.json 2>&1 || true

echo "Running ESLint with --fix to test autofix..."
cp -r src/ src-backup/
npx eslint --no-config-lookup -c eslint.config.js src/ --fix --format json > /app/test-output/fix-results.json 2>&1 || true

# Copy fixed files for comparison
cp -r src/ /app/test-output/fixed-src/

# Restore original for further testing
rm -rf src/
mv src-backup/ src/

# Run pytest for detailed validation
cd /app
uv venv .tbench-testing > /dev/null 2>&1
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1 > /dev/null 2>&1

echo "Running pytest validation..."
if uv run pytest /tests/test_outputs.py -rA -v; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
