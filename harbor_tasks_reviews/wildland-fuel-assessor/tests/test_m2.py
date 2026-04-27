"""Tests for milestone 2: plot classification, fuel loads, and Rothermel fire behavior."""
import csv
import json
import math
import subprocess
from pathlib import Path

import pytest


PLOT_LOADS_CSV = Path("/app/output/plot_loads.csv")
FIRE_BEHAVIOR_CSV = Path("/app/output/fire_behavior.csv")
PLOTS_DIR = Path("/app/data/plots")
FUEL_MODELS_DIR = Path("/app/data/fuel_models")
WEATHER_DIR = Path("/app/data/weather")
SBT = "/usr/local/sbt/bin/sbt"

PLOT_LOADS_HEADER = [
    "plot_id", "fuel_model",
    "load_1hr", "load_10hr", "load_100hr", "load_1000hr",
    "load_live_herb", "load_live_woody",
]
FIRE_BEHAVIOR_HEADER = [
    "plot_id", "scenario", "fuel_model",
    "ros_ftmin", "flame_length_ft", "intensity_btu_ft_s",
]


def _plots():
    return sorted(
        (json.loads(p.read_text()) for p in PLOTS_DIR.glob("*.json")),
        key=lambda d: d["plot_id"],
    )


def _fuel_models():
    return {
        j["fuel_model_id"]: j
        for j in (json.loads(p.read_text()) for p in FUEL_MODELS_DIR.glob("*.json"))
    }


def _scenarios():
    return sorted(
        (json.loads(p.read_text()) for p in WEATHER_DIR.glob("*.json")),
        key=lambda d: d["scenario"],
    )


def _classify(p):
    if p["canopy_cover_pct"] >= 50 and (p["shrub_cover_pct"] >= 30 or p["grass_cover_pct"] >= 30):
        return "TU5"
    if p["canopy_cover_pct"] >= 50:
        return "TL3"
    if p["shrub_cover_pct"] >= 40 and p["shrub_height_m"] >= 2.0:
        return "SH5"
    if p["shrub_cover_pct"] >= 40:
        return "SH2"
    if p["grass_cover_pct"] >= 50 and p["grass_height_m"] >= 0.5:
        return "GR2"
    if p["grass_cover_pct"] >= 50:
        return "GR1"
    return "TL1"


def _plot_loads(p):
    return dict(
        load_1hr   = 0.02   * p["litter_depth_cm"] + 0.001 * p["cwd_1hr_count"],
        load_10hr  = 0.025  * p["cwd_10hr_count"],
        load_100hr = 0.15   * p["cwd_100hr_count"],
        load_1000hr= 1.2    * p["cwd_1000hr_count"],
        load_live_herb  = 0.0004 * p["grass_cover_pct"] * p["grass_height_m"],
        load_live_woody = 0.0015 * p["shrub_cover_pct"] * p["shrub_height_m"],
    )


def _rothermel(fm, scen):
    w0 = fm["load_1hr_ton_ac"] * 2000.0 / 43560.0
    if w0 <= 0.0:
        return 0.0, 0.0, 0.0
    sigma = fm["sav_1hr"]
    delta = fm["fuel_bed_depth_ft"]
    Mx    = fm["moisture_of_extinction_pct"] / 100.0
    h     = fm["heat_content_btu_lb"]
    S_T   = fm["total_mineral_pct"] / 100.0
    S_e   = fm["effective_mineral_pct"] / 100.0
    rho_p = fm["particle_density_lb_ft3"]
    Mf    = scen["fuel_moisture_1hr_pct"] / 100.0
    U     = scen["wind_speed_mph"] * 88.0
    if Mf >= Mx:
        return 0.0, 0.0, 0.0

    rho_b  = w0 / delta
    beta   = rho_b / rho_p
    beta_op = 3.348 * sigma ** -0.8189
    rel    = beta / beta_op

    A         = 133.0 * sigma ** -0.7913
    gamma_max = sigma ** 1.5 / (495.0 + 0.0594 * sigma ** 1.5)
    gamma     = gamma_max * rel ** A * math.exp(A * (1.0 - rel))

    wn   = w0 * (1.0 - S_T)
    rM   = min(Mf / Mx, 1.0)
    etaM = 1.0 - 2.59 * rM + 5.11 * rM ** 2 - 3.52 * rM ** 3
    etaS = 0.174 * S_e ** -0.19

    IR = gamma * wn * h * etaM * etaS
    xi = math.exp((0.792 + 0.681 * math.sqrt(sigma)) * (beta + 0.1)) / (192.0 + 0.2595 * sigma)

    C = 7.47 * math.exp(-0.133 * sigma ** 0.55)
    B = 0.02526 * sigma ** 0.54
    E = 0.715 * math.exp(-3.59e-4 * sigma)
    phiW = C * U ** B * rel ** -E

    eps = math.exp(-138.0 / sigma)
    Qig = 250.0 + 1116.0 * Mf
    R   = (IR * xi * (1.0 + phiW)) / (rho_b * eps * Qig)

    tR  = 384.0 / sigma
    IB  = IR * R * tR / 60.0
    FL  = 0.45 * IB ** 0.46
    return R, FL, IB


def _read_csv(path):
    with open(path, newline="") as f:
        return list(csv.reader(f))


@pytest.fixture(scope="module", autouse=True)
def _invoke_compute():
    """remove m2 outputs and exercise the compute subcommand of the FuelAssessorApp CLI"""
    for path in (PLOT_LOADS_CSV, FIRE_BEHAVIOR_CSV):
        path.unlink(missing_ok=True)
    result = subprocess.run(
        [SBT, "--batch", "run compute"],
        cwd="/app",
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        pytest.fail(
            f"FuelAssessorApp 'compute' subcommand failed (exit {result.returncode}). "
            f"stdout tail: {result.stdout[-400:]} stderr tail: {result.stderr[-400:]}"
        )


class TestMilestone2:
    """plot classification, fuel load computation, and rothermel fire behavior"""

    def test_plot_loads_header(self):
        """plot_loads.csv produced by the compute subcommand has the specified column order"""
        rows = _read_csv(PLOT_LOADS_CSV)
        assert rows, "plot_loads.csv is empty"
        assert rows[0] == PLOT_LOADS_HEADER, f"unexpected header: {rows[0]}"

    def test_plot_loads_row_count_and_order(self):
        """plot_loads.csv has one row per source plot, sorted by plot_id ascending"""
        rows = _read_csv(PLOT_LOADS_CSV)[1:]
        expected = [p["plot_id"] for p in _plots()]
        assert [r[0] for r in rows] == expected, "plot_loads rows not sorted by plot_id or missing rows"

    def test_plot_loads_values_match_formula(self):
        """each plot_loads row's numeric columns equal the specified coefficient formulas"""
        rows = {r[0]: r for r in _read_csv(PLOT_LOADS_CSV)[1:]}
        for p in _plots():
            r = rows[p["plot_id"]]
            loads = _plot_loads(p)
            assert r[1] == _classify(p), f"{p['plot_id']}: fuel_model {r[1]} != {_classify(p)}"
            vals = dict(
                load_1hr        = float(r[2]),
                load_10hr       = float(r[3]),
                load_100hr      = float(r[4]),
                load_1000hr     = float(r[5]),
                load_live_herb  = float(r[6]),
                load_live_woody = float(r[7]),
            )
            for k, expected in loads.items():
                assert abs(vals[k] - round(expected, 4)) < 1e-4, (
                    f"{p['plot_id']}.{k}: {vals[k]} vs expected {round(expected, 4)}"
                )

    def test_fire_behavior_header(self):
        """fire_behavior.csv header matches the specified column order"""
        rows = _read_csv(FIRE_BEHAVIOR_CSV)
        assert rows, "fire_behavior.csv is empty"
        assert rows[0] == FIRE_BEHAVIOR_HEADER, f"unexpected header: {rows[0]}"

    def test_fire_behavior_row_coverage_and_order(self):
        """fire_behavior.csv has every (plot, scenario) pair sorted by (plot_id, scenario)"""
        rows = _read_csv(FIRE_BEHAVIOR_CSV)[1:]
        plots = _plots()
        scenarios = _scenarios()
        expected_keys = [(p["plot_id"], s["scenario"]) for p in plots for s in scenarios]
        actual_keys = [(r[0], r[1]) for r in rows]
        assert actual_keys == expected_keys, "fire_behavior rows missing, duplicated, or misordered"

    def test_fire_behavior_numeric_values_match_rothermel(self):
        """rate of spread, flame length, and intensity agree with the documented Rothermel formulas"""
        fuel_models = _fuel_models()
        scenarios = {s["scenario"]: s for s in _scenarios()}
        rows = _read_csv(FIRE_BEHAVIOR_CSV)[1:]
        for r in rows:
            plot_id, scen_name, fm_id = r[0], r[1], r[2]
            src_plot = next(p for p in _plots() if p["plot_id"] == plot_id)
            assert _classify(src_plot) == fm_id, f"{plot_id}: fuel_model column {fm_id} disagrees with classification"
            fm = fuel_models[fm_id]
            scen = scenarios[scen_name]
            ros_e, fl_e, ib_e = _rothermel(fm, scen)
            ros_a, fl_a, ib_a = float(r[3]), float(r[4]), float(r[5])
            assert math.isclose(ros_a, round(ros_e, 4), abs_tol=1e-3), (
                f"{plot_id}/{scen_name}/{fm_id}: ros {ros_a} vs expected {round(ros_e, 4)}"
            )
            assert math.isclose(fl_a, round(fl_e, 4), abs_tol=1e-3), (
                f"{plot_id}/{scen_name}/{fm_id}: flame_length {fl_a} vs expected {round(fl_e, 4)}"
            )
            assert math.isclose(ib_a, round(ib_e, 4), abs_tol=1e-3), (
                f"{plot_id}/{scen_name}/{fm_id}: intensity {ib_a} vs expected {round(ib_e, 4)}"
            )
