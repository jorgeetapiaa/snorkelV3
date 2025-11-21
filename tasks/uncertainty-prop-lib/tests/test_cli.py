# tests/test_cli.py
import io
import json
import types
import sys
import numpy as np
from uncprop.cli import main as cli_main


module_name = "_tmp_model_mod"
mod = types.ModuleType(module_name)
A = np.array([[1.0, 2.0], [0.0, -1.0]])
b = np.array([0.0, 1.0])
mod.h = lambda x: A @ x + b
sys.modules[module_name] = mod


def run_cli(payload: dict) -> dict:
    buf_in = io.StringIO(json.dumps(payload))
    buf_out = io.StringIO()
    old_stdin, old_stdout = sys.stdin, sys.stdout
    try:
        sys.stdin, sys.stdout = buf_in, buf_out
        cli_main([])
    finally:
        sys.stdin, sys.stdout = old_stdin, old_stdout
        buf_out.seek(0)
        return json.loads(buf_out.read())


def test_cli_linearized_roundtrip():
    """
    Test CLI linearized roundtrip functionality.

    Verifies that the CLI correctly processes a linearized uncertainty propagation
    request with numpy backend. Validates that the output contains the expected
    mode, and that the mean, covariance, and Jacobian outputs have the correct
    dimensions (2 elements each).
    """
    payload = {
        "backend": "numpy",
        "mode": "linearized",
        "model": {"module": module_name, "callable": "h"},
        "x_mean": [0.0, 0.0],
        "x_cov": [[1.0, 0.3], [0.3, 2.0]],
    }
    out = run_cli(payload)
    assert out["backend"] == payload["backend"]
    assert out["mode"] == "linearized"
    assert len(out["y_mean"]) == 2
    assert len(out["y_cov"]) == 2
    assert len(out["jacobian"]) == 2


def test_cli_mc_outputs_shapes():
    """
    Test that the CLI with Monte Carlo mode produces outputs with correct shapes.
    
    Verifies that when running the CLI with Monte Carlo sampling:
    - The output mode is correctly set to "mc"
    - The output mean (y_mean) has length 2
    - The output covariance (y_cov) has length 2
    """
    payload = {
        "backend": "numpy",
        "mode": "mc",
        "model": {"module": module_name, "callable": "h"},
        "x_mean": [0.0, 0.0],
        "x_cov": [[1.0, 0.0], [0.0, 1.0]],
        "mc": {"samples": 5000, "seed": 11},
    }
    out = run_cli(payload)
    assert out["backend"] == payload["backend"]
    assert out["mode"] == "mc"
    assert len(out["y_mean"]) == 2
    assert len(out["y_cov"]) == 2


def test_cli_diagnostic_mode_combines_outputs():
    """
    Diagnostic mode should return both linearized and Monte Carlo summaries.
    """
    payload = {
        "backend": "numpy",
        "mode": "diagnostic",
        "model": {"module": module_name, "callable": "h"},
        "x_mean": [0.2, -0.1],
        "x_cov": [[1.0, 0.1], [0.1, 0.5]],
        "mc": {"samples": 2000, "seed": 2},
    }
    out = run_cli(payload)
    assert out["backend"] == payload["backend"]
    assert out["mode"] == "diagnostic"
    assert "linearized" in out and "mc" in out
    lin = out["linearized"]
    mc = out["mc"]
    assert len(lin["y_mean"]) == 2
    assert len(lin["jacobian"]) == 2
    assert mc["samples"] == payload["mc"]["samples"]
    assert "y_mean" in mc and len(mc["y_mean"]) == 2
