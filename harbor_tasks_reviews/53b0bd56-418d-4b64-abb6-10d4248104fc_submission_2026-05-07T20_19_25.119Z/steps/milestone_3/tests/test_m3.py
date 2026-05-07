"""Tests for milestone 3. Run this file alone to verify only milestone 3: pytest tests/test_m3.py"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from conftest import ORACLE_SPEC_PATH


REMEDIATION_PATH = Path("/app/remediation.jsonl")


def _load_remediation_lines():
    assert REMEDIATION_PATH.exists(), f"Agent must write {REMEDIATION_PATH}"
    lines = [ln for ln in REMEDIATION_PATH.read_text().splitlines() if ln.strip()]
    return [json.loads(ln) for ln in lines]


def _stage_scratch_data_dir():
    """Copy environment/data into a temp dir so tests don't mutate the shipped data."""
    src_bundle_dir = "/app/data"
    tmp = Path(tempfile.mkdtemp(prefix="qa-m3-"))
    dst_bundle = tmp / "data"
    shutil.copytree(src_bundle_dir, dst_bundle)
    return tmp, dst_bundle


def _apply_remediation(data_dir: Path, script_path: Path, state_out: Path, seed=None):
    cmd = [
        "node",
        "/app/data/tools/remediation-cli.js",
        "--script",
        str(script_path),
        "--data-dir",
        str(data_dir),
        "--state-out",
        str(state_out),
    ]
    if seed is not None:
        cmd += ["--interleave-seed", str(seed)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def _node_eval(js: str) -> str:
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, f"Node oracle failed: {r.stderr}"
    return r.stdout


def _expected_final_state():
    """Compute expected final state: owner region=canonical, non-owner=zero on all resources."""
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
const canonical = canonicalBalances(dataDir, regions, tenants, pools);
const expected = {};
for (const r of regions) expected[r] = {};
for (const tenantId of Object.keys(tenants)) {
  const t = tenants[tenantId];
  const owner = t.owner_region;
  for (const r of regions) {
    if (r === owner) {
      expected[r][tenantId] = { ...canonical[tenantId] };
    } else {
      expected[r][tenantId] = {};
      for (const k of Object.keys(canonical[tenantId])) expected[r][tenantId][k] = 0;
    }
  }
}
process.stdout.write(JSON.stringify(expected));
"""
    return json.loads(_node_eval(header + body))


def _pool_definitions_via_node():
    js = "const fs=require('fs');process.stdout.write(fs.readFileSync('/app/data/shared_pools.json','utf8'));"
    return json.loads(_node_eval(js))


class TestMilestone3:
    """Tests for milestone 3: remediation script converges regions to target with invariants."""

    def test_remediation_file_exists_and_parses(self) -> None:
        """The remediation.jsonl file must exist and parse as JSON-per-line with required fields."""
        entries = _load_remediation_lines()
        assert len(entries) > 0, (
            "Remediation script is empty; drift cannot be remediated by no-ops."
        )
        required_keys = {"region", "tenant_id", "resource", "delta"}
        for e in entries:
            assert set(e.keys()) == required_keys, (
                f"Remediation entry must have exactly keys {sorted(required_keys)}, got {sorted(e.keys())}: {e}"
            )
            assert isinstance(e["region"], str), f"region must be string: {e}"
            assert isinstance(e["tenant_id"], str), f"tenant_id must be string: {e}"
            assert isinstance(e["resource"], str), f"resource must be string: {e}"
            assert e["resource"] in {"cpu_seconds", "storage_bytes"}, (
                f"resource must be cpu_seconds or storage_bytes: {e}"
            )
            assert isinstance(e["delta"], int), f"delta must be integer: {e}"

    def test_remediation_ordered_application_converges(self) -> None:
        """Applying the remediation in order must bring every region to its expected final state."""
        tmp_root, data_dir = _stage_scratch_data_dir()
        try:
            state_out = tmp_root / "applied.json"
            _apply_remediation(data_dir, REMEDIATION_PATH, state_out)
            applied = json.loads(state_out.read_text())
            assert applied["violations"] == [], (
                f"Application violations: {applied['violations'][:10]}"
            )
            expected = _expected_final_state()
            final = applied["final_state"]
            mismatches = []
            for region, tenants in expected.items():
                for tenant_id, bal in tenants.items():
                    got = (final.get(region, {}) or {}).get(tenant_id, {})
                    for resource, v in bal.items():
                        g = got.get(resource, 0)
                        if g != v:
                            mismatches.append((region, tenant_id, resource, g, v))
            assert not mismatches, (
                f"Convergence mismatches (first 10): {mismatches[:10]}"
            )
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)

    def test_remediation_ordered_invariants(self) -> None:
        """After applying in order, non-negative balances and pool-capacity caps must hold."""
        tmp_root, data_dir = _stage_scratch_data_dir()
        try:
            state_out = tmp_root / "applied.json"
            _apply_remediation(data_dir, REMEDIATION_PATH, state_out)
            applied = json.loads(state_out.read_text())
            final = applied["final_state"]
            pools = _pool_definitions_via_node()
            for region, tenants in final.items():
                for tenant_id, bal in tenants.items():
                    for resource, v in bal.items():
                        assert v >= 0, (
                            f"Negative balance {region}/{tenant_id}/{resource}={v}"
                        )
            for pool_id, pool in pools.items():
                total = 0
                for region, tenants in final.items():
                    for m in pool["members"]:
                        if m in tenants and "storage_bytes" in tenants[m]:
                            total += tenants[m]["storage_bytes"]
                assert total <= pool["capacity"], (
                    f"Pool {pool_id} over capacity {total} > {pool['capacity']}"
                )
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)

    def test_remediation_chaos_interleave_converges(self) -> None:
        """Under randomized per-region interleavings, the script must still converge to the expected final state with no negative balances and no pool-capacity breaches at the end."""
        expected = _expected_final_state()
        pools = _pool_definitions_via_node()
        for seed in range(101, 185, 7):
            tmp_root, data_dir = _stage_scratch_data_dir()
            try:
                state_out = tmp_root / "applied.json"
                _apply_remediation(data_dir, REMEDIATION_PATH, state_out, seed=seed)
                applied = json.loads(state_out.read_text())
                assert applied["violations"] == [], (
                    f"seed {seed}: application violations {applied['violations'][:5]}"
                )
                final = applied["final_state"]
                for region, tenants in final.items():
                    for tenant_id, bal in tenants.items():
                        for resource, v in bal.items():
                            assert v >= 0, (
                                f"seed {seed}: negative {region}/{tenant_id}/{resource}"
                            )
                for pool_id, pool in pools.items():
                    total = 0
                    for region, tenants in final.items():
                        for m in pool["members"]:
                            if m in tenants and "storage_bytes" in tenants[m]:
                                total += tenants[m]["storage_bytes"]
                    assert total <= pool["capacity"], (
                        f"seed {seed}: pool {pool_id} over cap"
                    )
                for region, tenants in expected.items():
                    for tenant_id, bal in tenants.items():
                        got = (final.get(region, {}) or {}).get(tenant_id, {})
                        for resource, v in bal.items():
                            assert got.get(resource, 0) == v, (
                                f"seed {seed}: {region}/{tenant_id}/{resource} mismatch"
                            )
            finally:
                shutil.rmtree(tmp_root, ignore_errors=True)

    def test_remediation_script_length_bounded(self) -> None:
        """Remediation script length must stay under 1500 entries — a minimal plan has at most one entry per drifted (region, tenant, resource) triple."""
        entries = _load_remediation_lines()
        assert len(entries) < 1500, (
            f"Remediation script too long: {len(entries)} entries. A minimal plan "
            f"has at most one entry per drifted (region, tenant, resource) triple."
        )

    def test_remediation_no_zero_deltas(self) -> None:
        """A minimal remediation script contains no zero-delta entries — they are no-ops."""
        entries = _load_remediation_lines()
        zeros = [i for i, e in enumerate(entries) if e["delta"] == 0]
        assert not zeros, (
            f"Zero-delta entries at indices (first 10): {zeros[:10]}. "
            f"Zero-delta entries are redundant and must be removed."
        )

    def test_remediation_unique_triples(self) -> None:
        """Each (region, tenant_id, resource) triple may appear at most once; coalesce split-step grants and releases into a single delta per triple."""
        entries = _load_remediation_lines()
        seen: dict[tuple[str, str, str], int] = {}
        dupes = []
        for i, e in enumerate(entries):
            key = (e["region"], e["tenant_id"], e["resource"])
            if key in seen:
                dupes.append((key, seen[key], i))
            else:
                seen[key] = i
        assert not dupes, (
            f"Duplicate (region, tenant_id, resource) triples (first 5): {dupes[:5]}."
        )

    def test_remediation_every_intermediate_step_respects_invariants(self) -> None:
        """Applying entries one-by-one in order, every intermediate state must respect non-negativity and pool capacities."""
        entries = _load_remediation_lines()
        pools = _pool_definitions_via_node()
        pool_of = {}
        for pool_id, pool in pools.items():
            for m in pool["members"]:
                pool_of[m] = pool_id
        state = {}
        for region_dir in sorted((Path("/app") / "data" / "regions").iterdir()):
            state[region_dir.name] = json.loads((region_dir / "state.json").read_text())
        pool_total = {p: 0 for p in pools}
        for region, region_state in state.items():
            for tenant_id, bal in region_state.items():
                if tenant_id in pool_of and "storage_bytes" in bal:
                    pool_total[pool_of[tenant_id]] += bal["storage_bytes"]
        starting_pool = dict(pool_total)

        for step_idx, e in enumerate(entries):
            region = e["region"]
            tenant_id = e["tenant_id"]
            resource = e["resource"]
            delta = e["delta"]
            if tenant_id not in state[region]:
                state[region][tenant_id] = {}
            prev = state[region][tenant_id].get(resource, 0)
            next_val = prev + delta
            assert next_val >= 0, (
                f"Step {step_idx}: {region}/{tenant_id}/{resource} would go negative: {prev}+{delta}={next_val}"
            )
            if tenant_id in pool_of and resource == "storage_bytes":
                pool_id = pool_of[tenant_id]
                new_pool_total = pool_total[pool_id] + delta
                ceiling = starting_pool[pool_id]
                assert new_pool_total <= ceiling, (
                    f"Step {step_idx}: pool {pool_id} rose above starting total {ceiling}: "
                    f"{pool_total[pool_id]}+{delta}={new_pool_total}"
                )
                pool_total[pool_id] = new_pool_total
            state[region][tenant_id][resource] = next_val

        for pool_id, total in pool_total.items():
            assert total <= pools[pool_id]["capacity"], (
                f"Final pool {pool_id} total {total} exceeds capacity {pools[pool_id]['capacity']}"
            )
