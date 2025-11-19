#!/usr/bin/env bash
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
REPO_ROOT=$(cd "$HERE/.." && pwd)
cd "$REPO_ROOT"

# Create and activate a venv for the app
python3 -m venv .venv
. .venv/bin/activate

pip install --upgrade pip
pip install -r backend/requirements.txt

# pre-commit is only needed when this *is* a git repo
pip install pre-commit

if [ -d .git ]; then
    echo "[bootstrap] Installing pre-commit hooks..."
    pre-commit install --install-hooks --overwrite
else
    echo "[bootstrap] No .git directory in $(pwd); skipping pre-commit install."
fi

# Frontend deps
pushd frontend >/dev/null
if command -v npm >/dev/null 2>&1; then
    npm ci || npm install
else
    echo "npm not found" >&2
    exit 1
fi
popd >/dev/null

echo "Bootstrap complete"
