"""Verifier suite for the cpp-dapr-component-arbiter task.

The suite re-derives the eight expected report fields from the pinned
input fixture by an independent Python translation of the specification,
hash-locks them against the canonical bytes of the agent's report, and
exercises hidden datasets via the freshly-compiled native binary to catch
agents that memorise the pinned report rather than implementing the
contract.
"""
from __future__ import annotations

import hashlib
import json
import stat
import subprocess
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

import pytest

INPUT_DIR = Path("/app/dpaudit")
COMPONENTS_DIR = INPUT_DIR / "components"
SUBSCRIPTIONS_DIR = INPUT_DIR / "subscriptions"
APPS_DIR = INPUT_DIR / "apps"
POLICY_PATH = INPUT_DIR / "policy.json"
REPORT_PATH = Path("/app/component_audit.json")
BUILD_DIR = Path("/app/build")
BINARY_PATH = BUILD_DIR / "component_auditor"
SRC_DIR = Path("/app/src")
INC_DIR = Path("/app/include")

ALLOWED_TOP_KEYS = frozenset({
    "app_anomalies",
    "broadcast_trace",
    "component_cycles",
    "component_inventory",
    "failing_audit",
    "invoke_schedule",
    "retry_pin_clusters",
    "subscription_overrides",
})

ALLOWED_ANOMALY_KINDS = frozenset({
    "missing_broadcast_topic",
    "missing_depends_component",
    "unknown_app",
})

ALLOWED_TIERS = frozenset({"app", "realm", "route"})
ALLOWED_ORIGINS = frozenset({"enabled", "delegated", "retry_pin"})
ALLOWED_TAINT_REASONS = frozenset({
    "downstream_of_failing",
    "requires_failing",
    "self_failing",
})
ALLOWED_KIND_VALUES = frozenset({"component", "draft"})

EXPECTED_FIELD_HASHES = {
    "app_anomalies": "2eaf0c8f6ebacd40de60e224a0bc90b9b7b37c97cfa259e1dfb6357f392c802d",
    "broadcast_trace": "9915f1e6d049f4e04221bfda2b9542b20fd502b5cc3bbbe45b03e7fa1bb96d20",
    "component_cycles": "e29523f721ecb8cc81c4b30a4d0efc58679b0e9776d69b2fb6ea92bd877fd2a2",
    "component_inventory": "b136a6a0fe249b381f5cf265eb5c4945de7c6ee5535846bd127130710a889cf3",
    "failing_audit": "be0ecd3619592c807e9d7ccd1f62d54d5d41941516c5dab46a17791daea9e1ba",
    "invoke_schedule": "a347b4661c1342f78a322dfa0489f9e4e91d52ddd5e96ade2460087e54a429ab",
    "retry_pin_clusters": "889e83b45c6a5d8a84e0924267078b59d3e50cf88e80dd7b8346e24547906b74",
    "subscription_overrides": "a2476bc136e2dcd79be9bcb2967dfcb5a5cd21f03124deb68de773a0f9e4defe",
}

EXPECTED_INPUT_TREE_SHA256 = "e4c347933e70baf1960bc012c4a805f8330c1b7eb1227b34d68289333d5b7247"


def canonical_field_hash(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def canonical_input_tree_hash(root: Path) -> str:
    files = sorted(p for p in root.rglob("*") if p.is_file())
    parts: list[bytes] = []
    for p in files:
        rel = p.relative_to(root).as_posix()
        parts.append(rel.encode("utf-8"))
        parts.append(b"\x00")
        parts.append(p.read_bytes())
        parts.append(b"\x00")
    return hashlib.sha256(b"".join(parts)).hexdigest()


def load_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Reference implementation - independent re-derivation from the specification.
# ---------------------------------------------------------------------------


def _load_policy(input_dir: Path) -> dict[str, Any]:
    return load_json(input_dir / "policy.json")


def _load_components(input_dir: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in sorted((input_dir / "components").glob("*.component.json")):
        out.append(load_json(p))
    out.sort(key=lambda j: j["id"])
    return out


def _load_subscriptions(input_dir: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in sorted((input_dir / "subscriptions").glob("*.subscription.json")):
        out.append(load_json(p))
    out.sort(key=lambda c: c["id"])
    return out


def _load_apps(input_dir: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for p in sorted((input_dir / "apps").glob("*.app.json")):
        out.append(load_json(p))
    out.sort(key=lambda h: h["id"])
    return out


def _compute_anomalies(
    components: list[dict[str, Any]],
    app_by_id: dict[str, dict[str, Any]],
    components_by_id: dict[str, dict[str, Any]],
    components_by_topic: dict[str, list[dict[str, Any]]],
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for j in components:
        if j["app_id"] not in app_by_id:
            out.append({
                "detail": "app descriptor not found",
                "kind": "unknown_app",
                "source": j["id"],
                "target": j["app_id"],
            })
    for j in components:
        for d in j["depends_components"]:
            if d not in components_by_id:
                out.append({
                    "detail": "depends component not found",
                    "kind": "missing_depends_component",
                    "source": j["id"],
                    "target": d,
                })
    for j in components:
        for g in j["broadcasts_topics"]:
            if not components_by_topic.get(g):
                out.append({
                    "detail": "no component claims this topic",
                    "kind": "missing_broadcast_topic",
                    "source": j["id"],
                    "target": g,
                })
    out.sort(key=lambda v: (v["kind"], v["source"], v["target"]))
    return out


def _strongly_connected_components(
    nodes: list[str], adj: dict[str, list[str]]
) -> list[list[str]]:
    index_counter = [0]
    stack: list[str] = []
    on_stack: dict[str, bool] = {}
    index: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    sccs: list[list[str]] = []

    def strongconnect(v: str) -> None:
        index[v] = index_counter[0]
        lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack[v] = True
        for w in adj.get(v, []):
            if w not in index:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif on_stack.get(w):
                lowlink[v] = min(lowlink[v], index[w])
        if lowlink[v] == index[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack[w] = False
                comp.append(w)
                if w == v:
                    break
            sccs.append(comp)

    for n in nodes:
        if n not in index:
            strongconnect(n)
    return sccs


def _compute_cycles(
    components: list[dict[str, Any]],
    components_by_id: dict[str, dict[str, Any]],
) -> list[list[str]]:
    nodes = [j["id"] for j in components]
    adj: dict[str, list[str]] = {}
    for j in components:
        adj[j["id"]] = [d for d in j["depends_components"] if d in components_by_id]
    sccs = _strongly_connected_components(nodes, adj)
    out: list[list[str]] = []
    for comp in sccs:
        if len(comp) >= 2:
            out.append(sorted(comp))
        elif len(comp) == 1 and comp[0] in adj.get(comp[0], []):
            out.append(sorted(comp))
    out.sort(key=lambda c: c[0])
    return out


def _subscription_sets_for_component(
    j: dict[str, Any],
    app_by_id: dict[str, dict[str, Any]],
    subscriptions: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    app_subs: list[dict[str, Any]] = []
    realm_subs: list[dict[str, Any]] = []
    route_subs: list[dict[str, Any]] = []
    C = app_by_id.get(j["app_id"])
    for c in subscriptions:
        if c["tier"] == "app" and C is not None and c["applies_to"] == C["id"]:
            app_subs.append(c)
        elif c["tier"] == "realm" and C is not None and c["applies_to"] == C["realm"]:
            realm_subs.append(c)
        elif c["tier"] == "route" and c["applies_to"] == j["topic_class"]:
            route_subs.append(c)
    return app_subs, realm_subs, route_subs


def _overrides_and_enabled(
    components: list[dict[str, Any]],
    app_by_id: dict[str, dict[str, Any]],
    subscriptions: list[dict[str, Any]],
    policy: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    overrides: list[dict[str, Any]] = []
    enabled: dict[str, list[dict[str, Any]]] = {j["id"]: [] for j in components}
    tier_order = policy["subscription_scope_order"]
    for j in components:
        if j["kind"] == "draft":
            continue
        app_subs, realm_subs, route_subs = _subscription_sets_for_component(
            j, app_by_id, subscriptions
        )
        sets = {"app": app_subs, "realm": realm_subs, "route": route_subs}
        for m in j["enable_ticks"]:
            winning: tuple[str, str] | None = None
            for tier in tier_order:
                matches: list[str] = []
                for c in sets[tier]:
                    for ex in c["block_windows"]:
                        if ex[0] <= m < ex[1]:
                            matches.append(c["id"])
                            break
                if matches:
                    winning = (tier, min(matches))
                    break
            if winning is not None:
                overrides.append({
                    "component_id": j["id"],
                    "subscription_id": winning[1],
                    "tick": m,
                    "tier": winning[0],
                })
            else:
                enabled[j["id"]].append(
                    {"component_id": j["id"], "origin": "enabled", "tick": m}
                )
    overrides.sort(key=lambda o: (o["component_id"], o["tick"]))
    return overrides, enabled


def _broadcast_graph(
    components: list[dict[str, Any]],
    components_by_topic: dict[str, list[dict[str, Any]]],
) -> dict[str, list[str]]:
    adj: dict[str, list[str]] = {j["id"]: [] for j in components}
    for j in components:
        seen: set[str] = set()
        for g in j["broadcasts_topics"]:
            ks = components_by_topic.get(g, [])
            for k in sorted(ks, key=lambda x: x["id"]):
                if k["id"] not in seen:
                    seen.add(k["id"])
                    adj[j["id"]].append(k["id"])
    return adj


def _bfs_broadcast(
    start_component: str,
    start_tick: int,
    components_by_id: dict[str, dict[str, Any]],
    components_by_topic: dict[str, list[dict[str, Any]]],
    horizon: int,
) -> list[dict[str, Any]]:
    emitted: list[dict[str, Any]] = []
    queue: deque[tuple[str, int]] = deque([(start_component, start_tick)])
    seen: set[tuple[str, int]] = {(start_component, start_tick)}
    while queue:
        cur, m = queue.popleft()
        J = components_by_id[cur]
        for g in J["broadcasts_topics"]:
            ks = components_by_topic.get(g, [])
            if not ks:
                continue
            mp = min(m + 1, horizon - 1)
            for K in sorted(ks, key=lambda x: x["id"]):
                emitted.append({
                    "source_component": cur,
                    "target_component": K["id"],
                    "tick": mp,
                })
                if (K["id"], mp) not in seen:
                    seen.add((K["id"], mp))
                    queue.append((K["id"], mp))
    return emitted


def _plan_and_trace(
    components: list[dict[str, Any]],
    components_by_id: dict[str, dict[str, Any]],
    components_by_topic: dict[str, list[dict[str, Any]]],
    enabled: dict[str, list[dict[str, Any]]],
    policy: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    horizon = policy["invoke_horizon"]
    plan: dict[str, list[dict[str, Any]]] = {
        j["id"]: list(enabled[j["id"]]) for j in components
    }
    broadcasts: list[dict[str, Any]] = []
    for j in components:
        if j["kind"] == "draft":
            continue
        for r in enabled[j["id"]]:
            broadcasts.extend(
                _bfs_broadcast(j["id"], r["tick"], components_by_id, components_by_topic, horizon)
            )
    existing: set[tuple[str, int]] = set()
    for aid, runs in plan.items():
        for r in runs:
            existing.add((aid, r["tick"]))
    for entry in broadcasts:
        K = components_by_id[entry["target_component"]]
        if K["kind"] == "draft":
            continue
        key = (entry["target_component"], entry["tick"])
        if key in existing:
            continue
        existing.add(key)
        plan[entry["target_component"]].append({
            "component_id": entry["target_component"],
            "origin": "delegated",
            "tick": entry["tick"],
        })
    return plan, broadcasts


def _retry_pin(
    components: list[dict[str, Any]],
    components_by_id: dict[str, dict[str, Any]],
    fwd_adj: dict[str, list[str]],
    plan: dict[str, list[dict[str, Any]]],
    policy: dict[str, Any],
) -> list[dict[str, Any]]:
    threshold = policy["retry_pin_threshold"]
    window = policy["retry_window"]
    seeds: list[str] = []
    for j in components:
        if j["kind"] == "draft":
            continue
        if j["retry_budget"] < threshold:
            continue
        if any(0 <= m < window for m in j["enable_ticks"]):
            seeds.append(j["id"])
    clusters: list[dict[str, Any]] = []
    pinned: set[str] = set()
    for s in seeds:
        visited: set[str] = {s}
        q: deque[str] = deque([s])
        while q:
            cur = q.popleft()
            for w in fwd_adj.get(cur, []):
                if w not in visited:
                    visited.add(w)
                    q.append(w)
        clusters.append({"cluster": sorted(visited), "seed_component": s})
        for member in visited:
            mj = components_by_id[member]
            if mj["kind"] == "draft":
                continue
            if mj["retry_budget"] >= threshold:
                pinned.add(member)
    clusters.sort(key=lambda c: c["seed_component"])
    existing: set[tuple[str, int]] = set()
    for aid, runs in plan.items():
        for r in runs:
            existing.add((aid, r["tick"]))
    for aid in pinned:
        if (aid, 0) not in existing:
            plan[aid].append({"component_id": aid, "origin": "retry_pin", "tick": 0})
            existing.add((aid, 0))
    return clusters


def _failing_audit(
    components: list[dict[str, Any]],
    components_by_id: dict[str, dict[str, Any]],
    dep_adj: dict[str, list[str]],
    fwd_adj: dict[str, list[str]],
) -> list[dict[str, Any]]:
    dep_rev: dict[str, list[str]] = defaultdict(list)
    for v, ws in dep_adj.items():
        for w in ws:
            dep_rev[w].append(v)
    reasons: dict[str, set[str]] = {j["id"]: set() for j in components}
    for j in components:
        if not j["failing"]:
            continue
        reasons[j["id"]].add("self_failing")
        seen: set[str] = {j["id"]}
        q: deque[str] = deque([j["id"]])
        while q:
            cur = q.popleft()
            for p in dep_rev.get(cur, []):
                if p not in seen:
                    seen.add(p)
                    reasons[p].add("requires_failing")
                    q.append(p)
        seen2: set[str] = {j["id"]}
        q2: deque[str] = deque([j["id"]])
        while q2:
            cur = q2.popleft()
            for w in fwd_adj.get(cur, []):
                if w not in seen2:
                    seen2.add(w)
                    reasons[w].add("downstream_of_failing")
                    q2.append(w)
    out: list[dict[str, Any]] = []
    for j in components:
        rs = sorted(reasons[j["id"]])
        out.append({"component_id": j["id"], "reasons": rs, "tainted": bool(rs)})
    return out


def compute_reference(input_dir: Path) -> dict[str, Any]:
    """Independent re-derivation of the eight expected report fields."""
    policy = _load_policy(input_dir)
    components = _load_components(input_dir)
    subscriptions = _load_subscriptions(input_dir)
    apps = _load_apps(input_dir)
    app_by_id = {h["id"]: h for h in apps}
    components_by_id = {j["id"]: j for j in components}
    components_by_topic: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for j in components:
        components_by_topic[j["topic_class"]].append(j)

    inventory = sorted(
        [
            {
                "app_id": j["app_id"],
                "id": j["id"],
                "kind": j["kind"],
                "retry_budget": j["retry_budget"],
                "topic_class": j["topic_class"],
            }
            for j in components
        ],
        key=lambda x: x["id"],
    )
    anomalies = _compute_anomalies(components, app_by_id, components_by_id, components_by_topic)
    cycles = _compute_cycles(components, components_by_id)
    overrides, enabled = _overrides_and_enabled(components, app_by_id, subscriptions, policy)
    fwd_adj = _broadcast_graph(components, components_by_topic)
    plan, broadcasts = _plan_and_trace(
        components, components_by_id, components_by_topic, enabled, policy
    )
    clusters = _retry_pin(components, components_by_id, fwd_adj, plan, policy)
    dep_adj: dict[str, list[str]] = {}
    for j in components:
        dep_adj[j["id"]] = [d for d in j["depends_components"] if d in components_by_id]
    taint = _failing_audit(components, components_by_id, dep_adj, fwd_adj)

    all_runs: list[dict[str, Any]] = []
    for aid in sorted(plan):
        for r in sorted(plan[aid], key=lambda x: (x["tick"], x["origin"])):
            all_runs.append(r)
    broadcasts_sorted = sorted(
        broadcasts, key=lambda e: (e["source_component"], e["tick"], e["target_component"])
    )
    return {
        "app_anomalies": anomalies,
        "component_cycles": cycles,
        "component_inventory": inventory,
        "failing_audit": taint,
        "invoke_schedule": all_runs,
        "retry_pin_clusters": clusters,
        "subscription_overrides": overrides,
        "broadcast_trace": broadcasts_sorted,
    }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def report_bytes() -> bytes:
    assert REPORT_PATH.exists(), (
        f"expected output at {REPORT_PATH} not found; agent must run the auditor binary"
    )
    return REPORT_PATH.read_bytes()


@pytest.fixture(scope="session")
def report(report_bytes: bytes) -> dict[str, Any]:
    return json.loads(report_bytes.decode("utf-8"))


def _run_binary_on(
    tmp_path: Path,
    components: list[dict[str, Any]],
    subscriptions: list[dict[str, Any]],
    apps: list[dict[str, Any]],
    policy: dict[str, Any],
) -> dict[str, Any]:
    in_dir = tmp_path / "in"
    in_dir.mkdir(exist_ok=True)
    (in_dir / "components").mkdir(exist_ok=True)
    (in_dir / "subscriptions").mkdir(exist_ok=True)
    (in_dir / "apps").mkdir(exist_ok=True)
    (in_dir / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
    for j in components:
        (in_dir / "components" / f"{j['id']}.component.json").write_text(
            json.dumps(j), encoding="utf-8"
        )
    for c in subscriptions:
        (in_dir / "subscriptions" / f"{c['id']}.subscription.json").write_text(
            json.dumps(c), encoding="utf-8"
        )
    for h in apps:
        (in_dir / "apps" / f"{h['id']}.app.json").write_text(
            json.dumps(h), encoding="utf-8"
        )
    out_path = tmp_path / "report.json"
    proc = subprocess.run(
        [str(BINARY_PATH), str(in_dir), str(out_path)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, (
        f"binary failed on hidden dataset: rc={proc.returncode} "
        f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )
    return json.loads(out_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestInputIntegrity:
    """The agent must not mutate the pinned input fixture."""

    def test_canonical_input_tree_hash_unchanged(self) -> None:
        """Concatenated file bytes under /app/dpaudit hash to the pinned digest."""
        h = canonical_input_tree_hash(INPUT_DIR)
        assert h == EXPECTED_INPUT_TREE_SHA256, (
            f"input fixture tree hash drifted: expected {EXPECTED_INPUT_TREE_SHA256}, "
            f"got {h}"
        )

    def test_policy_keys_pinned(self) -> None:
        """policy.json exposes exactly the four documented tunables."""
        p = _load_policy(INPUT_DIR)
        assert set(p.keys()) == {
            "invoke_horizon",
            "retry_pin_threshold",
            "retry_window",
            "subscription_scope_order",
        }
        assert p["subscription_scope_order"] == ["app", "route", "realm"]
        assert p["invoke_horizon"] == 300
        assert p["retry_window"] == 30
        assert p["retry_pin_threshold"] == 7

    def test_eleven_component_files_present(self) -> None:
        """The pinned fixture ships eleven component records."""
        files = sorted((INPUT_DIR / "components").glob("*.component.json"))
        assert len(files) == 11, (
            f"expected 11 component files in fixture, found {len(files)}"
        )


class TestBuildProvenance:
    """The agent must compile a real binary from its own source."""

    def test_binary_present_and_executable(self) -> None:
        """The auditor binary exists at /app/build/component_auditor and is executable."""
        assert BINARY_PATH.exists(), (
            f"binary not found at {BINARY_PATH}; agent must compile its source"
        )
        st = BINARY_PATH.stat()
        assert st.st_mode & stat.S_IXUSR, "binary is not executable"
        assert st.st_size > 4096, (
            f"binary is suspiciously small ({st.st_size} bytes)"
        )

    def test_binary_is_elf_executable(self) -> None:
        """The binary starts with the ELF magic bytes."""
        with open(BINARY_PATH, "rb") as f:
            head = f.read(4)
        assert head == b"\x7fELF", (
            f"binary at {BINARY_PATH} is not an ELF executable; got header {head!r}"
        )

    def test_source_files_present(self) -> None:
        """At least one substantial C++ source file under /app/src/."""
        sources = list(SRC_DIR.rglob("*.cpp")) + list(SRC_DIR.rglob("*.cc"))
        assert sources, f"no .cpp/.cc files found under {SRC_DIR}"
        total = sum(p.stat().st_size for p in sources)
        assert total > 4096, (
            f"total C++ source size is suspiciously small ({total} bytes)"
        )

    def test_binary_newer_than_sources(self) -> None:
        """The binary mtime is at or after the latest source mtime."""
        sources = list(SRC_DIR.rglob("*.cpp")) + list(SRC_DIR.rglob("*.cc"))
        if not sources:
            pytest.skip("no source files to compare")
        bin_mtime = BINARY_PATH.stat().st_mtime
        latest_src = max(p.stat().st_mtime for p in sources)
        assert bin_mtime + 0.5 >= latest_src, (
            f"binary mtime ({bin_mtime}) predates source mtime ({latest_src}); "
            f"agent must have recompiled after editing"
        )


class TestReportStructure:
    """The report has exactly eight keys, canonically encoded."""

    def test_exactly_eight_top_level_keys(self, report: dict[str, Any]) -> None:
        """No extra or missing top-level keys."""
        assert set(report.keys()) == ALLOWED_TOP_KEYS, (
            f"top-level keys mismatch: "
            f"missing={ALLOWED_TOP_KEYS - set(report.keys())} "
            f"extra={set(report.keys()) - ALLOWED_TOP_KEYS}"
        )

    def test_report_is_canonically_encoded(self, report_bytes: bytes) -> None:
        """The on-disk bytes are 2-space indented, sorted keys, no trailing newline."""
        text = report_bytes.decode("utf-8")
        assert not text.endswith("\n"), (
            "report must not end with a trailing newline"
        )
        payload = json.loads(text)
        rebuilt = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True)
        assert text == rebuilt, (
            "report bytes are not in canonical 2-space sorted-keys form"
        )

    def test_no_unknown_anomaly_kinds(self, report: dict[str, Any]) -> None:
        """Every anomaly kind is on the documented allowlist."""
        for v in report["app_anomalies"]:
            assert v["kind"] in ALLOWED_ANOMALY_KINDS, (
                f"unexpected anomaly kind: {v['kind']!r}"
            )

    def test_no_unknown_origins(self, report: dict[str, Any]) -> None:
        """Every invoke_schedule origin is on the documented allowlist."""
        for r in report["invoke_schedule"]:
            assert r["origin"] in ALLOWED_ORIGINS, (
                f"unexpected origin: {r['origin']!r}"
            )

    def test_no_unknown_taint_reasons(self, report: dict[str, Any]) -> None:
        """Every failing audit reason is on the documented allowlist."""
        for t in report["failing_audit"]:
            for r in t["reasons"]:
                assert r in ALLOWED_TAINT_REASONS, (
                    f"unexpected taint reason: {r!r}"
                )


class TestComponentInventory:
    """component_inventory enumerates every component with stable metadata."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """component_inventory canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["component_inventory"]) == (
            EXPECTED_FIELD_HASHES["component_inventory"]
        )

    def test_matches_independent_reference(self, report: dict[str, Any]) -> None:
        """component_inventory equals the value re-derived from the pinned input."""
        ref = compute_reference(INPUT_DIR)
        assert report["component_inventory"] == ref["component_inventory"]

    def test_includes_draft_component(self, report: dict[str, Any]) -> None:
        """The draft entity appears in inventory with kind 'draft'."""
        draft_entries = [e for e in report["component_inventory"] if e["kind"] == "draft"]
        assert len(draft_entries) == 1, (
            f"expected exactly one draft entry in inventory; got {draft_entries}"
        )
        assert draft_entries[0]["id"] == "cmp-draft-base"


class TestSubscriptionOverrides:
    """subscription_overrides records which tier won on blocked ticks."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """subscription_overrides canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["subscription_overrides"]) == (
            EXPECTED_FIELD_HASHES["subscription_overrides"]
        )

    def test_tier_values_on_allowlist(self, report: dict[str, Any]) -> None:
        """Each subscription tier is one of {app, realm, route}."""
        for o in report["subscription_overrides"]:
            assert o["tier"] in ALLOWED_TIERS, (
                f"unexpected tier: {o['tier']!r}"
            )

    def test_all_three_tiers_actually_present(self, report: dict[str, Any]) -> None:
        """The pinned fixture exercises every tier; all three must be among overrides."""
        tiers = {o["tier"] for o in report["subscription_overrides"]}
        assert {"app", "realm", "route"} <= tiers, (
            f"expected all three subscription tiers exercised; got {tiers}"
        )


class TestAppAnomalies:
    """app_anomalies covers every documented anomaly kind."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """app_anomalies canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["app_anomalies"]) == (
            EXPECTED_FIELD_HASHES["app_anomalies"]
        )

    def test_all_three_kinds_present(self, report: dict[str, Any]) -> None:
        """The fixture exercises all three anomaly kinds at least once."""
        kinds = {v["kind"] for v in report["app_anomalies"]}
        assert kinds == ALLOWED_ANOMALY_KINDS, (
            f"expected exactly {ALLOWED_ANOMALY_KINDS}; got {kinds}"
        )


class TestComponentCycles:
    """component_cycles reports non-trivial SCCs from the depends graph."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """component_cycles canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["component_cycles"]) == (
            EXPECTED_FIELD_HASHES["component_cycles"]
        )

    def test_cycle_uses_depends_not_broadcast(
        self, report: dict[str, Any]
    ) -> None:
        """The 2-cycle is over depends_components (cmp-cycle-a <-> cmp-cycle-b)."""
        assert ["cmp-cycle-a", "cmp-cycle-b"] in report["component_cycles"]


class TestInvokeSchedule:
    """invoke_schedule interleaves enabled, delegated, and retry_pin entries."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """invoke_schedule canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["invoke_schedule"]) == (
            EXPECTED_FIELD_HASHES["invoke_schedule"]
        )

    def test_draft_has_no_schedule_entries(
        self, report: dict[str, Any]
    ) -> None:
        """Draft components never appear in invoke_schedule regardless of ticks."""
        ids = {r["component_id"] for r in report["invoke_schedule"]}
        assert "cmp-draft-base" not in ids

    def test_all_three_origins_present(self, report: dict[str, Any]) -> None:
        """The fixture exercises every documented origin value."""
        origins = {r["origin"] for r in report["invoke_schedule"]}
        assert origins == ALLOWED_ORIGINS

    def test_retry_pin_only_at_slot_zero(self, report: dict[str, Any]) -> None:
        """Every retry_pin entry is at tick 0."""
        for r in report["invoke_schedule"]:
            if r["origin"] == "retry_pin":
                assert r["tick"] == 0


class TestBroadcastTrace:
    """broadcast_trace lists every enabled broadcast edge with the +1-tick hop."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """broadcast_trace canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["broadcast_trace"]) == (
            EXPECTED_FIELD_HASHES["broadcast_trace"]
        )

    def test_draft_can_be_broadcast_source(self, report: dict[str, Any]) -> None:
        """Draft components broadcast even though they have no schedule entries."""
        srcs = {t["source_component"] for t in report["broadcast_trace"]}
        assert "cmp-draft-base" in srcs


class TestRetryPinClusters:
    """retry_pin_clusters lists every cluster seeded by a retry-window tick."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """retry_pin_clusters canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["retry_pin_clusters"]) == (
            EXPECTED_FIELD_HASHES["retry_pin_clusters"]
        )

    def test_cluster_includes_seed_itself(self, report: dict[str, Any]) -> None:
        """Each cluster contains its seed_component as a member."""
        for c in report["retry_pin_clusters"]:
            assert c["seed_component"] in c["cluster"]


class TestFailingAudit:
    """failing_audit walks the two graphs in opposite directions from a failing source."""

    def test_field_hash_matches(self, report: dict[str, Any]) -> None:
        """failing_audit canonical hash matches the pinned digest."""
        assert canonical_field_hash(report["failing_audit"]) == (
            EXPECTED_FIELD_HASHES["failing_audit"]
        )

    def test_failing_component_has_self_reason(
        self, report: dict[str, Any]
    ) -> None:
        """The failing component carries self_failing."""
        q = [t for t in report["failing_audit"]
             if t["component_id"] == "cmp-failing-src"]
        assert len(q) == 1
        assert "self_failing" in q[0]["reasons"]

    def test_all_reason_values_exercised(self, report: dict[str, Any]) -> None:
        """The fixture exercises each documented taint reason at least once."""
        seen: set[str] = set()
        for t in report["failing_audit"]:
            for r in t["reasons"]:
                seen.add(r)
        assert seen == ALLOWED_TAINT_REASONS

    def test_clean_components_have_no_reasons(self, report: dict[str, Any]) -> None:
        """Components that are neither failing nor reachable carry empty reasons."""
        for t in report["failing_audit"]:
            if t["component_id"] in {
                "cmp-collect-audit",
                "cmp-cycle-a",
                "cmp-cycle-b",
                "cmp-init-anchor",
                "cmp-draft-base",
                "cmp-broadcast-fanout",
                "cmp-stray-app",
            }:
                assert t["reasons"] == [], (
                    f"{t['component_id']} should be clean; got reasons={t['reasons']}"
                )
                assert t["tainted"] is False


# ---------------------------------------------------------------------------
# Hidden datasets - anti-cheat against agents that memorise the pinned report.
# ---------------------------------------------------------------------------


def _app(idv: str, realm: str, tags: list[str] | None = None) -> dict[str, Any]:
    return {"id": idv, "realm": realm, "tags": tags or []}


def _subscription(idv: str, tier: str, applies_to: str,
            block_windows: list[list[int]]) -> dict[str, Any]:
    return {
        "id": idv,
        "tier": tier,
        "applies_to": applies_to,
        "block_windows": block_windows,
    }


def _component(idv: str, topic_class: str, ticks: list[int], app_id: str,
            retry_budget: int = 5, kind: str = "component",
            depends_components: list[str] | None = None,
            broadcasts_topics: list[str] | None = None,
            failing: bool = False) -> dict[str, Any]:
    return {
        "id": idv,
        "topic_class": topic_class,
        "kind": kind,
        "retry_budget": retry_budget,
        "enable_ticks": ticks,
        "app_id": app_id,
        "depends_components": depends_components or [],
        "broadcasts_topics": broadcasts_topics or [],
        "failing": failing,
    }


_HIDDEN_BASE_POLICY = {
    "invoke_horizon": 100,
    "subscription_scope_order": ["app", "route", "realm"],
    "retry_pin_threshold": 5,
    "retry_window": 20,
}


def test_hidden_app_beats_realm_under_default_order(tmp_path: Path) -> None:
    """When app and realm overlap on a tick, app wins as the higher tier."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    subscriptions = [
        _subscription("app-w-block", "app", "a-w", [[5, 10]]),
        _subscription("realm-x-block", "realm", "realm-x", [[5, 10]]),
    ]
    components = [_component("aa", "@x", [5], "a-w", retry_budget=1)]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    overrides = [o for o in out["subscription_overrides"] if o["component_id"] == "aa"]
    assert len(overrides) == 1
    assert overrides[0]["tier"] == "app"
    assert overrides[0]["subscription_id"] == "app-w-block"


def test_hidden_reordered_tier_makes_route_win(tmp_path: Path) -> None:
    """Switching subscription_scope_order moves the winning tier accordingly."""
    pol = dict(_HIDDEN_BASE_POLICY,
               subscription_scope_order=["route", "realm", "app"])
    apps = [_app("a-w", "realm-x")]
    subscriptions = [
        _subscription("app-w-block", "app", "a-w", [[5, 10]]),
        _subscription("route-x-block", "route", "@x", [[5, 10]]),
    ]
    components = [_component("aa", "@x", [5], "a-w", retry_budget=1)]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    overrides = [o for o in out["subscription_overrides"] if o["component_id"] == "aa"]
    assert len(overrides) == 1
    assert overrides[0]["tier"] == "route", (
        f"with route tier at the top of the order, route must win; got {overrides[0]}"
    )


def test_hidden_draft_never_scheduled(tmp_path: Path) -> None:
    """A draft component with a non-empty enable_ticks list still has zero schedule entries."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    subscriptions: list[dict[str, Any]] = []
    components = [
        _component("ph1", "@archive", [3, 7, 11], "a-w", retry_budget=2,
                kind="draft"),
        _component("real", "@x", [4], "a-w", retry_budget=2),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    scheduled_ids = {r["component_id"] for r in out["invoke_schedule"]}
    assert "ph1" not in scheduled_ids
    assert "real" in scheduled_ids


def test_hidden_topic_collision_in_broadcast(tmp_path: Path) -> None:
    """A single topic shared by N components broadcasts to all N when enabled."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    subscriptions: list[dict[str, Any]] = []
    components = [
        _component("src", "@s", [4], "a-w", retry_budget=1, broadcasts_topics=["@common"]),
        _component("ta", "@common", [], "a-w", retry_budget=1),
        _component("tb", "@common", [], "a-w", retry_budget=1),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    fired = [t for t in out["broadcast_trace"] if t["tick"] == 5]
    targets = {t["target_component"] for t in fired}
    assert targets == {"ta", "tb"}, (
        f"both topic-sharing components must be broadcast targets; got {targets}"
    )


def test_hidden_reverse_depends_only_walks_predecessors(tmp_path: Path) -> None:
    """Reverse-walking the depends graph stops at predecessors of the failing component."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    subscriptions: list[dict[str, Any]] = []
    components = [
        _component("q", "@q", [], "a-w", retry_budget=1, failing=True),
        _component("p1", "@p", [], "a-w", retry_budget=1, depends_components=["q"]),
        _component("p2", "@p2", [], "a-w", retry_budget=1, depends_components=["p1"]),
        _component("unreached", "@u", [], "a-w", retry_budget=1, depends_components=[]),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    by_id = {t["component_id"]: t for t in out["failing_audit"]}
    assert "requires_failing" in by_id["p1"]["reasons"]
    assert "requires_failing" in by_id["p2"]["reasons"]
    assert by_id["unreached"]["reasons"] == []


def test_hidden_broadcast_forward_taint(tmp_path: Path) -> None:
    """Failing taint walks forward through the broadcast graph successors."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    subscriptions: list[dict[str, Any]] = []
    components = [
        _component("q", "@q", [4], "a-w", retry_budget=1, broadcasts_topics=["@s1"],
                failing=True),
        _component("s1", "@s1", [], "a-w", retry_budget=1, broadcasts_topics=["@s2"]),
        _component("s2", "@s2", [], "a-w", retry_budget=1, broadcasts_topics=[]),
        _component("standalone", "@x", [], "a-w", retry_budget=1),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    by_id = {t["component_id"]: t for t in out["failing_audit"]}
    assert "downstream_of_failing" in by_id["s1"]["reasons"]
    assert "downstream_of_failing" in by_id["s2"]["reasons"]
    assert by_id["standalone"]["reasons"] == []


def test_hidden_retry_seed_requires_budget(tmp_path: Path) -> None:
    """A component in the retry window but below threshold does NOT seed a cluster."""
    pol = dict(_HIDDEN_BASE_POLICY, retry_pin_threshold=5)
    apps = [_app("a-w", "realm-x")]
    subscriptions: list[dict[str, Any]] = []
    components = [
        _component("low", "@l", [3], "a-w", retry_budget=4),
        _component("high", "@h", [4], "a-w", retry_budget=5),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    seeds = {c["seed_component"] for c in out["retry_pin_clusters"]}
    assert seeds == {"high"}, f"only retry_budget>=5 components may seed; got {seeds}"


def test_hidden_retry_seed_requires_window_tick(tmp_path: Path) -> None:
    """A high-budget component whose ticks are outside the retry window is NOT a seed."""
    pol = dict(_HIDDEN_BASE_POLICY, retry_pin_threshold=3,
               retry_window=10)
    apps = [_app("a-w", "realm-x")]
    subscriptions: list[dict[str, Any]] = []
    components = [
        _component("inside", "@i", [3], "a-w", retry_budget=7),
        _component("outside", "@o", [12, 50], "a-w", retry_budget=8),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    seeds = {c["seed_component"] for c in out["retry_pin_clusters"]}
    assert seeds == {"inside"}, (
        f"component 'outside' has no in-window tick and must not seed; got {seeds}"
    )


def test_hidden_self_loop_cycle_reported(tmp_path: Path) -> None:
    """A self-loop in depends_components counts as a non-trivial SCC."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    components = [_component("self", "@s", [], "a-w", retry_budget=1,
                       depends_components=["self"])]
    out = _run_binary_on(tmp_path, components, [], apps, pol)
    assert ["self"] in out["component_cycles"]


def test_hidden_missing_depends_reported(tmp_path: Path) -> None:
    """An unknown depends_components target emits missing_depends_component."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    components = [_component("a", "@a", [], "a-w", retry_budget=1,
                       depends_components=["nonexistent"])]
    out = _run_binary_on(tmp_path, components, [], apps, pol)
    kinds = {v["kind"] for v in out["app_anomalies"]}
    assert "missing_depends_component" in kinds


def test_hidden_unknown_app_silences_app_realm(tmp_path: Path) -> None:
    """A component with an unknown app_id still gets route-tier subscription overrides."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-w", "realm-x")]
    subscriptions = [
        _subscription("app-w-block", "app", "a-w", [[5, 10]]),
        _subscription("route-x-block", "route", "@x", [[5, 10]]),
    ]
    components = [_component("orphaned", "@x", [5], "a-missing", retry_budget=1)]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    overrides = [o for o in out["subscription_overrides"] if o["component_id"] == "orphaned"]
    assert len(overrides) == 1
    assert overrides[0]["tier"] == "route"
    assert overrides[0]["subscription_id"] == "route-x-block"
    kinds = {v["kind"] for v in out["app_anomalies"]
             if v["source"] == "orphaned"}
    assert "unknown_app" in kinds


def test_hidden_realm_does_not_match_app_id(tmp_path: Path) -> None:
    """A realm-tier subscription matches the app.realm, not app.id."""
    pol = dict(_HIDDEN_BASE_POLICY)
    apps = [_app("a-a", "realm-shared"), _app("a-b", "realm-shared")]
    subscriptions = [_subscription("realm-shared", "realm", "realm-shared", [[5, 10]])]
    components = [
        _component("aa", "@a", [5], "a-a", retry_budget=1),
        _component("bb", "@b", [5], "a-b", retry_budget=1),
    ]
    out = _run_binary_on(tmp_path, components, subscriptions, apps, pol)
    tiers = {o["tier"] for o in out["subscription_overrides"]}
    assert tiers == {"realm"}
    ids = {o["component_id"] for o in out["subscription_overrides"]}
    assert ids == {"aa", "bb"}
