"""Milestone 1 verification: ghost_report.json contents."""

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

_APP = Path("/app")
_DATA = _APP / "data"
REPORT_PATH = _APP / "ghost_report.json"
LOG_PATH = _DATA / "logs" / "simulation.csv"
SPEC_PATH = _DATA / "entity_spec.md"
REQUIRED_KEYS = {
    "new_entity_id",
    "ghost_source_id",
    "frame",
    "component",
    "ghost_value",
}


def _parse_defaults():
    """Read entity_spec.md and derive {entity_type: {component: default_value}}.
    Each line under a type heading looks like '  - name : value at spawn'."""
    out = {}
    current = None
    line_pat = re.compile(r"^\s*-\s*([A-Za-z_]+)\s*:\s*([0-9.+-]+)")
    head_pat = re.compile(r"^\s*([A-Za-z]+)\s*\(`([a-z]+)`\)")
    for raw in SPEC_PATH.read_text().splitlines():
        m = head_pat.match(raw)
        if m:
            current = m.group(2)
            out[current] = {}
            continue
        if current is None:
            continue
        m = line_pat.match(raw)
        if m:
            out[current][m.group(1)] = float(m.group(2))
    return out


DEFAULTS = _parse_defaults()


def _expected_ghosts():
    data = defaultdict(lambda: defaultdict(dict))
    etypes = {}
    with LOG_PATH.open() as f:
        for row in csv.DictReader(f):
            eid = int(row["entity_id"])
            frame = int(row["frame"])
            data[eid][frame][row["component_name"]] = float(row["component_value"])
            etypes[eid] = row["entity_type"]
    spawn = {eid: min(frames.keys()) for eid, frames in data.items()}
    last = {eid: max(frames.keys()) for eid, frames in data.items()}
    expected = []
    for eid in sorted(data.keys()):
        et = etypes[eid]
        sf = spawn[eid]
        spawn_vals = data[eid][sf]
        defaults = DEFAULTS[et]
        anomalies = {
            c: v for c, v in spawn_vals.items() if abs(v - defaults[c]) > 0.001
        }
        if not anomalies:
            continue
        candidates = []
        for cand_eid, cand_last in last.items():
            if cand_eid == eid or etypes[cand_eid] != et or cand_last >= sf:
                continue
            cand_final = data[cand_eid][cand_last]
            match = sum(
                1
                for c, v in anomalies.items()
                if c in cand_final and abs(cand_final[c] - v) < 0.001
            )
            if match > 0:
                candidates.append((match, cand_last, cand_eid))
        if not candidates:
            continue
        candidates.sort(key=lambda x: (-x[0], -x[1]))
        src = candidates[0][2]
        src_last = data[src][last[src]]
        for c, v in anomalies.items():
            if c not in src_last or abs(src_last[c] - v) > 0.001:
                continue
            expected.append((eid, src, sf, c, round(v, 3)))
    return set(expected)


def _load_report():
    assert REPORT_PATH.exists(), f"{REPORT_PATH} not found"
    return json.loads(REPORT_PATH.read_text())


def _to_key(entry):
    return (
        int(entry["new_entity_id"]),
        int(entry["ghost_source_id"]),
        int(entry["frame"]),
        str(entry["component"]),
        round(float(entry["ghost_value"]), 3),
    )


class TestMilestone1:
    """Milestone 1: identify ghost reads in the simulation log."""

    def test_report_exists_and_is_list(self) -> None:
        """ghost_report.json exists and is a non-empty JSON array."""
        report = _load_report()
        assert isinstance(report, list), "ghost_report.json must be a JSON array"
        assert len(report) > 0, "ghost_report.json is empty"

    def test_entries_have_required_schema(self) -> None:
        """Every entry has the five required keys with the right types."""
        report = _load_report()
        for i, entry in enumerate(report):
            assert isinstance(entry, dict), f"entry {i} is not an object"
            missing = REQUIRED_KEYS - set(entry.keys())
            assert not missing, f"entry {i} missing keys {missing}"
            assert isinstance(entry["new_entity_id"], int), (
                f"entry {i} new_entity_id not int"
            )
            assert isinstance(entry["ghost_source_id"], int), (
                f"entry {i} ghost_source_id not int"
            )
            assert isinstance(entry["frame"], int), f"entry {i} frame not int"
            assert isinstance(entry["component"], str), f"entry {i} component not str"
            assert isinstance(entry["ghost_value"], (int, float)), (
                f"entry {i} ghost_value not numeric"
            )

    def test_components_are_in_known_schema(self) -> None:
        """Every reported component is one of the known component names."""
        report = _load_report()
        all_comps = {c for d in DEFAULTS.values() for c in d}
        for entry in report:
            assert entry["component"] in all_comps, (
                f"unknown component '{entry['component']}'"
            )

    def test_no_ghost_value_matches_default(self) -> None:
        """A ghost reading must differ from the spawn default for that type."""
        report = _load_report()
        log_etypes = {}
        with LOG_PATH.open() as f:
            for row in csv.DictReader(f):
                log_etypes[int(row["entity_id"])] = row["entity_type"]
        for entry in report:
            et = log_etypes.get(int(entry["new_entity_id"]))
            assert et is not None, f"unknown entity {entry['new_entity_id']}"
            d = DEFAULTS[et][entry["component"]]
            assert abs(float(entry["ghost_value"]) - d) > 0.001, (
                f"reported ghost_value {entry['ghost_value']} equals default for "
                f"{et}.{entry['component']}"
            )

    def test_ghosts_are_subset_of_expected(self) -> None:
        """No false positives: every reported entry matches a real ghost event."""
        report = _load_report()
        expected = _expected_ghosts()
        reported = {_to_key(e) for e in report}
        extras = reported - expected
        assert not extras, (
            f"{len(extras)} reported ghost entries are not in the "
            f"expected set; first few: {list(extras)[:3]}"
        )

    def test_ghosts_cover_expected_set(self) -> None:
        """Every expected ghost event from the log is present in the report."""
        report = _load_report()
        expected = _expected_ghosts()
        reported = {_to_key(e) for e in report}
        missing = expected - reported
        assert not missing, (
            f"{len(missing)} expected ghost entries missing from the "
            f"report; first few: {list(missing)[:3]}"
        )

    def test_ghost_source_predates_new_entity(self) -> None:
        """A ghost's source entity must have left the log before the new entity arrived."""
        report = _load_report()
        first_seen = {}
        last_seen = {}
        with LOG_PATH.open() as f:
            for row in csv.DictReader(f):
                eid = int(row["entity_id"])
                fr = int(row["frame"])
                if eid not in first_seen or fr < first_seen[eid]:
                    first_seen[eid] = fr
                if eid not in last_seen or fr > last_seen[eid]:
                    last_seen[eid] = fr
        for entry in report:
            new = int(entry["new_entity_id"])
            src = int(entry["ghost_source_id"])
            assert src in last_seen, f"ghost_source_id {src} unknown"
            assert new in first_seen, f"new_entity_id {new} unknown"
            assert last_seen[src] < first_seen[new], (
                f"ghost_source_id {src} (last frame {last_seen[src]}) does "
                f"not predate new_entity_id {new} (first frame {first_seen[new]})"
            )
