#!/bin/bash

set -euo pipefail

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile." >&2
    exit 1
fi

if [ -z "${TEST_DIR:-}" ]; then
    echo "TEST_DIR environment variable is not set." >&2
    exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
    echo "uv not found; installing..." >&2
    python3 -m pip install --no-cache-dir --break-system-packages uv==0.7.13 >/dev/null 2>&1
fi

cd /app

CLI_SCRIPT="/app/app/spider_linux.py"
if [ ! -f "${CLI_SCRIPT}" ]; then
    echo "Error: CLI script not found at ${CLI_SCRIPT}" >&2
    echo "Please create the CLI script at /app/app/spider_linux.py" >&2
    exit 1
fi

OUTPUT_DIR="/app/output"
rm -rf "${OUTPUT_DIR}"
mkdir -p "${OUTPUT_DIR}"

if ! python3 -c "import pyarrow" >/dev/null 2>&1; then
    python3 -m pip install --no-cache-dir --break-system-packages pyarrow==17.0.0 >/dev/null
fi

apt-get update >/dev/null 2>&1 || true

echo "Running CLI: python3 ${CLI_SCRIPT} pkg:deb/ubuntu/coreutils@9.4-3ubuntu6 pkg:deb/ubuntu/findutils@4.9.0-5build1"
python3 "${CLI_SCRIPT}" \
  pkg:deb/ubuntu/coreutils@9.4-3ubuntu6 \
  pkg:deb/ubuntu/findutils@4.9.0-5build1

VENV_PATH=".tbench-testing"
uv venv "${VENV_PATH}"
. "${VENV_PATH}/bin/activate"

uv pip install pytest==8.4.1 pyarrow==17.0.0 pandas==2.2.3 >/dev/null

uv run pytest "${TEST_DIR}/test_outputs.py" -rA

