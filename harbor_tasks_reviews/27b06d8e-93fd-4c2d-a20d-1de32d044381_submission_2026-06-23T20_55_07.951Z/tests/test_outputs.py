"""Tests for Kernel Bypass Overhead Reduction Quantifier."""
import json
import subprocess
from pathlib import Path

REPORT = Path("/app/output/bypass_report.json")


def load_report():
    """Load the JSON report."""
    return json.loads(REPORT.read_text())


# ── File existence ───────────────────────────────────────────────────────


def test_report_exists():
    """The bypass report JSON file must exist."""
    assert REPORT.exists(), "bypass_report.json must exist at /app/output/"


# ── Report structure ─────────────────────────────────────────────────────


def test_report_has_required_keys():
    """Report must contain all required top-level keys."""
    report = load_report()
    required = {"workloads", "summary"}
    assert required.issubset(report.keys()), (
        "Missing keys: " + str(required - set(report.keys()))
    )


def test_workload_entry_has_required_keys():
    """Each workload entry must contain all required fields."""
    report = load_report()
    required = {
        "id", "name", "bypass_mode", "kernel_overhead_ns",
        "bypass_overhead_ns", "reduction_ns", "reduction_percent",
        "diminishing_returns"
    }
    for w in report["workloads"]:
        assert required.issubset(w.keys()), (
            "Missing workload keys: " + str(required - set(w.keys()))
        )


def test_summary_has_required_keys():
    """Summary must contain all required metric keys."""
    report = load_report()
    required = {
        "total_workloads", "avg_reduction_percent", "max_reduction_percent",
        "total_cpu_saved_ns", "best_workload", "diminishing_count",
        "recommended_mode_per_workload"
    }
    assert required.issubset(report["summary"].keys()), (
        "Missing summary keys: " + str(required - set(report["summary"].keys()))
    )


# ── Kernel overhead correctness ──────────────────────────────────────────


def test_kernel_overhead_web_proxy():
    """Kernel overhead for web_proxy must include avg_syscall_cost: 50000*(1000+800+500)=115000000."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "web_proxy")
    assert w["kernel_overhead_ns"] == 115000000.0


def test_kernel_overhead_database_flush():
    """Kernel overhead for database_flush: 20000*(1000+800+1200)=60000000."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "database_flush")
    assert w["kernel_overhead_ns"] == 60000000.0


# ── Bypass overhead correctness ──────────────────────────────────────────


def test_bypass_overhead_dpdk_web_proxy():
    """DPDK bypass for web_proxy uses completion_rate: 48000*50=2400000."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "web_proxy")
    assert w["bypass_overhead_ns"] == 2400000.0


def test_bypass_overhead_io_uring_database_flush():
    """io_uring bypass for database_flush: (20000/16)*(1000+800+200*16)=6250000."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "database_flush")
    assert w["bypass_overhead_ns"] == 6250000.0


def test_bypass_overhead_io_uring_log_writer():
    """io_uring bypass for log_writer: (100000/32)*(1000+800+200*32)=25625000."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "log_writer")
    assert w["bypass_overhead_ns"] == 25625000.0


def test_bypass_overhead_kernel_mode():
    """Kernel mode bypass equals kernel overhead (no reduction): 38000000."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "file_server")
    assert w["bypass_overhead_ns"] == w["kernel_overhead_ns"]
    assert w["reduction_ns"] == 0.0


# ── Reduction correctness ────────────────────────────────────────────────


def test_reduction_positive():
    """Reduction must be positive (kernel - bypass) for bypass workloads."""
    report = load_report()
    for w in report["workloads"]:
        if w["bypass_mode"] != "kernel":
            assert w["reduction_ns"] > 0, (
                w["name"] + " should have positive reduction"
            )


def test_reduction_percent_web_proxy():
    """Reduction percent for web_proxy: (115000000-2400000)/115000000*100=97.913043."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "web_proxy")
    assert w["reduction_percent"] == 97.913043


def test_reduction_percent_database_flush():
    """Reduction percent for database_flush: (60000000-6250000)/60000000*100=89.583333."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "database_flush")
    assert w["reduction_percent"] == 89.583333


# ── Diminishing returns ──────────────────────────────────────────────────


def test_diminishing_dpdk_always_true():
    """DPDK workloads have diminishing=true (doubling batch doesn't help poll mode)."""
    report = load_report()
    for w in report["workloads"]:
        if w["bypass_mode"] == "dpdk":
            assert w["diminishing_returns"] is True, (
                w["name"] + " (dpdk) should have diminishing_returns=true"
            )


def test_diminishing_kernel_always_false():
    """Kernel mode workloads have diminishing=false."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "file_server")
    assert w["diminishing_returns"] is False


def test_diminishing_count():
    """Diminishing count must be 7 (all bypass workloads)."""
    report = load_report()
    assert report["summary"]["diminishing_count"] == 7


# ── Summary metrics ──────────────────────────────────────────────────────


def test_total_workloads():
    """Total workloads must be 8."""
    report = load_report()
    assert report["summary"]["total_workloads"] == 8


def test_avg_reduction_percent():
    """Average reduction percent must be sum/total_workloads = 80.885589."""
    report = load_report()
    assert report["summary"]["avg_reduction_percent"] == 80.885589


def test_max_reduction_percent():
    """Max reduction percent must be 97.913043 (web_proxy)."""
    report = load_report()
    assert report["summary"]["max_reduction_percent"] == 97.913043


def test_total_cpu_saved():
    """Total CPU saved must be sum of all reduction_ns = 1010043750.0."""
    report = load_report()
    assert report["summary"]["total_cpu_saved_ns"] == 1010043750.0


def test_best_workload():
    """Best workload must be web_proxy (highest reduction percent)."""
    report = load_report()
    assert report["summary"]["best_workload"] == "web_proxy"


def test_recommended_mode_per_workload():
    """Recommended mode map must contain all workloads with their bypass modes."""
    report = load_report()
    modes = report["summary"]["recommended_mode_per_workload"]
    assert modes["web_proxy"] == "dpdk"
    assert modes["database_flush"] == "io_uring"
    assert modes["file_server"] == "kernel"
    assert modes["packet_capture"] == "dpdk"


# ── Config authority ─────────────────────────────────────────────────────


def test_settings_not_overridden():
    """Settings.toml must be authoritative for configuration values."""
    report = load_report()
    w = next(x for x in report["workloads"] if x["name"] == "web_proxy")
    assert w["kernel_overhead_ns"] == 115000000.0, (
        "kernel_entry_cost must be 1000 (settings.toml authoritative)"
    )


# ── CLI behavior ─────────────────────────────────────────────────────────


def test_cli_no_args_nonzero():
    """CLI must exit non-zero when called with no arguments."""
    result = subprocess.run(
        ["/app/target/release/kernel-bypass-overhead"],
        capture_output=True
    )
    assert result.returncode != 0


# ── Determinism ──────────────────────────────────────────────────────────


def test_deterministic_output():
    """Output must be identical across repeated runs."""
    cmd = [
        "/app/target/release/kernel-bypass-overhead",
        "--input", "/app/data/io_profile.json",
        "--config", "/app/config",
        "--output", "/app/output/bypass_report.json",
    ]
    subprocess.run(cmd, capture_output=True)
    first = REPORT.read_text()
    subprocess.run(cmd, capture_output=True)
    second = REPORT.read_text()
    assert first == second, "Output must be deterministic"
