from __future__ import annotations

import json
import subprocess
from pathlib import Path

from protected_integrity import assert_protected_integrity
from reference_xlsxfc import (
    assert_formula_recalc_audit,
    assert_cache_stale_audit,
    assert_workbook_ingest_report,
    recompute_formula_recalc_rss,
    assert_recalc_manifest_bundle,
)

APP_ROOT = Path("/app")
VERIFIER_ROOT = Path("/tests/verifier_fixtures")
TRACE = APP_ROOT / "fixtures/workbook_shards/workbook_lane_alpha.csv"
MANIFEST = APP_ROOT / "fixtures/manifests/workbook_lane_alpha.json"
PHENYL_TRACE = APP_ROOT / "fixtures/workbook_shards/workbook_lane_beta.csv"
PHENYL_MANIFEST = APP_ROOT / "fixtures/manifests/workbook_lane_beta.json"
PHENYL_VELOCITY = APP_ROOT / "fixtures/dependency_series/workbook_lane_beta_velocity.csv"
DELTA_TRACE = APP_ROOT / "fixtures/workbook_shards/workbook_lane_gamma.csv"
DELTA_MANIFEST = APP_ROOT / "fixtures/manifests/workbook_lane_gamma.json"
DELTA_VELOCITY = APP_ROOT / "fixtures/dependency_series/workbook_lane_gamma_velocity.csv"
CONFIG = APP_ROOT / "fixtures/config/workbook_lane_alpha_config.json"
PHENYL_CONFIG = APP_ROOT / "fixtures/config/workbook_lane_beta_config.json"
DELTA_CONFIG = APP_ROOT / "fixtures/config/workbook_lane_gamma_config.json"
VELOCITY = APP_ROOT / "fixtures/dependency_series/workbook_lane_alpha_velocity.csv"
RESEED_NOTEBOOK = VERIFIER_ROOT / "docs/hidden_notebook.md"
RESEED_TRACE = VERIFIER_ROOT / "workbook_shards/workbook_lane_reseed_47.csv"
RESEED_MANIFEST = VERIFIER_ROOT / "manifests/workbook_lane_reseed_47.json"
RESEED_CONFIG = VERIFIER_ROOT / "config/workbook_lane_reseed_47_config.json"
RESEED_VELOCITY = VERIFIER_ROOT / "dependency_series/workbook_lane_reseed_47_velocity.csv"
BATCH_MANIFEST = APP_ROOT / "fixtures/batch/excel-xlsx_campaign_batch.json"
FIXTURES_ROOT = APP_ROOT / "fixtures"
NOTEBOOK = APP_ROOT / "fixtures/docs/schema_evolution_guide.md"
INTEGRATION = APP_ROOT / "scripts/run_integration_tests.sh"
JAR = str(APP_ROOT / "java/build/libs/excel-xlsx-formula-cache-1.0.0.jar")


def _run(cmd: str, out_dir: Path, *, trace: Path = TRACE, manifest: Path = MANIFEST,
         config: Path = CONFIG, notebook: Path | None = None, velocity: Path = VELOCITY,
         library_path: str = "/app/native") -> subprocess.CompletedProcess[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    nb = notebook or NOTEBOOK
    if cmd == "export-recalc-manifest":
        return subprocess.run(
            [
                "java", f"-Djava.library.path={library_path}", "-jar", JAR, cmd,
                "--batch-manifest", str(BATCH_MANIFEST),
                "--rulebook", str(nb),
                "--fixtures-root", str(FIXTURES_ROOT),
                "--out", str(out_dir),
            ],
            capture_output=True, text=True, timeout=300, check=False,
        )
    if cmd == "recalc-formula-chain":
        return subprocess.run(
            [
                "java", f"-Djava.library.path={library_path}", "-jar", JAR, cmd,
                "--dependency-series", str(velocity),
                "--manifest", str(manifest),
                "--rulebook", str(nb),
                "--config", str(config),
                "--out", str(out_dir),
            ],
            capture_output=True, text=True, timeout=300, check=False,
        )
    return subprocess.run(
        [
            "java", f"-Djava.library.path={library_path}", "-jar", JAR, cmd,
            "--workbook-shard", str(trace),
            "--manifest", str(manifest),
            "--rulebook", str(nb),
            "--config", str(config),
            "--out", str(out_dir),
        ],
        capture_output=True, text=True, timeout=300, check=False,
    )


class TestSegmentIngest:
    """Req R-M1: segment ingest and shared string codec handling."""

    def test_protected_artifacts_integrity(self):
        """Req R-M1-05: protected fixtures and integration script must remain unchanged."""
        assert_protected_integrity()

    def test_app_fixtures_omit_reseed_lane(self):
        """Req L4-RESEED: generalization workbook shard must not ship under /app/fixtures."""
        assert not (FIXTURES_ROOT / "workbook_shards/workbook_lane_reseed_47.csv").exists()

    def test_schema_evolution_guide_present(self):
        """Req corpus: primary schema evolution guide must be present and non-trivial."""
        assert len(NOTEBOOK.read_text(encoding="utf-8")) >= 400_000

    def test_ingest_success_and_artifacts(self, tmp_path: Path):
        """Req R-M1-01: ingest-xlsx-workbook prints XLSXFC_INGEST_OK and writes workbook_ingest_report.json."""
        out = tmp_path / "out"
        result = _run("ingest-xlsx-workbook", out)
        assert result.returncode == 0, result.stderr + result.stdout
        assert "XLSXFC_INGEST_OK" in result.stdout
        data = json.loads((out / "workbook_ingest_report.json").read_text(encoding="utf-8"))
        assert "recalc_window" in data
        assert "persistence_slot" in data

    def test_manifest_order_and_persistence_slot(self, tmp_path: Path):
        """Req R-M1-02: shared_string_manifest order and persistence_slot must match segment codec rules."""
        out = tmp_path / "order"
        assert _run("ingest-xlsx-workbook", out).returncode == 0
        data = json.loads((out / "workbook_ingest_report.json").read_text(encoding="utf-8"))
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        exp_order = [p["shared_string_index"] for p in manifest["shared_string_manifest"]]
        assert [p["shared_string_index"] for p in data["shared_string_manifest"]] == exp_order
        from xlsxfc_oracle import persistence_slot, load_workbook_shards
        pts = load_workbook_shards(TRACE)
        exp_slot = persistence_slot(manifest["workbook_lane_id"], len(pts), pts[0][0] if pts else 0.0)
        assert data["persistence_slot"] == exp_slot

    def test_segment_parse_oracle(self, tmp_path: Path):
        """Req R-M1-02: segment parse report must match reference oracle on primary lane."""
        out = tmp_path / "integ"
        assert _run("ingest-xlsx-workbook", out).returncode == 0
        data = json.loads((out / "workbook_ingest_report.json").read_text(encoding="utf-8"))
        assert_workbook_ingest_report(data, TRACE, MANIFEST, CONFIG, NOTEBOOK)

    def test_beta_segment_ingest_generalization(self, tmp_path: Path):
        """Req R-M1-04: segment ingest generalizes to workbook_lane_beta with last-match overrides."""
        out = tmp_path / "beta"
        assert _run("ingest-xlsx-workbook", out, trace=PHENYL_TRACE, manifest=PHENYL_MANIFEST, config=PHENYL_CONFIG).returncode == 0
        data = json.loads((out / "workbook_ingest_report.json").read_text(encoding="utf-8"))
        assert_workbook_ingest_report(data, PHENYL_TRACE, PHENYL_MANIFEST, PHENYL_CONFIG, NOTEBOOK)

    def test_gamma_recalc_window(self, tmp_path: Path):
        """Req R-M1-04: workbook_lane_gamma recalc_window must honor guide appendix override."""
        out = tmp_path / "gamma"
        assert _run("ingest-xlsx-workbook", out, trace=DELTA_TRACE, manifest=DELTA_MANIFEST, config=DELTA_CONFIG).returncode == 0
        data = json.loads((out / "workbook_ingest_report.json").read_text(encoding="utf-8"))
        assert_workbook_ingest_report(data, DELTA_TRACE, DELTA_MANIFEST, DELTA_CONFIG, NOTEBOOK)
        assert abs(float(data["recalc_window"]) - 16000.0) < 1e-6

    def test_ingest_not_empty_stub(self, tmp_path: Path):
        """Req anti-stub: segment parse export must contain real shared_string_manifest rows."""
        out = tmp_path / "stub"
        assert _run("ingest-xlsx-workbook", out).returncode == 0
        data = json.loads((out / "workbook_ingest_report.json").read_text(encoding="utf-8"))
        assert data.get("shared_string_manifest")
        assert float(data["total_formula_cells"]) > 0.0


class TestAckCorrelation:
    """Req R-M2: formula chain recalc and scoring coefficient policy."""

    def test_correlation_oracle(self, tmp_path: Path):
        """Req R-M2-01: recalc-formula-chain prints XLSXFC_RECALC_OK with recalc_pass true."""
        out = tmp_path / "sweep"
        result = _run("recalc-formula-chain", out)
        assert result.returncode == 0, result.stderr + result.stdout
        assert "XLSXFC_RECALC_OK" in result.stdout
        data = json.loads((out / "formula_recalc_audit.json").read_text(encoding="utf-8"))
        assert data["recalc_pass"] is True
        assert_formula_recalc_audit(data, VELOCITY, MANIFEST, CONFIG, NOTEBOOK)

    def test_rss_matches_reported_coefficients(self, tmp_path: Path):
        """Req R-M2-03: residual sum of squares must match recomputed coefficients within tolerance."""
        out = tmp_path / "rss"
        assert _run("recalc-formula-chain", out).returncode == 0
        data = json.loads((out / "formula_recalc_audit.json").read_text(encoding="utf-8"))
        rss = recompute_formula_recalc_rss(data, VELOCITY, MANIFEST, NOTEBOOK)
        assert abs(rss - float(data["residual_sum_squares"])) <= float(json.loads(CONFIG.read_text())["recalc_tolerance"])

    def test_beta_correlation_generalization(self, tmp_path: Path):
        """Req R-M2-04: ack correlation generalizes to workbook_lane_beta."""
        out = tmp_path / "beta"
        result = _run("recalc-formula-chain", out, velocity=PHENYL_VELOCITY, manifest=PHENYL_MANIFEST, config=PHENYL_CONFIG)
        assert result.returncode == 0, result.stderr + result.stdout
        data = json.loads((out / "formula_recalc_audit.json").read_text(encoding="utf-8"))
        assert data["recalc_pass"] is True
        assert_formula_recalc_audit(data, PHENYL_VELOCITY, PHENYL_MANIFEST, PHENYL_CONFIG, NOTEBOOK)

    def test_gamma_correlation_generalization(self, tmp_path: Path):
        """Req R-M2-04: ack correlation generalizes to workbook_lane_gamma."""
        out = tmp_path / "gamma"
        result = _run("recalc-formula-chain", out, velocity=DELTA_VELOCITY, manifest=DELTA_MANIFEST, config=DELTA_CONFIG)
        assert result.returncode == 0, result.stderr + result.stdout
        data = json.loads((out / "formula_recalc_audit.json").read_text(encoding="utf-8"))
        assert data["recalc_pass"] is True
        assert_formula_recalc_audit(data, DELTA_VELOCITY, DELTA_MANIFEST, DELTA_CONFIG, NOTEBOOK)

    def test_reseed_lane_correlation(self, tmp_path: Path):
        """Req L4-RESEED: unseen workbook lane must pass with a separately supplied schema evolution guide."""
        out = tmp_path / "reseed"
        result = _run(
            "recalc-formula-chain", out,
            velocity=RESEED_VELOCITY,
            manifest=RESEED_MANIFEST,
            config=RESEED_CONFIG,
            notebook=RESEED_NOTEBOOK,
        )
        assert result.returncode == 0, result.stderr + result.stdout
        data = json.loads((out / "formula_recalc_audit.json").read_text(encoding="utf-8"))
        assert data["recalc_pass"] is True
        assert_formula_recalc_audit(data, RESEED_VELOCITY, RESEED_MANIFEST, RESEED_CONFIG, RESEED_NOTEBOOK)

    def test_correlation_not_empty_stub(self, tmp_path: Path):
        """Req anti-stub: ack correlation audit must contain full coefficient set."""
        out = tmp_path / "stub"
        assert _run("recalc-formula-chain", out).returncode == 0
        data = json.loads((out / "formula_recalc_audit.json").read_text(encoding="utf-8"))
        assert data.keys() >= {"workbook_lane_id", "recalc_intercept", "recalc_slope", "recalc_curvature", "residual_sum_squares", "recalc_pass"}


class TestOrphanQueueReconciliation:
    """Req R-M3: formula cache stale audit, recalc manifest export, and integration."""

    def test_orphan_queue_audit_oracle(self, tmp_path: Path):
        """Req R-M3-01: audit-formula-cache prints XLSXFC_CACHE_OK with cache_pass true."""
        out = tmp_path / "audit"
        result = _run("audit-formula-cache", out)
        assert result.returncode == 0, result.stderr + result.stdout
        assert "XLSXFC_CACHE_OK" in result.stdout
        data = json.loads((out / "cache_stale_audit.json").read_text(encoding="utf-8"))
        assert_cache_stale_audit(data, TRACE, MANIFEST, CONFIG, NOTEBOOK)

    def test_gamma_orphan_queue_audit(self, tmp_path: Path):
        """Req R-M3-01: formula cache stale audit generalizes to workbook_lane_gamma."""
        out = tmp_path / "gamma_audit"
        assert _run("audit-formula-cache", out, trace=DELTA_TRACE, manifest=DELTA_MANIFEST, config=DELTA_CONFIG).returncode == 0
        data = json.loads((out / "cache_stale_audit.json").read_text(encoding="utf-8"))
        assert_cache_stale_audit(data, DELTA_TRACE, DELTA_MANIFEST, DELTA_CONFIG, NOTEBOOK)
        assert abs(float(data["recalc_window"]) - 16000.0) < 1e-6

    def test_recalc_manifest_bundle(self, tmp_path: Path):
        """Req R-M3-03: export-recalc-manifest rolls up RSS, pass flags, mean_rss, worst_rss, and Layer B for all lanes."""
        out = tmp_path / "recon"
        result = _run("export-recalc-manifest", out)
        assert result.returncode == 0, result.stderr + result.stdout
        assert "XLSXFC_MANIFEST_OK" in result.stdout
        summary = json.loads((out / "recalc_manifest_bundle.json").read_text(encoding="utf-8"))
        assert_recalc_manifest_bundle(summary, BATCH_MANIFEST, FIXTURES_ROOT, NOTEBOOK)

    def test_recalc_manifest_layer_b_cross_artifact(self, tmp_path: Path):
        """Req R-L2-CROSS: dependency_chain_digest in cache audit aligns with manifest export policy."""
        ingest_out = tmp_path / "ingest"
        cache_out = tmp_path / "cache"
        manifest_out = tmp_path / "manifest"
        assert _run("ingest-xlsx-workbook", ingest_out).returncode == 0
        assert _run("audit-formula-cache", cache_out).returncode == 0
        assert _run("export-recalc-manifest", manifest_out).returncode == 0
        cache = json.loads((cache_out / "cache_stale_audit.json").read_text(encoding="utf-8"))
        bundle = json.loads((manifest_out / "recalc_manifest_bundle.json").read_text(encoding="utf-8"))
        alpha = next(e for e in bundle["entries"] if e["workbook_lane_id"] == "workbook_lane_alpha")
        assert cache.get("dependency_chain_digest")
        assert alpha.get("dependency_dag")
        assert alpha.get("cell_values")

    def test_orphan_queue_not_empty(self, tmp_path: Path):
        """Req anti-stub: formula cache stale audit must contain real manifest and residual shard rows."""
        out = tmp_path / "stub"
        assert _run("audit-formula-cache", out).returncode == 0
        data = json.loads((out / "cache_stale_audit.json").read_text(encoding="utf-8"))
        assert data.get("shared_string_manifest")
        assert data.get("cache_pass") is True
        assert data.get("residual_workbook_shards")

    def test_integration_harness(self):
        """Req L5-INTEG: full integration script must pass across all four CLI entry points."""
        result = subprocess.run(
            ["bash", str(INTEGRATION)],
            capture_output=True, text=True, timeout=300, check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "All integration tests passed." in result.stdout
        assert not (APP_ROOT / "scripts/xlsxfc_oracle.py").exists()
