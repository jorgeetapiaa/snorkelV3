"""Outcome checks for sensitivity reporting and forward integrity."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

DRIVER = "/app/bin/phase-entry"
APP = Path("/app")
ALPHA_STORAGE = APP / "data/scenario_a/storage"
BETA_STORAGE = APP / "data/scenario_b/storage"
OUTPUT = APP / "output/sensitivity.json"

SCENARIO_ALPHA = {
    "scenario_id": "alpha",
    "dimension": 8,
    "dt": 0.25,
    "stage_count": 2,
    "phi": [0.05, 0.08, 0.11, 0.13, 0.17, 0.19, 0.23, 0.29],
    "initial_x": 1.0,
    "mask": {"ordered_slots": [0, 3, 5]},
    "controls_per_stage": [[0.4, 0.0, -0.2], [0.1, 0.05, 0.15]],
}

SCENARIO_BETA = {
    "scenario_id": "beta",
    "dimension": 8,
    "dt": 0.25,
    "stage_count": 2,
    "phi": [0.05, 0.08, 0.11, 0.13, 0.17, 0.19, 0.23, 0.29],
    "initial_x": 0.5,
    "mask": {"ordered_slots": [1, 4, 6]},
    "controls_per_stage": [[0.25, 0.0, 0.7], [-0.1, 0.2, 0.05]],
}


def _forward_state(profile: dict) -> float:
    x = float(profile["initial_x"])
    dt = float(profile["dt"])
    phi = profile["phi"]
    mask = profile["mask"]["ordered_slots"]
    for row in profile["controls_per_stage"]:
        inc = 0.0
        for slot, val in zip(mask, row, strict=True):
            inc += dt * float(phi[slot]) * float(val)
        x += inc
    return x


def _expected_gradient(profile: dict) -> list[float]:
    final_x = _forward_state(profile)
    lam = final_x
    dt = float(profile["dt"])
    phi = profile["phi"]
    dim = int(profile["dimension"])
    grad = [0.0] * dim
    for _ in range(int(profile["stage_count"])):
        for slot in profile["mask"]["ordered_slots"]:
            grad[slot] += lam * dt * float(phi[slot])
    return grad


def _run_emit(storage: Path, scenario: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            DRIVER,
            "emit-sensitivity",
            "--storage",
            str(storage),
            "--scenario",
            str(scenario),
            "--output",
            str(dest),
        ],
        check=True,
        text=True,
        capture_output=True,
    )


def _run_forward_scan(storage: Path) -> None:
    subprocess.run(
        [DRIVER, "forward-scan", "--storage", str(storage)],
        check=True,
        text=True,
        capture_output=True,
    )


def _run_replay_energy(profile_path: Path) -> float:
    proc = subprocess.run(
        [DRIVER, "replay-energy", "--scenario", str(profile_path)],
        check=True,
        text=True,
        capture_output=True,
    )
    return float(proc.stdout.strip())


def _assert_close_vec(left: list[float], right: list[float]) -> None:
    assert len(left) == len(right)
    for a, b in zip(left, right, strict=True):
        assert math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def _write_scenario(tmp: Path, data: dict) -> Path:
    path = tmp / f"{data['scenario_id']}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_alpha_storage_gradient_matches_closed_form(tmp_path: Path) -> None:
    """Scenario A report should match the analytical aggregate sensitivity."""
    scenario_path = _write_scenario(tmp_path, SCENARIO_ALPHA)
    dest = tmp_path / "alpha.json"
    _run_emit(ALPHA_STORAGE, scenario_path, dest)
    payload = json.loads(dest.read_text(encoding="utf-8"))
    expected = _expected_gradient(SCENARIO_ALPHA)
    _assert_close_vec(payload["gradient"], expected)
    assert payload["scenario_id"] == SCENARIO_ALPHA["scenario_id"]
    assert payload["dimension"] == SCENARIO_ALPHA["dimension"]
    assert math.isclose(
        float(payload["final_x"]),
        _forward_state(SCENARIO_ALPHA),
        rel_tol=1e-9,
        abs_tol=1e-9,
    )


def test_beta_storage_gradient_matches_closed_form(tmp_path: Path) -> None:
    """Scenario B guards against single-instance tuning."""
    scenario_path = _write_scenario(tmp_path, SCENARIO_BETA)
    dest = tmp_path / "beta.json"
    _run_emit(BETA_STORAGE, scenario_path, dest)
    payload = json.loads(dest.read_text(encoding="utf-8"))
    expected = _expected_gradient(SCENARIO_BETA)
    _assert_close_vec(payload["gradient"], expected)


def test_forward_integrity_scan_passes() -> None:
    """Bundled digest checks should stay green when the bundle is intact."""
    _run_forward_scan(ALPHA_STORAGE)
    _run_forward_scan(BETA_STORAGE)


def test_replay_energy_matches_hand_integration(tmp_path: Path) -> None:
    """Energy probe should stay aligned with the scenario math."""
    alpha_path = _write_scenario(tmp_path, SCENARIO_ALPHA)
    beta_path = _write_scenario(tmp_path, SCENARIO_BETA)
    assert math.isclose(
        _run_replay_energy(alpha_path),
        _forward_state(SCENARIO_ALPHA),
        rel_tol=1e-9,
        abs_tol=1e-9,
    )
    assert math.isclose(
        _run_replay_energy(beta_path),
        _forward_state(SCENARIO_BETA),
        rel_tol=1e-9,
        abs_tol=1e-9,
    )


def test_gradient_support_is_sparse(tmp_path: Path) -> None:
    """Inactive slots remain at zero while active mask slots carry mass."""
    scenario_path = _write_scenario(tmp_path, SCENARIO_ALPHA)
    dest = tmp_path / "alpha_sparse.json"
    _run_emit(ALPHA_STORAGE, scenario_path, dest)
    payload = json.loads(dest.read_text(encoding="utf-8"))
    grad = payload["gradient"]
    mask = set(SCENARIO_ALPHA["mask"]["ordered_slots"])
    for idx, value in enumerate(grad):
        if idx not in mask:
            assert math.isclose(value, 0.0, abs_tol=1e-12)


def test_stage_weight_alignment(tmp_path: Path) -> None:
    """Each active slot accumulates the same per-stage sensitivity weight."""
    scenario_path = _write_scenario(tmp_path, SCENARIO_ALPHA)
    dest = tmp_path / "alpha_tc.json"
    _run_emit(ALPHA_STORAGE, scenario_path, dest)
    payload = json.loads(dest.read_text(encoding="utf-8"))
    grad = payload["gradient"]
    lam = float(payload["final_x"])
    dt = float(SCENARIO_ALPHA["dt"])
    phi = SCENARIO_ALPHA["phi"]
    stages = int(SCENARIO_ALPHA["stage_count"])
    for slot in SCENARIO_ALPHA["mask"]["ordered_slots"]:
        expected_per_stage = lam * dt * float(phi[slot])
        assert math.isclose(grad[slot], stages * expected_per_stage, rel_tol=1e-9, abs_tol=1e-9)


def test_default_output_path_contract(tmp_path: Path) -> None:
    """Ensure the documented default output location is writable and valid JSON."""
    scenario_path = _write_scenario(tmp_path, SCENARIO_ALPHA)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    _run_emit(ALPHA_STORAGE, scenario_path, OUTPUT)
    loaded = json.loads(OUTPUT.read_text(encoding="utf-8"))
    assert {"scenario_id", "dimension", "final_x", "gradient"} <= set(loaded.keys())
