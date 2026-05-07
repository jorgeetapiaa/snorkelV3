"""Tests for milestone 1. Run this file alone to verify only milestone 1: pytest tests/test_m1.py"""

import json
import subprocess
from pathlib import Path

from conftest import ORACLE_SPEC_PATH, ORACLE_RESOURCE_TYPES_PATH


CANONICAL_DRIFT_PATH = Path("/app/drifted_tenants.json")


def _load_agent_drift():
    assert CANONICAL_DRIFT_PATH.exists(), f"Agent must write {CANONICAL_DRIFT_PATH}"
    return json.loads(CANONICAL_DRIFT_PATH.read_text())


def _node_eval(js: str) -> str:
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=90)
    assert r.returncode == 0, f"Node oracle failed: {r.stderr}"
    return r.stdout


def _compute_oracle_drift():
    header = (
        "const fs = require('fs');\n"
        "const path = require('path');\n"
        f"const {{ canonicalBalances }} = require({json.dumps(ORACLE_SPEC_PATH)});\n"
        f"const {{ isSharedPoolResource }} = require({json.dumps(ORACLE_RESOURCE_TYPES_PATH)});\n"
    )
    body = """
const dataDir = '/app/data';
const tenants = JSON.parse(fs.readFileSync(path.join(dataDir, 'tenants.json'), 'utf8'));
const pools = JSON.parse(fs.readFileSync(path.join(dataDir, 'shared_pools.json'), 'utf8'));
const regions = fs.readdirSync(path.join(dataDir, 'regions')).sort();
const canonical = canonicalBalances(dataDir, regions, tenants, pools);
const regionStates = {};
for (const r of regions) regionStates[r] = JSON.parse(fs.readFileSync(path.join(dataDir, 'regions', r, 'state.json'), 'utf8'));
const out = [];
for (const tenantId of Object.keys(tenants)) {
  const tenant = tenants[tenantId];
  const owner = tenant.owner_region;
  const target = {};
  for (const r of regions) {
    if (r === owner) target[r] = canonical[tenantId];
    else { target[r] = {}; for (const k of Object.keys(canonical[tenantId])) target[r][k] = 0; }
  }
  const affected = new Set();
  const resourcesDiverging = new Set();
  for (const r of regions) {
    for (const resource of Object.keys(target[r])) {
      const cur = (regionStates[r][tenantId] || {})[resource] || 0;
      const tgt = target[r][resource] || 0;
      if (cur !== tgt) { affected.add(r); resourcesDiverging.add(resource); }
    }
  }
  if (affected.size === 0) continue;
  let kind;
  const nonPoolDiverging = Array.from(resourcesDiverging).filter(x => !isSharedPoolResource(x));
  const poolDiverging = Array.from(resourcesDiverging).filter(x => isSharedPoolResource(x));
  const ownerDiverges = affected.has(owner);
  const nonOwnerDiverges = Array.from(affected).some(r => r !== owner);
  if (nonPoolDiverging.length > 0 && ownerDiverges && !nonOwnerDiverges) kind = 'owner_stale';
  else if (nonPoolDiverging.length > 0 && nonOwnerDiverges) kind = 'shadow';
  else if (poolDiverging.length > 0) kind = 'pool_drift';
  else kind = 'owner_stale';
  out.push({ tenant_id: tenantId, divergence_kind: kind, affected_regions: Array.from(affected).sort() });
}
out.sort((a, b) => a.tenant_id < b.tenant_id ? -1 : 1);
process.stdout.write(JSON.stringify(out));
"""
    return json.loads(_node_eval(header + body))


def _tenant_count_via_node() -> int:
    js = "const fs=require('fs');process.stdout.write(String(Object.keys(JSON.parse(fs.readFileSync('/app/data/tenants.json','utf8'))).length));"
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return int(r.stdout.strip())


class TestMilestone1:
    """Tests for milestone 1: drifted tenant classification from region states vs arbitration canonical."""

    def test_drifted_output_file_exists_and_is_list(self) -> None:
        """The drifted_tenants.json file must exist at /app and decode as a JSON array."""
        drift = _load_agent_drift()
        assert isinstance(drift, list), "drifted_tenants.json must be a JSON array"

    def test_drifted_entry_shape(self) -> None:
        """Every entry must carry tenant_id, divergence_kind, and affected_regions fields."""
        drift = _load_agent_drift()
        assert len(drift) > 0, (
            "No drifted tenants reported; the dataset contains drift."
        )
        required_kinds = {"owner_stale", "shadow", "pool_drift"}
        required_keys = {"tenant_id", "divergence_kind", "affected_regions"}
        for entry in drift:
            assert set(entry.keys()) == required_keys, (
                f"Each entry must have exactly keys {sorted(required_keys)}, got {sorted(entry.keys())}: {entry}"
            )
            assert isinstance(entry["tenant_id"], str)
            assert entry["divergence_kind"] in required_kinds, (
                f"Unknown divergence_kind: {entry['divergence_kind']}"
            )
            assert isinstance(entry["affected_regions"], list)
            assert all(isinstance(r, str) for r in entry["affected_regions"])

    def test_drifted_tenant_set_matches_oracle(self) -> None:
        """The set of drifted tenant IDs must exactly match the oracle's classification."""
        agent = _load_agent_drift()
        oracle = _compute_oracle_drift()
        agent_ids = {e["tenant_id"] for e in agent}
        oracle_ids = {e["tenant_id"] for e in oracle}
        missing = oracle_ids - agent_ids
        extra = agent_ids - oracle_ids
        assert not missing, f"Missing drifted tenants: {sorted(missing)[:10]}"
        assert not extra, f"Incorrectly reported drifted tenants: {sorted(extra)[:10]}"

    def test_drifted_divergence_kind_matches_oracle(self) -> None:
        """For every agent-reported tenant, divergence_kind must match the oracle's classification."""
        agent = _load_agent_drift()
        oracle = {e["tenant_id"]: e for e in _compute_oracle_drift()}
        mismatches = []
        for entry in agent:
            ref = oracle.get(entry["tenant_id"])
            if not ref:
                continue
            if entry["divergence_kind"] != ref["divergence_kind"]:
                mismatches.append(
                    (
                        entry["tenant_id"],
                        entry["divergence_kind"],
                        ref["divergence_kind"],
                    )
                )
        assert not mismatches, (
            f"Divergence kind mismatches (first 10): {mismatches[:10]}"
        )

    def test_drifted_affected_regions_match_oracle(self) -> None:
        """For every agent-reported tenant, affected_regions must exactly match the oracle's set."""
        agent = _load_agent_drift()
        oracle = {e["tenant_id"]: e for e in _compute_oracle_drift()}
        mismatches = []
        for entry in agent:
            ref = oracle.get(entry["tenant_id"])
            if not ref:
                continue
            if sorted(entry["affected_regions"]) != sorted(ref["affected_regions"]):
                mismatches.append(entry["tenant_id"])
        assert not mismatches, (
            f"Affected region mismatches (first 10): {mismatches[:10]}"
        )

    def test_drifted_entries_sorted_by_tenant_id(self) -> None:
        """Entries must be sorted ascending by tenant_id string comparison."""
        drift = _load_agent_drift()
        ids = [e["tenant_id"] for e in drift]
        assert ids == sorted(ids), "Entries must be sorted by tenant_id ascending."

    def test_drifted_affected_regions_array_is_sorted(self) -> None:
        """Each entry's affected_regions array must itself be sorted ascending."""
        drift = _load_agent_drift()
        bad = [
            e["tenant_id"]
            for e in drift
            if e["affected_regions"] != sorted(e["affected_regions"])
        ]
        assert not bad, (
            f"affected_regions must be sorted ascending in each entry: {bad[:10]}"
        )

    def test_drifted_count_within_total_bound(self) -> None:
        """Drift set must include at least one tenant and not exceed the total tenant count."""
        drift = _load_agent_drift()
        total = _tenant_count_via_node()
        assert 1 <= len(drift) <= total, (
            f"Drift count {len(drift)} out of range for {total} tenants."
        )

    def test_drifted_tenant_ids_unique(self) -> None:
        """tenant_id values must be unique: one entry per drifted tenant, no duplicates."""
        drift = _load_agent_drift()
        ids = [e["tenant_id"] for e in drift]
        seen: set[str] = set()
        duplicates: list[str] = []
        for tid in ids:
            if tid in seen and tid not in duplicates:
                duplicates.append(tid)
            seen.add(tid)
        assert not duplicates, (
            f"tenant_id must be unique in drifted_tenants.json; duplicates: {duplicates[:10]}"
        )
