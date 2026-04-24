"""Verifier tests for semiconductor-fab-contamination-adjudicator."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

TASK_ROOT = Path(os.environ.get("FAB_TASK_ROOT", "/workspace"))
SCRIPT = TASK_ROOT / "semiconductor_fab_contamination_adjudicator.py"


def run_cli(args: List[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT)] + args,
        cwd=str(TASK_ROOT),
        capture_output=True,
        text=True,
    )


def rh(v: float, p: int) -> float:
    q = Decimal(1).scaleb(-p)
    return float(Decimal(repr(v)).quantize(q, rounding=ROUND_HALF_UP))


def default_policy() -> Dict[str, Any]:
    return {
        "format": 1,
        "max_sample_age_sec": 300,
        "chambers": ["CH-A", "CH-B"],
        "recipes": {
            "RCP-BASE": {"particle_multiplier": 1.0},
            "RCP-HOT": {"particle_multiplier": 1.8},
            "RCP-CLEAN": {"particle_multiplier": 0.6},
        },
        "products": {
            "N7-CPU": {
                "warn_ppc": 8.0,
                "hard_ppc": 14.0,
                "max_warn_events": 1,
                "allowed_unpaired_wafers": 0,
            },
            "AI-ASIC": {
                "warn_ppc": 5.0,
                "hard_ppc": 10.0,
                "max_warn_events": 0,
                "allowed_unpaired_wafers": 1,
            },
        },
    }


def write_policy(path: Path, policy: Dict[str, Any]) -> None:
    path.write_text(json.dumps(policy, sort_keys=True, separators=(",", ":")), encoding="utf-8")


def write_events(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.write_text("\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n", encoding="utf-8")


def lp(tmp: Path) -> Tuple[Path, Path, Path]:
    return tmp / "events.ndjson", tmp / "policy.json", tmp / "out.json"


def load_report(p: Path) -> Dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8"))


@pytest.fixture(scope="session", autouse=True)
def script_present():
    assert SCRIPT.is_file(), f"missing solver at {SCRIPT}"


def test_01_relative_path_error(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    write_events(ev, [])
    r = run_cli(["adjudicate", "--events", "x.ndjson", "--policy", str(pol), "--output", str(out)])
    assert r.returncode != 0
    assert r.stderr.startswith("ERROR:")


def test_02_malformed_ndjson_line(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    ev.write_text('{"kind":"lot_started","ts":1}\nnot-json\n', encoding="utf-8")
    r = run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)])
    assert r.returncode != 0
    assert "malformed" in r.stderr.lower()


def test_03_unknown_chamber_errors(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    write_events(ev, [{"kind": "particle_sample", "ts": 1, "chamber_id": "CH-Z", "ppc": 1.0}])
    r = run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)])
    assert r.returncode != 0
    assert "unknown chamber" in r.stderr.lower()


def test_04_duplicate_lot_started_errors(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "lot_started", "ts": 2, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
    ]
    write_events(ev, rows)
    r = run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)])
    assert r.returncode != 0
    assert "duplicate lot_started" in r.stderr.lower()


def test_05_top_level_shape_and_canonical(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 10, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 11, "chamber_id": "CH-A", "ppc": 2.0},
        {"kind": "wafer_processed", "ts": 12, "lot_id": "L1", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 13, "lot_id": "L1", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
        {"kind": "lot_finished", "ts": 20, "lot_id": "L1"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    raw = out.read_text(encoding="utf-8")
    assert raw.endswith("\n") and not raw.endswith("\n\n")
    obj = json.loads(raw)
    assert set(obj.keys()) == {"format", "report_digest", "lots", "chambers", "summary"}
    assert raw == json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def test_06_release_lot(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 2, "chamber_id": "CH-A", "ppc": 3.0},
        {"kind": "wafer_processed", "ts": 10, "lot_id": "L1", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 11, "lot_id": "L1", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["computed_disposition"] == "release"
    assert lot["warn_exposure_events"] == 0
    assert lot["hard_exposure_events"] == 0


def test_07_hard_exposure_scrap_precedence(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L2", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-HOT", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 2, "chamber_id": "CH-A", "ppc": 9.0},
        {"kind": "wafer_processed", "ts": 3, "lot_id": "L2", "chamber_id": "CH-A", "wafer_id": "W2", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 4, "lot_id": "L2", "chamber_id": "CH-A", "wafer_id": "W2", "stage": "post"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["hard_exposure_events"] == 1
    assert lot["computed_disposition"] == "scrap"
    assert lot["responsible_recipe"] == "RCP-HOT"


def test_08_warn_over_budget_review(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    p = default_policy()
    p["products"]["N7-CPU"]["max_warn_events"] = 0
    write_policy(pol, p)
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L3", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 1, "chamber_id": "CH-A", "ppc": 8.5},
        {"kind": "wafer_processed", "ts": 3, "lot_id": "L3", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 4, "lot_id": "L3", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["warn_exposure_events"] == 1
    assert lot["computed_disposition"] == "review"


def test_09_unknown_exposure_indeterminate(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 100, "lot_id": "L4", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 1, "chamber_id": "CH-A", "ppc": 1.0},
        {"kind": "wafer_processed", "ts": 500, "lot_id": "L4", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["unknown_exposure_events"] == 1
    assert lot["computed_disposition"] == "indeterminate"


def test_10_clean_window_forces_unknown(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L5", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 2, "chamber_id": "CH-A", "ppc": 1.0},
        {"kind": "chamber_clean_start", "ts": 10, "chamber_id": "CH-A"},
        {"kind": "wafer_processed", "ts": 11, "lot_id": "L5", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 12, "lot_id": "L5", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
        {"kind": "chamber_clean_end", "ts": 13, "chamber_id": "CH-A"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["unknown_exposure_events"] == 1


def test_11_dedup_keep_first_stage(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L6", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 2, "chamber_id": "CH-A", "ppc": 20.0},
        {"kind": "particle_sample", "ts": 5, "chamber_id": "CH-A", "ppc": 2.0},
        {"kind": "wafer_processed", "ts": 6, "lot_id": "L6", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 7, "lot_id": "L6", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
        {"kind": "wafer_processed", "ts": 8, "lot_id": "L6", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["hard_exposure_events"] == 0


def test_12_recipe_change_applies_by_time(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L7", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 2, "chamber_id": "CH-A", "ppc": 8.0},
        {"kind": "recipe_change", "ts": 9, "lot_id": "L7", "to_recipe": "RCP-HOT"},
        {"kind": "wafer_processed", "ts": 10, "lot_id": "L7", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 11, "lot_id": "L7", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    lot = load_report(out)["lots"][0]
    assert lot["hard_exposure_events"] == 1
    assert lot["responsible_recipe"] == "RCP-HOT"


def test_13_sorting_determinism(tmp_path: Path):
    ev, pol, out1 = lp(tmp_path)
    out2 = tmp_path / "out2.json"
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L9", "chamber_id": "CH-B", "product": "AI-ASIC", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "lot_started", "ts": 1, "lot_id": "L8", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out1)]).returncode == 0
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out2)]).returncode == 0
    assert out1.read_bytes() == out2.read_bytes()
    rep = load_report(out1)
    assert [x["lot_id"] for x in rep["lots"]] == ["L8", "L9"]


def test_14_digest_matches_payload(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    write_events(ev, [{"kind": "lot_started", "ts": 1, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"}])
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    rep = load_report(out)
    payload = {"lots": rep["lots"], "chambers": rep["chambers"], "summary": rep["summary"]}
    h = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    assert rep["report_digest"] == h


def test_15_summary_mismatch_rate(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-HOT", "claimed_disposition": "release"},
        {"kind": "particle_sample", "ts": 2, "chamber_id": "CH-A", "ppc": 20.0},
        {"kind": "wafer_processed", "ts": 3, "lot_id": "L1", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "pre"},
        {"kind": "wafer_processed", "ts": 4, "lot_id": "L1", "chamber_id": "CH-A", "wafer_id": "W1", "stage": "post"},
        {"kind": "lot_started", "ts": 1, "lot_id": "L2", "chamber_id": "CH-B", "product": "AI-ASIC", "initial_recipe": "RCP-BASE", "claimed_disposition": "review"},
    ]
    write_events(ev, rows)
    assert run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)]).returncode == 0
    sm = load_report(out)["summary"]
    assert sm["total_lots"] == 2
    assert sm["claim_mismatch_rate"] == rh(1 / 2, 4)


def test_16_invalid_timestamp_errors_single_stderr_line(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": "12x", "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
    ]
    write_events(ev, rows)
    r = run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)])
    assert r.returncode != 0
    assert r.stderr.startswith("ERROR:")
    assert "invalid timestamp" in r.stderr.lower()
    assert r.stderr.count("\n") == 1


def test_17_impossible_event_state_chamber_mismatch(tmp_path: Path):
    ev, pol, out = lp(tmp_path)
    write_policy(pol, default_policy())
    rows = [
        {"kind": "lot_started", "ts": 1, "lot_id": "L1", "chamber_id": "CH-A", "product": "N7-CPU", "initial_recipe": "RCP-BASE", "claimed_disposition": "release"},
        {"kind": "wafer_processed", "ts": 2, "lot_id": "L1", "chamber_id": "CH-B", "wafer_id": "W1", "stage": "pre"},
    ]
    write_events(ev, rows)
    r = run_cli(["adjudicate", "--events", str(ev), "--policy", str(pol), "--output", str(out)])
    assert r.returncode != 0
    assert r.stderr.startswith("ERROR:")
    assert "chamber mismatch" in r.stderr.lower()
