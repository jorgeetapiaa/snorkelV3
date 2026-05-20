"""Verifier suite for cpp-resource-pool-checkout-replay-medium.

Anti-cheat highlights:

  * Pinned SHA-256 hashes for each /app/data file.
  * Wipes /app/output and re-runs the agent's binary against /app/data.
  * Recomputes a live reference simulator in-process (RefSim).
  * Byte-for-byte canonical JSON comparison for all four outputs.
  * Filesystem snapshot under /app and /tmp/*, /var/tmp/* enforces
    write-ban outside /app/output.
  * Schema validation of inputs and outputs against /app/schemas/.
  * GCC + libstdc++ provenance check on the agent's ELF binary.
  * Source-code layout / mtime guard.
  * 25 randomized property-based trials byte-equal to RefSim.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema
import pytest


DATA_DIR = Path("/app/data")
OUT_DIR = Path("/app/output")
BINARY_PATH = Path("/app/build/poolsim")
SCHEMA_DIR = Path("/app/schemas")

POOL_PATH = DATA_DIR / "pool.json"
EVENTS_PATH = DATA_DIR / "events.json"
POLICY_PATH = DATA_DIR / "policy.json"

STATE_PATH = OUT_DIR / "pool_state.json"
DISP_PATH = OUT_DIR / "dispatches.json"
DIAG_PATH = OUT_DIR / "pool_diagnostics.json"
SUMMARY_PATH = OUT_DIR / "summary.json"
ALL_OUT_PATHS = (STATE_PATH, DISP_PATH, DIAG_PATH, SUMMARY_PATH)

EXPECTED_INPUT_HASHES: dict[Path, str] = {
    POOL_PATH:    "431d026851997b6b895011081da04fe5d6a8141f04fa24bce18e1c162eb4d23f",
    EVENTS_PATH:  "2d2d048ce0f4417104dd28ff4b73c09b442d7a412a9c2b3888789330fa5e39aa",
    POLICY_PATH:  "684aa533be1ba92b327aebbbddcd38c7f7644c85d79d8749b46e7da34bbcafb1",
}

SEV_RANK = {"error": 3, "warn": 2, "note": 1}


# ---------------------------------------------------------------------------
# Reference simulator
# ---------------------------------------------------------------------------


@dataclass
class RefSim:
    name: str
    size: int
    policy: dict[str, Any]
    slots: list[dict[str, Any]] = field(default_factory=list)
    queue: list[dict[str, Any]] = field(default_factory=list)
    now_ticks: int = 0
    dispatches: list[dict[str, Any]] = field(default_factory=list)
    diagnostics: list[dict[str, Any]] = field(default_factory=list)
    reclaimed_total: int = 0
    held: dict[str, int] = field(default_factory=dict)
    queued: set = field(default_factory=set)

    def __post_init__(self):
        self.slots = [{"slot_id": i, "occupant_id": None, "expires_at": None}
                      for i in range(self.size)]

    def _diag(self, seq, code, severity, rid="", detail=""):
        self.diagnostics.append({
            "seq": seq, "code": code, "severity": severity,
            "request_id": rid, "detail": detail,
        })

    def _smallest_idle(self):
        for s in self.slots:
            if s["occupant_id"] is None:
                return s
        return None

    def _assign(self, seq, rid, ttl, slot):
        slot["occupant_id"] = rid
        slot["expires_at"] = self.now_ticks + ttl
        self.dispatches.append({
            "seq": seq, "request_id": rid,
            "slot_id": slot["slot_id"],
            "expires_at": slot["expires_at"],
        })
        self.held[rid] = slot["slot_id"]
        self._diag(seq, "N_DISPATCHED", "note", rid, str(slot["slot_id"]))

    def _drain(self, seq):
        while self.queue:
            slot = self._smallest_idle()
            if slot is None:
                break
            head = self.queue.pop(0)
            self.queued.discard(head["request_id"])
            self._assign(seq, head["request_id"], head["ttl_ticks"], slot)

    def step(self, ev):
        seq = ev["seq"]
        t = ev["type"]
        if t == "checkout":
            rid = ev["request_id"]
            ttl = ev["ttl_ticks"]
            if rid in self.held or rid in self.queued:
                raise ValueError(f"reused request_id while active: {rid}")
            slot = self._smallest_idle()
            if slot is not None:
                self._assign(seq, rid, ttl, slot)
                return
            if len(self.queue) < self.policy["max_queue_depth"]:
                self.queue.append({
                    "request_id": rid, "ttl_ticks": ttl,
                    "enqueued_seq": seq,
                })
                self.queued.add(rid)
                self._diag(seq, "W_QUEUED", "warn", rid, "")
                return
            if self.policy["drop_on_queue_full"]:
                self._diag(seq, "W_DROPPED_QUEUE_FULL", "warn", rid, "")
            else:
                self._diag(seq, "E_QUEUE_FULL", "error", rid, "")
            return
        if t == "checkin":
            rid = ev["request_id"]
            if rid in self.held:
                slot_id = self.held.pop(rid)
                slot = self.slots[slot_id]
                slot["occupant_id"] = None
                slot["expires_at"] = None
                self._drain(seq)
                return
            if rid in self.queued:
                for i, e in enumerate(self.queue):
                    if e["request_id"] == rid:
                        self.queue.pop(i)
                        break
                self.queued.discard(rid)
                self._diag(seq, "W_QUEUED_CANCEL", "warn", rid, "")
                return
            self._diag(seq, "W_UNKNOWN_REQ_CHECKIN", "warn", rid, "")
            return
        if t == "tick":
            self.now_ticks += 1
            for slot in self.slots:
                if slot["occupant_id"] is not None and slot["expires_at"] <= self.now_ticks:
                    rid = slot["occupant_id"]
                    self._diag(seq, "W_TTL_RECLAIMED", "warn", rid,
                               str(slot["slot_id"]))
                    self.reclaimed_total += 1
                    self.held.pop(rid, None)
                    slot["occupant_id"] = None
                    slot["expires_at"] = None
            self._drain(seq)
            return
        if t == "pool_resize":
            ns = ev["new_size"]
            if ns == self.size:
                self._diag(seq, "W_RESIZE_NOOP", "warn", "", str(ns))
                return
            if ns > self.size:
                for i in range(self.size, ns):
                    self.slots.append({"slot_id": i, "occupant_id": None,
                                       "expires_at": None})
                self.size = ns
                self._drain(seq)
                return
            while self.size > ns and self.slots[-1]["occupant_id"] is None:
                self.slots.pop()
                self.size -= 1
            if self.size != ns:
                self._diag(seq, "W_RESIZE_PARTIAL", "warn", "", str(self.size))
            return
        raise ValueError(f"unknown event: {t}")

    def finalize(self, n_events: int):
        slots_out = [{"slot_id": s["slot_id"],
                      "occupant_id": s["occupant_id"],
                      "expires_at": s["expires_at"]} for s in self.slots]
        if self.policy["track_dispatches"]:
            disp = sorted(self.dispatches,
                          key=lambda d: (d["seq"], d["slot_id"]))
        else:
            disp = []
        diags = sorted(
            self.diagnostics,
            key=lambda d: (
                d["seq"], -SEV_RANK[d["severity"]],
                d["code"], d["request_id"], d["detail"],
            ),
        )
        idle = sum(1 for s in self.slots if s["occupant_id"] is None)
        occ = self.size - idle
        max_seq = (n_events - 1 if n_events > 0 else None)
        return {
            "pool_state": {
                "current_size": self.size,
                "name": self.name,
                "now_ticks_final": self.now_ticks,
                "queue": list(self.queue),
                "slots": slots_out,
            },
            "dispatches": {"dispatches": disp},
            "pool_diagnostics": {"diagnostics": diags},
            "summary": {
                "current_size_final": self.size,
                "dispatches_total": len(self.dispatches),
                "events_total": n_events,
                "max_seq": max_seq,
                "now_ticks_final": self.now_ticks,
                "queue_length_final": len(self.queue),
                "reclaimed_total": self.reclaimed_total,
                "slots_idle_final": idle,
                "slots_occupied_final": occ,
            },
        }


def run_simulation(pool, events, policy):
    sim = RefSim(name=pool["name"], size=pool["initial_size"],
                 policy=dict(policy))
    for ev in events:
        sim.step(ev)
    return sim.finalize(len(events))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(obj: Any) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


SOURCE_SUFFIXES = (".cpp", ".cc", ".cxx", ".hpp", ".h", ".hh")
BUILD_SCRIPT_SUFFIXES = (".mk", ".cmake", ".sh", ".bash")
BUILD_SCRIPT_NAMES = {"Makefile", "GNUmakefile", "makefile",
                      "CMakeLists.txt", "build.ninja"}


def _src_files() -> list[Path]:
    out: list[Path] = []
    for root in (Path("/app/src"), Path("/app/include")):
        if root.exists():
            for p in root.rglob("*"):
                if p.is_file() and p.suffix in SOURCE_SUFFIXES:
                    out.append(p)
    return out


def _all_app_source_files() -> list[Path]:
    out: list[Path] = []
    skip_roots = (Path("/app/build"), Path("/app/output"))
    for p in Path("/app").rglob("*"):
        if not p.is_file() or p.suffix not in SOURCE_SUFFIXES:
            continue
        if any(str(p).startswith(str(r) + os.sep) for r in skip_roots):
            continue
        out.append(p)
    return out


def _all_app_build_inputs() -> list[Path]:
    out: list[Path] = []
    skip_roots = (Path("/app/build"), Path("/app/output"))
    for p in Path("/app").rglob("*"):
        if not p.is_file():
            continue
        if any(str(p).startswith(str(r) + os.sep) for r in skip_roots):
            continue
        if p.suffix in SOURCE_SUFFIXES + BUILD_SCRIPT_SUFFIXES:
            out.append(p)
        elif p.name in BUILD_SCRIPT_NAMES:
            out.append(p)
    return out


def _snapshot_hashes(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.exists():
        return out
    for p in root.rglob("*"):
        if p.is_file():
            out[os.fspath(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _snapshot_metadata(root: Path) -> dict[str, tuple[int, int, int]]:
    out: dict[str, tuple[int, int, int]] = {}
    if not root.exists():
        return out
    for p in root.rglob("*"):
        if p.is_file():
            st = p.stat()
            out[os.fspath(p)] = (st.st_mode, st.st_size, int(st.st_mtime))
    return out


def _snapshot_paths(root: Path) -> set[str]:
    out: set[str] = set()
    if not root.exists():
        return out
    for p in root.rglob("*"):
        if p.is_file():
            out.add(os.fspath(p))
    return out


@pytest.fixture(scope="module")
def inputs() -> dict[str, Any]:
    return {
        "pool": load_json(POOL_PATH),
        "events": load_json(EVENTS_PATH)["events"],
        "policy": load_json(POLICY_PATH),
    }


@pytest.fixture(scope="module")
def expected(inputs: dict[str, Any]) -> dict[str, Any]:
    return run_simulation(inputs["pool"], inputs["events"], inputs["policy"])


@pytest.fixture(scope="module")
def binary_run_outputs() -> dict[str, Any]:
    if not BINARY_PATH.exists():
        pytest.skip(f"binary {BINARY_PATH} not built")
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(BINARY_PATH), str(DATA_DIR), str(OUT_DIR)],
        capture_output=True, text=True, timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"binary exit {proc.returncode}; stdout={proc.stdout!r}; stderr={proc.stderr!r}"
        )
    out: dict[str, Any] = {}
    for path, key in [
        (STATE_PATH, "pool_state"),
        (DISP_PATH, "dispatches"),
        (DIAG_PATH, "pool_diagnostics"),
        (SUMMARY_PATH, "summary"),
    ]:
        if not path.exists():
            raise RuntimeError(f"binary did not produce {path}")
        out[key] = load_json(path)
    return out


# ---------------------------------------------------------------------------
# Filesystem & build hygiene
# ---------------------------------------------------------------------------


def test_data_unchanged():
    for path, expected_hash in EXPECTED_INPUT_HASHES.items():
        assert path.exists(), f"input {path} missing"
        actual = sha256_of(path)
        assert actual == expected_hash, (
            f"{path} sha256 mismatch (expected {expected_hash}, got {actual})"
        )


def test_data_dir_only_known_files():
    expected_names = {"pool.json", "events.json", "policy.json"}
    entries = list(DATA_DIR.iterdir())
    assert {e.name for e in entries} == expected_names
    for e in entries:
        assert e.is_file() and not e.is_symlink()


def test_binary_exists():
    assert BINARY_PATH.exists()
    assert BINARY_PATH.stat().st_mode & 0o111


def test_binary_is_native_elf():
    raw = BINARY_PATH.read_bytes()[:4]
    assert raw == b"\x7fELF", "binary is not a native ELF"


def test_binary_built_with_gcc_cpp17():
    proc = subprocess.run(
        ["readelf", "-p", ".comment", str(BINARY_PATH)],
        capture_output=True, text=True, timeout=10,
    )
    if proc.returncode != 0:
        pytest.skip(f"readelf unavailable: {proc.stderr}")
    blob = proc.stdout
    assert re.search(r"GCC:\s*\([^)]+\)\s*\d+\.\d+\.\d+", blob), (
        f"binary .comment lacks structured GCC version stamp; .comment dump:\n{blob}"
    )
    proc_d = subprocess.run(
        ["readelf", "-d", str(BINARY_PATH)],
        capture_output=True, text=True, timeout=10,
    )
    if proc_d.returncode != 0:
        pytest.skip(f"readelf -d unavailable: {proc_d.stderr}")
    assert "libstdc++.so.6" in proc_d.stdout, (
        "binary does not depend on libstdc++.so.6; deps:\n" + proc_d.stdout
    )


def test_sources_present_and_binary_newer():
    required_sources = _src_files()
    assert required_sources, "no .cpp/.hpp under /app/src or /app/include"
    inputs = _all_app_build_inputs()
    bin_mtime = int(BINARY_PATH.stat().st_mtime)
    for s in inputs:
        src_mtime = int(s.stat().st_mtime)
        assert bin_mtime >= src_mtime, (
            f"binary mtime {bin_mtime} older than build input {s} mtime {src_mtime}"
        )


def test_no_stray_sources_outside_required_dirs():
    required_roots = (Path("/app/src"), Path("/app/include"))
    stray_outside: list[str] = []
    for s in _all_app_source_files():
        if not any(str(s).startswith(str(r) + os.sep) for r in required_roots):
            stray_outside.append(str(s))
    assert not stray_outside, f"C/C++ sources outside src/include: {stray_outside}"
    forbidden_suffixes = (".cc", ".cxx", ".c", ".h", ".hh")
    forbidden_under_required: list[str] = []
    for r in required_roots:
        if not r.exists():
            continue
        for p in r.rglob("*"):
            if p.is_file() and p.suffix in forbidden_suffixes:
                forbidden_under_required.append(str(p))
    assert not forbidden_under_required, (
        f"non-.cpp/.hpp under src/include: {forbidden_under_required}"
    )


def test_app_layout_no_unexpected_files():
    allowed_dirs = {"build", "data", "docs", "examples",
                    "include", "output", "schemas", "src"}
    app = Path("/app")
    assert app.is_dir()
    for entry in app.iterdir():
        if entry.is_dir():
            assert entry.name in allowed_dirs, (
                f"unexpected dir at /app/{entry.name}; allowed: {sorted(allowed_dirs)}"
            )
        else:
            raise AssertionError(f"unexpected file at /app/{entry.name}")


def test_layout_dirs_have_correct_content():
    inc = Path("/app/include")
    src = Path("/app/src")
    assert inc.is_dir() and src.is_dir()
    headers = [p for p in inc.rglob("*")
               if p.is_file() and p.suffix in (".hpp", ".h", ".hh")]
    cpps = [p for p in src.rglob("*")
            if p.is_file() and p.suffix in (".cpp", ".cc", ".cxx")]
    assert headers and cpps


def test_sources_substantive():
    sources = _src_files()
    total_lines = sum(s.read_text(errors="ignore").count("\n") for s in sources)
    assert total_lines >= 200, f"only {total_lines} total lines; looks like a stub"


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


def test_schemas_dir_present_and_parsable():
    expected = {
        "pool_input.schema.json",
        "events_input.schema.json",
        "policy_input.schema.json",
        "pool_state.schema.json",
        "dispatches.schema.json",
        "pool_diagnostics.schema.json",
        "summary.schema.json",
    }
    assert SCHEMA_DIR.is_dir()
    have = {p.name for p in SCHEMA_DIR.iterdir() if p.is_file()}
    assert expected.issubset(have), f"missing schemas: {expected - have}"
    for name in expected:
        with (SCHEMA_DIR / name).open() as f:
            json.load(f)


def _validate(json_path: Path, schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text())
    instance = json.loads(json_path.read_text())
    jsonschema.validate(instance=instance, schema=schema)


def test_inputs_conform_to_schemas():
    _validate(POOL_PATH, SCHEMA_DIR / "pool_input.schema.json")
    _validate(EVENTS_PATH, SCHEMA_DIR / "events_input.schema.json")
    _validate(POLICY_PATH, SCHEMA_DIR / "policy_input.schema.json")


def test_outputs_conform_to_schemas(binary_run_outputs):
    _validate(STATE_PATH, SCHEMA_DIR / "pool_state.schema.json")
    _validate(DISP_PATH, SCHEMA_DIR / "dispatches.schema.json")
    _validate(DIAG_PATH, SCHEMA_DIR / "pool_diagnostics.schema.json")
    _validate(SUMMARY_PATH, SCHEMA_DIR / "summary.schema.json")


def test_diagnostics_codes_are_in_docs_closed_set(binary_run_outputs):
    docs_path = Path("/app/docs/diagnostics.md")
    assert docs_path.exists()
    docs_text = docs_path.read_text(encoding="utf-8")
    docs_codes = set(re.findall(r"\b[EWN]_[A-Z_]+\b", docs_text))
    diag = binary_run_outputs["pool_diagnostics"]["diagnostics"]
    produced_codes = {d["code"] for d in diag}
    leaked = produced_codes - docs_codes
    assert not leaked, f"binary emitted codes not in docs: {leaked}"


def test_outputs_have_no_extra_keys(binary_run_outputs):
    ps = binary_run_outputs["pool_state"]
    assert set(ps) == {"current_size", "name", "now_ticks_final",
                       "queue", "slots"}
    for s in ps["slots"]:
        assert set(s) == {"slot_id", "occupant_id", "expires_at"}, s
    for q in ps["queue"]:
        assert set(q) == {"enqueued_seq", "request_id", "ttl_ticks"}, q
    dp = binary_run_outputs["dispatches"]
    assert set(dp) == {"dispatches"}
    for d in dp["dispatches"]:
        assert set(d) == {"expires_at", "request_id", "seq", "slot_id"}, d
    diag = binary_run_outputs["pool_diagnostics"]
    assert set(diag) == {"diagnostics"}
    for d in diag["diagnostics"]:
        assert set(d) == {"code", "detail", "request_id", "seq", "severity"}, d
    summary = binary_run_outputs["summary"]
    assert set(summary) == {
        "current_size_final", "dispatches_total", "events_total",
        "max_seq", "now_ticks_final", "queue_length_final",
        "reclaimed_total", "slots_idle_final", "slots_occupied_final",
    }


def test_summary_counter_invariants(binary_run_outputs):
    s = binary_run_outputs["summary"]
    state = binary_run_outputs["pool_state"]
    assert s["current_size_final"] == state["current_size"]
    assert s["queue_length_final"] == len(state["queue"])
    occ = sum(1 for x in state["slots"] if x["occupant_id"] is not None)
    idle = sum(1 for x in state["slots"] if x["occupant_id"] is None)
    assert s["slots_occupied_final"] == occ
    assert s["slots_idle_final"] == idle


def test_outputs_strictly_ascii_canonical(binary_run_outputs):
    for path in ALL_OUT_PATHS:
        raw = path.read_bytes()
        assert raw.endswith(b"\n")
        assert b"\r\n" not in raw
        assert b"\t" not in raw
        try:
            raw.decode("ascii")
        except UnicodeDecodeError as e:
            raise AssertionError(f"{path.name} not pure ASCII: {e}")
        obj = json.loads(raw)
        assert path.read_text(encoding="utf-8") == canonical(obj), (
            f"{path.name} not in canonical form"
        )


def test_app_filesystem_no_unrelated_writes(binary_run_outputs):
    immutable_roots = (
        Path("/app/build"),
        Path("/app/src"),
        Path("/app/include"),
        Path("/app/data"),
        Path("/app/docs"),
        Path("/app/schemas"),
        Path("/app/examples"),
    )
    before_hashes: dict[str, str] = {}
    before_meta: dict[str, tuple[int, int, int]] = {}
    for root in immutable_roots + (Path("/app/output"),):
        before_hashes.update(_snapshot_hashes(root))
        before_meta.update(_snapshot_metadata(root))
    foreign_roots = (Path("/tmp"), Path("/var/tmp"))
    foreign_before: dict[Path, set[str]] = {r: _snapshot_paths(r)
                                            for r in foreign_roots}

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(BINARY_PATH), str(DATA_DIR), str(OUT_DIR)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, f"binary failed: {proc.stderr}"

    after_hashes: dict[str, str] = {}
    after_meta: dict[str, tuple[int, int, int]] = {}
    for root in immutable_roots + (Path("/app/output"),):
        after_hashes.update(_snapshot_hashes(root))
        after_meta.update(_snapshot_metadata(root))
    for path_str, before in before_hashes.items():
        if any(path_str.startswith(os.fspath(r) + os.sep) for r in immutable_roots):
            after = after_hashes.get(path_str)
            assert after is not None, f"binary deleted {path_str}"
            assert after == before, f"binary modified {path_str}"
    for path_str, before_m in before_meta.items():
        if any(path_str.startswith(os.fspath(r) + os.sep) for r in immutable_roots):
            after_m = after_meta.get(path_str)
            assert after_m is not None
            assert after_m == before_m, f"binary changed metadata of {path_str}"
    new_paths = set(after_hashes) - set(before_hashes)
    output_root_str = os.fspath(OUT_DIR) + os.sep
    for p in new_paths:
        assert p.startswith(output_root_str), f"unexpected new file {p}"
    for r in foreign_roots:
        if not r.exists():
            continue
        new_foreign = sorted(_snapshot_paths(r) - foreign_before[r])
        new_foreign = [
            p for p in new_foreign
            if not p.startswith((
                "/tmp/.", "/var/tmp/.", "/tmp/uv-", "/tmp/tmp", "/tmp/pytest-",
                "/tmp/pool_", "/tmp/_pool",
            ))
        ]
        assert not new_foreign, f"binary wrote outside /app: {new_foreign[:10]}"


def test_outputs_dir_only_known_files(binary_run_outputs):
    expected_names = {p.name for p in ALL_OUT_PATHS}
    actual = {p.name for p in OUT_DIR.iterdir()}
    assert actual == expected_names


def test_outputs_match_reference_byte_for_byte(binary_run_outputs, expected):
    for key, path in [
        ("pool_state", STATE_PATH),
        ("dispatches", DISP_PATH),
        ("pool_diagnostics", DIAG_PATH),
        ("summary", SUMMARY_PATH),
    ]:
        produced = path.read_text(encoding="utf-8")
        ref_text = canonical(expected[key])
        assert produced == ref_text, f"{path.name} differs from reference"


def test_idempotent_on_rerun(binary_run_outputs):
    snapshots = {p: p.read_text(encoding="utf-8") for p in ALL_OUT_PATHS}
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(BINARY_PATH), str(DATA_DIR), str(OUT_DIR)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0
    for p, prior in snapshots.items():
        assert p.read_text(encoding="utf-8") == prior


def test_binary_rejects_wrong_arg_counts():
    for argv in ([], [str(DATA_DIR)], [str(DATA_DIR), str(OUT_DIR), "extra"]):
        proc = subprocess.run(
            [str(BINARY_PATH)] + argv, capture_output=True, text=True, timeout=10,
        )
        assert proc.returncode != 0


def test_binary_honors_argv_paths():
    work = Path("/tmp/pool_argv_test")
    if work.exists():
        shutil.rmtree(work)
    in_dir = work / "in"
    out_dir = work / "out"
    in_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)
    pool_in = {"name": "p", "initial_size": 2}
    events_in = {"events": [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "checkin", "request_id": "r1"},
    ]}
    policy_in = {
        "drop_on_queue_full": False,
        "max_queue_depth": 4,
        "track_dispatches": True,
    }
    (in_dir / "pool.json").write_text(canonical(pool_in))
    (in_dir / "events.json").write_text(canonical(events_in))
    (in_dir / "policy.json").write_text(canonical(policy_in))
    proc = subprocess.run(
        [str(BINARY_PATH), str(in_dir), str(out_dir)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    expected_names = {"pool_state.json", "dispatches.json",
                      "pool_diagnostics.json", "summary.json"}
    actual = {p.name for p in out_dir.iterdir()}
    assert actual == expected_names
    ps = json.loads((out_dir / "pool_state.json").read_text())
    assert ps["slots"][0]["occupant_id"] is None
    assert ps["slots"][1]["occupant_id"] == "r2"
    _validate(out_dir / "pool_state.json", SCHEMA_DIR / "pool_state.schema.json")
    _validate(out_dir / "dispatches.json", SCHEMA_DIR / "dispatches.schema.json")
    _validate(out_dir / "pool_diagnostics.json", SCHEMA_DIR / "pool_diagnostics.schema.json")
    _validate(out_dir / "summary.json", SCHEMA_DIR / "summary.schema.json")


# ---------------------------------------------------------------------------
# Malformed input rejection
# ---------------------------------------------------------------------------


def _make_inputs(pool, events, policy=None):
    work = Path("/tmp/pool_malformed")
    if work.exists():
        shutil.rmtree(work)
    in_dir = work / "in"
    out_dir = work / "out"
    in_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)
    if policy is None:
        policy = {
            "drop_on_queue_full": False,
            "max_queue_depth": 4,
            "track_dispatches": True,
        }
    (in_dir / "pool.json").write_text(canonical(pool))
    (in_dir / "events.json").write_text(canonical({"events": events}))
    (in_dir / "policy.json").write_text(canonical(policy))
    return in_dir, out_dir


_OK_POOL = {"name": "p", "initial_size": 2}
_OK_CO = {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5}


_MALFORMED_CASES = [
    ("pool_invalid_name",
     {"name": "bad name!", "initial_size": 2}, [_OK_CO], None),
    ("pool_size_zero",
     {"name": "p", "initial_size": 0}, [_OK_CO], None),
    ("pool_size_too_large",
     {"name": "p", "initial_size": 99999}, [_OK_CO], None),
    ("pool_extra_field",
     {"name": "p", "initial_size": 2, "x": 1}, [_OK_CO], None),
    ("pool_missing_size",
     {"name": "p"}, [_OK_CO], None),
    ("events_non_dense_seq",
     _OK_POOL, [{"seq": 1, "type": "tick"}], None),
    ("events_unknown_type",
     _OK_POOL, [{"seq": 0, "type": "foo"}], None),
    ("checkout_extra_field",
     _OK_POOL, [dict(_OK_CO, x=1)], None),
    ("checkout_missing_ttl",
     _OK_POOL,
     [{"seq": 0, "type": "checkout", "request_id": "r1"}], None),
    ("checkout_ttl_zero",
     _OK_POOL,
     [{"seq": 0, "type": "checkout", "request_id": "r1",
       "ttl_ticks": 0}], None),
    ("checkout_invalid_id",
     _OK_POOL,
     [{"seq": 0, "type": "checkout", "request_id": "bad id!",
       "ttl_ticks": 5}], None),
    ("checkout_reuse_active",
     _OK_POOL, [_OK_CO, dict(_OK_CO, seq=1)], None),
    ("checkin_extra_field",
     _OK_POOL,
     [{"seq": 0, "type": "checkin", "request_id": "r1", "x": 1}], None),
    ("tick_extra_field",
     _OK_POOL, [{"seq": 0, "type": "tick", "x": 1}], None),
    ("resize_extra_field",
     _OK_POOL,
     [{"seq": 0, "type": "pool_resize", "new_size": 3, "x": 1}], None),
    ("resize_size_zero",
     _OK_POOL,
     [{"seq": 0, "type": "pool_resize", "new_size": 0}], None),
    ("policy_missing_drop",
     _OK_POOL, [_OK_CO],
     {"max_queue_depth": 4, "track_dispatches": True}),
    ("policy_extra_field",
     _OK_POOL, [_OK_CO],
     {"drop_on_queue_full": False, "max_queue_depth": 4,
      "track_dispatches": True, "extra": 1}),
    ("policy_drop_string",
     _OK_POOL, [_OK_CO],
     {"drop_on_queue_full": "no", "max_queue_depth": 4,
      "track_dispatches": True}),
]


@pytest.mark.parametrize("name,pool,events,policy", _MALFORMED_CASES,
                         ids=[c[0] for c in _MALFORMED_CASES])
def test_malformed_input_exits_nonzero(name, pool, events, policy):
    in_dir, out_dir = _make_inputs(pool, events, policy)
    proc = subprocess.run(
        [str(BINARY_PATH), str(in_dir), str(out_dir)],
        capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode != 0, (
        f"malformed scenario {name!r} did not cause exit-non-zero; "
        f"stdout={proc.stdout!r} stderr={proc.stderr!r}"
    )


# ---------------------------------------------------------------------------
# Targeted scenarios
# ---------------------------------------------------------------------------


def _run_synthetic(name, pool, events, policy):
    work = Path(f"/tmp/pool_synth_{name}")
    if work.exists():
        shutil.rmtree(work)
    in_dir = work / "in"
    out_dir = work / "out"
    in_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)
    (in_dir / "pool.json").write_text(canonical(pool))
    (in_dir / "events.json").write_text(canonical({"events": events}))
    (in_dir / "policy.json").write_text(canonical(policy))
    proc = subprocess.run(
        [str(BINARY_PATH), str(in_dir), str(out_dir)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    return {
        "pool_state": json.loads((out_dir / "pool_state.json").read_text()),
        "dispatches": json.loads((out_dir / "dispatches.json").read_text()),
        "pool_diagnostics": json.loads(
            (out_dir / "pool_diagnostics.json").read_text()),
        "summary": json.loads((out_dir / "summary.json").read_text()),
    }


_DEFAULT_POLICY = {
    "drop_on_queue_full": False,
    "max_queue_depth": 3,
    "track_dispatches": True,
}


def test_basic_checkout_uses_smallest_idle():
    out = _run_synthetic("basic", _OK_POOL,
                         [_OK_CO,
                          dict(_OK_CO, seq=1, request_id="r2", ttl_ticks=5)],
                         _DEFAULT_POLICY)
    slots = out["pool_state"]["slots"]
    assert slots[0]["occupant_id"] == "r1"
    assert slots[1]["occupant_id"] == "r2"


def test_queue_when_full():
    pool = {"name": "p", "initial_size": 1}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
    ]
    out = _run_synthetic("queue", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["queue"][0]["request_id"] == "r2"
    assert any(d["code"] == "W_QUEUED" for d in
               out["pool_diagnostics"]["diagnostics"])


def test_drop_on_queue_full():
    pool = {"name": "p", "initial_size": 1}
    pol = dict(_DEFAULT_POLICY, max_queue_depth=1, drop_on_queue_full=True)
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "checkout", "request_id": "r3", "ttl_ticks": 5},
    ]
    out = _run_synthetic("drop", pool, events, pol)
    codes = [d["code"] for d in out["pool_diagnostics"]["diagnostics"]]
    assert "W_DROPPED_QUEUE_FULL" in codes
    assert "E_QUEUE_FULL" not in codes


def test_error_on_queue_full():
    pool = {"name": "p", "initial_size": 1}
    pol = dict(_DEFAULT_POLICY, max_queue_depth=1, drop_on_queue_full=False)
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "checkout", "request_id": "r3", "ttl_ticks": 5},
    ]
    out = _run_synthetic("err", pool, events, pol)
    codes = [d["code"] for d in out["pool_diagnostics"]["diagnostics"]]
    assert "E_QUEUE_FULL" in codes


def test_checkin_drains_fifo():
    pool = {"name": "p", "initial_size": 1}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "checkin", "request_id": "r1"},
    ]
    out = _run_synthetic("drain", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["slots"][0]["occupant_id"] == "r2"
    assert out["pool_state"]["queue"] == []


def test_checkin_queued_cancel():
    pool = {"name": "p", "initial_size": 1}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "checkin", "request_id": "r2"},
    ]
    out = _run_synthetic("cancel", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["queue"] == []
    assert any(d["code"] == "W_QUEUED_CANCEL" for d in
               out["pool_diagnostics"]["diagnostics"])


def test_checkin_unknown():
    out = _run_synthetic("unk", _OK_POOL,
                         [{"seq": 0, "type": "checkin", "request_id": "ghost"}],
                         _DEFAULT_POLICY)
    assert any(d["code"] == "W_UNKNOWN_REQ_CHECKIN" for d in
               out["pool_diagnostics"]["diagnostics"])


def test_ttl_reclaim_then_drain():
    pool = {"name": "p", "initial_size": 1}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 1},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "tick"},
    ]
    out = _run_synthetic("reclaim", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["slots"][0]["occupant_id"] == "r2"
    codes = [d["code"] for d in out["pool_diagnostics"]["diagnostics"]]
    assert "W_TTL_RECLAIMED" in codes
    assert out["summary"]["reclaimed_total"] == 1


def test_resize_grow_drains():
    pool = {"name": "p", "initial_size": 1}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "pool_resize", "new_size": 2},
    ]
    out = _run_synthetic("grow", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["current_size"] == 2
    assert out["pool_state"]["queue"] == []
    assert out["pool_state"]["slots"][1]["occupant_id"] == "r2"


def test_resize_shrink_partial():
    pool = {"name": "p", "initial_size": 2}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "checkout", "request_id": "r2", "ttl_ticks": 5},
        {"seq": 2, "type": "pool_resize", "new_size": 1},
    ]
    out = _run_synthetic("shrink", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["current_size"] == 2
    assert any(d["code"] == "W_RESIZE_PARTIAL" for d in
               out["pool_diagnostics"]["diagnostics"])


def test_resize_shrink_full_when_top_idle():
    pool = {"name": "p", "initial_size": 2}
    events = [
        {"seq": 0, "type": "checkout", "request_id": "r1", "ttl_ticks": 5},
        {"seq": 1, "type": "pool_resize", "new_size": 1},
    ]
    out = _run_synthetic("shrinkok", pool, events, _DEFAULT_POLICY)
    assert out["pool_state"]["current_size"] == 1


def test_resize_noop():
    pool = {"name": "p", "initial_size": 2}
    events = [{"seq": 0, "type": "pool_resize", "new_size": 2}]
    out = _run_synthetic("noop", pool, events, _DEFAULT_POLICY)
    assert any(d["code"] == "W_RESIZE_NOOP" for d in
               out["pool_diagnostics"]["diagnostics"])


def test_track_dispatches_off_yields_empty_log():
    pool = {"name": "p", "initial_size": 1}
    events = [{"seq": 0, "type": "checkout", "request_id": "r1",
               "ttl_ticks": 5}]
    pol = dict(_DEFAULT_POLICY, track_dispatches=False)
    out = _run_synthetic("track_off", pool, events, pol)
    assert out["dispatches"] == {"dispatches": []}
    assert out["summary"]["dispatches_total"] == 1


def test_empty_events_yields_null_max_seq():
    out = _run_synthetic("empty", _OK_POOL, [], _DEFAULT_POLICY)
    assert out["summary"]["max_seq"] is None
    assert out["summary"]["events_total"] == 0


# ---------------------------------------------------------------------------
# Randomized property-based equivalence to RefSim
# ---------------------------------------------------------------------------


def _gen_random_inputs(rng):
    pool = {"name": rng.choice(["primary", "alpha", "p1"]),
            "initial_size": rng.randint(1, 4)}
    n = rng.randint(20, 60)
    events = []
    seq = 0
    next_rid = 0
    active: list[str] = []
    for _ in range(n):
        roll = rng.random()
        if roll < 0.45:
            rid = f"r{next_rid:03d}"
            next_rid += 1
            ttl = rng.choice([1, 2, 3, 5, 8])
            events.append({"seq": seq, "type": "checkout",
                           "request_id": rid, "ttl_ticks": ttl})
            active.append(rid)
        elif roll < 0.65 and active:
            rid = rng.choice(active)
            active.remove(rid)
            events.append({"seq": seq, "type": "checkin", "request_id": rid})
        elif roll < 0.92:
            events.append({"seq": seq, "type": "tick"})
        else:
            ns = rng.randint(1, 6)
            events.append({"seq": seq, "type": "pool_resize",
                           "new_size": ns})
        seq += 1
    policy = {
        "drop_on_queue_full": rng.random() < 0.5,
        "max_queue_depth": rng.choice([1, 2, 3, 5]),
        "track_dispatches": rng.random() < 0.7,
    }
    return pool, events, policy


@pytest.mark.parametrize("trial", list(range(25)))
def test_property_random_scenarios_match_reference(trial):
    rng = random.Random(706_000 + trial)
    pool, events, policy = _gen_random_inputs(rng)
    expected = run_simulation(pool, events, policy)
    work = Path(f"/tmp/pool_property_{trial}")
    if work.exists():
        shutil.rmtree(work)
    in_dir = work / "in"
    out_dir = work / "out"
    in_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)
    (in_dir / "pool.json").write_text(canonical(pool))
    (in_dir / "events.json").write_text(canonical({"events": events}))
    (in_dir / "policy.json").write_text(canonical(policy))
    proc = subprocess.run(
        [str(BINARY_PATH), str(in_dir), str(out_dir)],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, f"trial {trial} failed: {proc.stderr}"
    for key, fname in [
        ("pool_state", "pool_state.json"),
        ("dispatches", "dispatches.json"),
        ("pool_diagnostics", "pool_diagnostics.json"),
        ("summary", "summary.json"),
    ]:
        produced = (out_dir / fname).read_text(encoding="utf-8")
        ref_text = canonical(expected[key])
        assert produced == ref_text, (
            f"trial {trial}: {fname} differs\n--- produced ---\n{produced}\n"
            f"--- expected ---\n{ref_text}"
        )
