#!/bin/bash
# Drop -e so a non-zero pytest exit doesn't kill the script before the
# reward if/else block can run. -u (undefined vars) and pipefail stay on.
set -uo pipefail
mkdir -p /logs/verifier

ensure_reward_file() {
    [ -f /logs/verifier/reward.txt ] || echo 0 > /logs/verifier/reward.txt
    [ -f /logs/verifier/ctrf.json ] || echo '{"version":"1.0.0","results":{"tool":{"name":"pytest"},"summary":{"tests":0,"passed":0,"failed":0,"skipped":0},"tests":[]}}' > /logs/verifier/ctrf.json
}
trap ensure_reward_file EXIT

# Working-directory guard — surface a clear error if WORKDIR is misconfigured.
if [ "$PWD" = "/" ]; then
    echo "Error: no WORKDIR set — set WORKDIR in Dockerfile" >&2
    exit 1
fi

# Test-time only deps: curl (to fetch uv) and ca-certificates (TLS verify).
# Keeping them out of the Dockerfile keeps the agent runtime image free of
# verifier-only tooling.
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq > /dev/null 2>&1
apt-get install -y --no-install-recommends curl ca-certificates > /dev/null 2>&1

# Fetch a pinned uv release for a clean, reproducible test environment.
# uv ships its own managed Python, so no system python3 is required.
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh > /dev/null 2>&1
export PATH="$HOME/.local/bin:$PATH"

uv venv --quiet /tmp/.tbench-testing
# shellcheck disable=SC1091
source /tmp/.tbench-testing/bin/activate
uv pip install --quiet pytest==8.4.1 pytest-json-ctrf==0.3.5

# Force the agent's compiled Haskell binary to regenerate every output file.
# If the agent skipped Haskell entirely (shortcut + dummy binary), this step
# produces nothing and pytest will fail on missing outputs.
mkdir -p /var/lib/bdd-engine
rm -f /var/lib/bdd-engine/*.json
if [ -x /opt/bdd-engine/bin/bdd-engine ]; then
    /opt/bdd-engine/bin/bdd-engine || true
fi

uv run pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA -v

if [ $? -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
