#!/bin/bash
set -euo pipefail

if [ "$PWD" = "/" ]; then
  echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
  exit 1
fi

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

TEST_DIR=${TEST_DIR:-/tests}
if [ ! -d "$TEST_DIR" ]; then
  TEST_DIR="$SCRIPT_DIR/tests"
fi

# Prefer uv-managed venv when available, else fallback to system python
if command -v uv >/dev/null 2>&1; then
  uv venv --refresh .tbench-testing
  . .tbench-testing/bin/activate
  uv pip install --no-cache-dir pytest==8.4.1 pytest-timeout==2.1.0
else
  python -m pip install --no-cache-dir pytest==8.4.1 pytest-timeout==2.1.0
fi

if [ -f /oracle/solution.sh ]; then
  /bin/bash /oracle/solution.sh
fi

APP_BASE_TMP=""
if ! mkdir -p /app/artifacts /app/report >/dev/null 2>&1; then
  APP_BASE_TMP=$(mktemp -d)
  export APP_BASE_DIR="$APP_BASE_TMP"
  mkdir -p "$APP_BASE_DIR/artifacts" "$APP_BASE_DIR/report"
  trap 'if [ -n "$APP_BASE_TMP" ]; then rm -rf "$APP_BASE_TMP"; fi' EXIT
fi

CLI_CANDIDATES=(
  "/compare_artifacts.py"
  "/app/compare_artifacts.py"
  "$SCRIPT_DIR/compare_artifacts.py"
  "$(dirname "$SCRIPT_DIR")/compare_artifacts.py"
)

MODULE_PATH=""
for candidate in "${CLI_CANDIDATES[@]}"; do
  if [ -f "$candidate" ]; then
    MODULE_PATH="$candidate"
    break
  fi
done

if [ -z "$MODULE_PATH" ]; then
  for base in /workspace /project /root /oracle; do
    if [ -d "$base" ] && command -v find >/dev/null 2>&1; then
      MODULE_PATH=$(find "$base" -maxdepth 4 -name compare_artifacts.py -print -quit 2>/dev/null || true)
      if [ -n "$MODULE_PATH" ]; then
        break
      fi
    fi
  done
fi

if [ -z "$MODULE_PATH" ]; then
  echo "Error: Unable to locate compare_artifacts.py in expected locations." >&2
  exit 1
fi

export COMPARE_ARTIFACTS_PATH="$MODULE_PATH"

cd "$TEST_DIR"
pytest test_outputs.py -rA --timeout=60
