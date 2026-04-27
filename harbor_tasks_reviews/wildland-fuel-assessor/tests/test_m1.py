"""Tests for milestone 1: HDF5 packing of plot surveys and fuel model library."""
import json
import subprocess
from pathlib import Path

import h5py
import numpy as np
import pytest


PLOT_SURVEYS_H5 = Path("/app/output/plot_surveys.h5")
FUEL_MODELS_H5 = Path("/app/output/fuel_models.h5")
PLOTS_DIR = Path("/app/data/plots")
FUEL_MODELS_DIR = Path("/app/data/fuel_models")
SBT = "/usr/local/sbt/bin/sbt"

FLOAT_FIELDS = [
    "longitude", "latitude", "elevation_m", "slope_pct",
    "canopy_cover_pct", "canopy_height_m", "canopy_base_height_m",
    "shrub_cover_pct", "shrub_height_m", "grass_cover_pct", "grass_height_m",
    "litter_depth_cm", "duff_depth_cm",
]
INT_FIELDS = ["cwd_1hr_count", "cwd_10hr_count", "cwd_100hr_count", "cwd_1000hr_count"]
FBFM_IDS = [
    "GR1", "GR2", "GR3", "GR4", "SH1", "SH2", "SH5", "SH7",
    "TU1", "TU3", "TU5", "TL1", "TL3",
]
FBFM_ATTR_FIELDS = [
    "fuel_model_id", "fuel_bed_depth_ft", "moisture_of_extinction_pct",
    "load_1hr_ton_ac", "load_10hr_ton_ac", "load_100hr_ton_ac",
    "load_live_herbaceous_ton_ac", "load_live_woody_ton_ac",
    "sav_1hr", "sav_live_herbaceous", "sav_live_woody",
    "heat_content_btu_lb", "total_mineral_pct", "effective_mineral_pct",
    "particle_density_lb_ft3",
]


def _source_plots():
    return sorted(
        (json.loads(p.read_text()) for p in PLOTS_DIR.glob("*.json")),
        key=lambda d: d["plot_id"],
    )


def _source_fuel_models():
    return {
        j["fuel_model_id"]: j
        for j in (json.loads(p.read_text()) for p in FUEL_MODELS_DIR.glob("*.json"))
    }


@pytest.fixture(scope="module", autouse=True)
def _invoke_ingest():
    """remove m1 outputs and exercise the ingest subcommand of the FuelAssessorApp CLI"""
    for path in (PLOT_SURVEYS_H5, FUEL_MODELS_H5):
        path.unlink(missing_ok=True)
    result = subprocess.run(
        [SBT, "--batch", "run ingest"],
        cwd="/app",
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        pytest.fail(
            f"FuelAssessorApp 'ingest' subcommand failed (exit {result.returncode}). "
            f"stdout tail: {result.stdout[-400:]} stderr tail: {result.stderr[-400:]}"
        )


class TestMilestone1:
    """hdf5 packing of plot surveys and fuel model library"""

    def test_plot_surveys_file_exists(self):
        """plot_surveys.h5 is produced at the expected path by the ingest subcommand"""
        assert PLOT_SURVEYS_H5.exists(), f"{PLOT_SURVEYS_H5} does not exist"

    def test_plots_group_has_all_datasets(self):
        """/plots group holds plot_id plus every required numeric dataset"""
        with h5py.File(PLOT_SURVEYS_H5, "r") as f:
            assert "plots" in f, "missing /plots group"
            plots = f["plots"]
            expected = {"plot_id", *FLOAT_FIELDS, *INT_FIELDS}
            actual = set(plots.keys())
            missing = expected - actual
            assert not missing, f"missing datasets under /plots: {sorted(missing)}"

    def test_plot_ids_match_sources_and_are_sorted(self):
        """plot_id dataset contains every source plot, ascending by id"""
        expected_ids = [p["plot_id"] for p in _source_plots()]
        with h5py.File(PLOT_SURVEYS_H5, "r") as f:
            raw = f["plots/plot_id"][...]
        decoded = [v.decode("ascii") if isinstance(v, bytes) else str(v) for v in raw]
        assert decoded == expected_ids, "plot_id dataset differs from sorted source ids"

    def test_plot_numeric_dataset_types_and_values(self):
        """numeric plot fields are float64/int64 with values matching the source JSONs"""
        source = _source_plots()
        with h5py.File(PLOT_SURVEYS_H5, "r") as f:
            for field in FLOAT_FIELDS:
                data = f[f"plots/{field}"][...]
                assert data.dtype == np.float64, f"{field} must be float64, got {data.dtype}"
                assert len(data) == len(source), f"{field} length mismatch"
                expected = np.array([s[field] for s in source], dtype=np.float64)
                assert np.allclose(data, expected, atol=1e-9, rtol=0), f"{field} values diverge from source"
            for field in INT_FIELDS:
                data = f[f"plots/{field}"][...]
                assert data.dtype == np.int64, f"{field} must be int64, got {data.dtype}"
                expected = np.array([s[field] for s in source], dtype=np.int64)
                assert np.array_equal(data, expected), f"{field} values diverge from source"

    def test_fuel_models_file_and_subgroups(self):
        """fuel_models.h5 has a /fuel_models group with one subgroup per FBFM id"""
        assert FUEL_MODELS_H5.exists(), f"{FUEL_MODELS_H5} does not exist"
        with h5py.File(FUEL_MODELS_H5, "r") as f:
            assert "fuel_models" in f, "missing /fuel_models group"
            names = set(f["fuel_models"].keys())
            missing = set(FBFM_IDS) - names
            assert not missing, f"missing FBFM subgroups: {sorted(missing)}"

    def test_fuel_model_attributes_match_source_json(self):
        """each FBFM subgroup carries every source JSON field as a scalar attribute"""
        sources = _source_fuel_models()
        with h5py.File(FUEL_MODELS_H5, "r") as f:
            for fid in FBFM_IDS:
                grp = f[f"fuel_models/{fid}"]
                src = sources[fid]
                for key in FBFM_ATTR_FIELDS:
                    assert key in grp.attrs, f"{fid}: missing attribute {key}"
                    raw = grp.attrs[key]
                    val = raw.decode("ascii") if isinstance(raw, bytes) else raw
                    if isinstance(val, np.ndarray):
                        assert val.shape == (), f"{fid}.{key} must be scalar"
                        val = val.item()
                    if key == "fuel_model_id":
                        assert val == src[key], f"{fid}.{key}: {val!r} != {src[key]!r}"
                    else:
                        assert float(val) == float(src[key]), f"{fid}.{key}: {val} != {src[key]}"
