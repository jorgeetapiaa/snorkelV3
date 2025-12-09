#!/bin/bash
set -e

if ! command -v curl >/dev/null 2>&1; then
    apt-get update
    apt-get install -y curl
fi

curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile."
    exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate

uv pip install pytest==8.4.1

TEST_DIR=${TEST_DIR:-tests}
uv run pytest $TEST_DIR/test_outputs.py -rA

echo ""
echo "All tests passed successfully!"
