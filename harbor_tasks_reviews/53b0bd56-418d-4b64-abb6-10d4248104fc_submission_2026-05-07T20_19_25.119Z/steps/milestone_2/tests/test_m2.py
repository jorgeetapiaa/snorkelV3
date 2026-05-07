"""Tests for milestone 2. Run this file alone to verify only milestone 2: pytest tests/test_m2.py"""

import json
import subprocess
from pathlib import Path

from conftest import ORACLE_SPEC_PATH


def _load_agent_canonical():
    p = Path("/app/canonical_state.json")
    assert p.exists(), f"Agent must write {p}"
    return json.loads(p.read_text())


def _node_eval(js: str) -> str:
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, f"Node oracle failed: {r.stderr}"
    return r.stdout


def _compute_oracle_canonical():
    header = (
        "const fs = require('fs');\n"
        "const path = require('path');\n"
        f"const {{ canonicalBalances }} = require({json.dumps(ORACLE_SPEC_PATH)});\n"
    )
    body = """
const dataDir = '/app/data';
const tenants = JSON.parse(fs.readFileSync(path.join(dataDir, 'tenants.json'), 'utf8'));
const pools = JSON.parse(fs.readFileSync(path.join(dataDir, 'shared_pools.json'), 'utf8'));
const regions = fs.readdirSync(path.join(dataDir, 'regions')).sort();
process.stdout.write(JSON.stringify(canonicalBalances(dataDir, regions, tenants, pools)));
"""
    return json.loads(_node_eval(header + body))


def _tenant_ids_via_node():
    js = "const fs=require('fs');process.stdout.write(JSON.stringify(Object.keys(JSON.parse(fs.readFileSync('/app/data/tenants.json','utf8')))));"
    return json.loads(_node_eval(js))


def _pool_definitions_via_node():
    js = "const fs=require('fs');process.stdout.write(fs.readFileSync('/app/data/shared_pools.json','utf8'));"
    return json.loads(_node_eval(js))


class TestMilestone2:
    """Tests for milestone 2: canonical per-tenant balances under the arbitration spec."""

    def test_canonical_file_exists_and_is_object(self) -> None:
        """The canonical_state.json file must exist at /app and decode as a JSON object."""
        canonical = _load_agent_canonical()
        assert isinstance(canonical, dict), "canonical_state.json must be a JSON object"

    def test_canonical_covers_all_tenant_ids(self) -> None:
        """Canonical state must include an entry for every known tenant_id and no extras."""
        canonical = _load_agent_canonical()
        tenant_ids = _tenant_ids_via_node()
        missing = set(tenant_ids) - set(canonical.keys())
        extra = set(canonical.keys()) - set(tenant_ids)
        assert not missing, (
            f"Missing tenants in canonical state: {sorted(missing)[:10]}"
        )
        assert not extra, (
            f"Unexpected tenant_ids in canonical state: {sorted(extra)[:10]}"
        )

    def test_canonical_balance_field_shape(self) -> None:
        """Every tenant entry must carry exactly cpu_seconds and storage_bytes as integers."""
        canonical = _load_agent_canonical()
        required_keys = {"cpu_seconds", "storage_bytes"}
        for tenant_id, bal in canonical.items():
            assert set(bal.keys()) == required_keys, (
                f"Tenant {tenant_id} must have exactly keys {sorted(required_keys)}, got {sorted(bal.keys())}"
            )
            assert isinstance(bal["cpu_seconds"], int), (
                f"cpu_seconds not int for {tenant_id}"
            )
            assert isinstance(bal["storage_bytes"], int), (
                f"storage_bytes not int for {tenant_id}"
            )

    def test_canonical_balances_non_negative(self) -> None:
        """Every canonical balance must be non-negative."""
        canonical = _load_agent_canonical()
        negatives = [
            (t, r, v) for t, bal in canonical.items() for r, v in bal.items() if v < 0
        ]
        assert not negatives, f"Negative canonical balances: {negatives[:10]}"

    def test_canonical_exact_match_spec(self) -> None:
        """Agent's canonical balances must exactly match the arbitration spec's output."""
        agent = _load_agent_canonical()
        oracle = _compute_oracle_canonical()
        mismatches = []
        for tenant_id in oracle:
            for resource, v in oracle[tenant_id].items():
                got = agent.get(tenant_id, {}).get(resource)
                if got != v:
                    mismatches.append((tenant_id, resource, got, v))
        assert not mismatches, (
            f"Canonical balance mismatches (first 10): {mismatches[:10]}"
        )

    def test_canonical_pool_totals_within_capacity(self) -> None:
        """The sum of pool-eligible canonical balances per pool must not exceed pool capacity."""
        canonical = _load_agent_canonical()
        pools = _pool_definitions_via_node()
        for pool_id, pool in pools.items():
            total = sum(
                canonical[m]["storage_bytes"] for m in pool["members"] if m in canonical
            )
            assert total <= pool["capacity"], (
                f"Pool {pool_id} canonical total {total} exceeds capacity {pool['capacity']}"
            )
