#!/bin/bash
set +e
mkdir -p /logs/verifier
cd /app

if ! command -v curl >/dev/null 2>&1; then
  apt-get update -qq && apt-get install -y -qq curl >/tmp/verifier-apt.log 2>&1
fi
if ! command -v python3 >/dev/null 2>&1; then
  apt-get update -qq && apt-get install -y -qq python3 >/tmp/verifier-apt.log 2>&1
fi

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh >/tmp/verifier-uv-install.log 2>&1
fi
if [ -f "$HOME/.local/bin/env" ]; then
  source "$HOME/.local/bin/env"
fi
if command -v uv >/dev/null 2>&1; then
  uv venv .tbench-testing >/tmp/verifier-uv-venv.log 2>&1
  source .tbench-testing/bin/activate
  uv pip install pytest==8.4.1 >/tmp/verifier-uv-pip.log 2>&1
fi

run_checks() {
  local unit_output

  unit_output=$(cargo test --locked manifest_records_include_metadata 2>&1)
  echo "$unit_output"
  echo "$unit_output" | grep -Eq "test result: ok\. [1-9][0-9]* passed" || return 1

  unit_output=$(cargo test --locked cache_key_changes_with_config 2>&1)
  echo "$unit_output"
  echo "$unit_output" | grep -Eq "test result: ok\. [1-9][0-9]* passed" || return 1

  cargo test --locked -- --skip dense_flowchart_keeps_mid_span_edge_reasonably_direct --skip malformed_public_graph_ir_does_not_panic_or_emit_non_finite_svg || return 1
  pytest -rA /tests/test_outputs.py || return 1
}
run_checks
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
