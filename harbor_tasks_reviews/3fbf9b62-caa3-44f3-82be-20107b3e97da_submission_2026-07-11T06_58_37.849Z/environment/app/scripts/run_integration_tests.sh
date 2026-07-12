#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
bash "$ROOT_DIR/cpp/build_cpp.sh"
bash "$ROOT_DIR/java/compile.sh"
JAR="$ROOT_DIR/java/build/libs/excel-xlsx-formula-cache-1.0.0.jar"
JAVA=(java -Djava.library.path="$ROOT_DIR/native" -jar "$JAR")
NOTEBOOK="$ROOT_DIR/fixtures/docs/schema_evolution_guide.md"
BASE="$ROOT_DIR/tmp/integration_harness"
rm -rf "$BASE" && mkdir -p "$BASE"

C18_OUT="$BASE/c18_integrate"
mkdir -p "$C18_OUT"
"${JAVA[@]}" ingest-xlsx-workbook \
  --workbook-shard "$ROOT_DIR/fixtures/workbook_shards/workbook_lane_alpha.csv" \
  --manifest "$ROOT_DIR/fixtures/manifests/workbook_lane_alpha.json" \
  --rulebook "$NOTEBOOK" \
  --config "$ROOT_DIR/fixtures/config/workbook_lane_alpha_config.json" \
  --out "$C18_OUT" | grep -q "XLSXFC_INGEST_OK"
test -f "$C18_OUT/workbook_ingest_report.json"

VNA_MIXTURE="$BASE/c18_isotope"
mkdir -p "$VNA_MIXTURE"
"${JAVA[@]}" recalc-formula-chain \
  --dependency-series "$ROOT_DIR/fixtures/dependency_series/workbook_lane_alpha_velocity.csv" \
  --manifest "$ROOT_DIR/fixtures/manifests/workbook_lane_alpha.json" \
  --rulebook "$NOTEBOOK" \
  --config "$ROOT_DIR/fixtures/config/workbook_lane_alpha_config.json" \
  --out "$VNA_MIXTURE" | grep -q "XLSXFC_RECALC_OK"
test -f "$VNA_MIXTURE/formula_recalc_audit.json"

AWG_MIXTURE="$BASE/phenyl_isotope"
mkdir -p "$AWG_MIXTURE"
"${JAVA[@]}" recalc-formula-chain \
  --dependency-series "$ROOT_DIR/fixtures/dependency_series/workbook_lane_beta_velocity.csv" \
  --manifest "$ROOT_DIR/fixtures/manifests/workbook_lane_beta.json" \
  --rulebook "$NOTEBOOK" \
  --config "$ROOT_DIR/fixtures/config/workbook_lane_beta_config.json" \
  --out "$AWG_MIXTURE" | grep -q "XLSXFC_RECALC_OK"
test -f "$AWG_MIXTURE/formula_recalc_audit.json"

DELTA_OUT="$BASE/delta_integrate"
mkdir -p "$DELTA_OUT"
"${JAVA[@]}" ingest-xlsx-workbook \
  --workbook-shard "$ROOT_DIR/fixtures/workbook_shards/workbook_lane_gamma.csv" \
  --manifest "$ROOT_DIR/fixtures/manifests/workbook_lane_gamma.json" \
  --rulebook "$NOTEBOOK" \
  --config "$ROOT_DIR/fixtures/config/workbook_lane_gamma_config.json" \
  --out "$DELTA_OUT" | grep -q "XLSXFC_INGEST_OK"
test -f "$DELTA_OUT/workbook_ingest_report.json"

SCOPE_MIXTURE="$BASE/delta_isotope"
mkdir -p "$SCOPE_MIXTURE"
"${JAVA[@]}" recalc-formula-chain \
  --dependency-series "$ROOT_DIR/fixtures/dependency_series/workbook_lane_gamma_velocity.csv" \
  --manifest "$ROOT_DIR/fixtures/manifests/workbook_lane_gamma.json" \
  --rulebook "$NOTEBOOK" \
  --config "$ROOT_DIR/fixtures/config/workbook_lane_gamma_config.json" \
  --out "$SCOPE_MIXTURE" | grep -q "XLSXFC_RECALC_OK"
test -f "$SCOPE_MIXTURE/formula_recalc_audit.json"

C18_AUDIT="$BASE/c18_audit"
mkdir -p "$C18_AUDIT"
"${JAVA[@]}" audit-formula-cache \
  --workbook-shard "$ROOT_DIR/fixtures/workbook_shards/workbook_lane_alpha.csv" \
  --manifest "$ROOT_DIR/fixtures/manifests/workbook_lane_alpha.json" \
  --rulebook "$NOTEBOOK" \
  --config "$ROOT_DIR/fixtures/config/workbook_lane_alpha_config.json" \
  --out "$C18_AUDIT" | grep -q "XLSXFC_CACHE_OK"
test -f "$C18_AUDIT/cache_stale_audit.json"

BATCH_OUT="$BASE/batch"
mkdir -p "$BATCH_OUT"
"${JAVA[@]}" export-recalc-manifest \
  --batch-manifest "$ROOT_DIR/fixtures/batch/excel-xlsx_campaign_batch.json" \
  --rulebook "$NOTEBOOK" \
  --fixtures-root "$ROOT_DIR/fixtures" \
  --out "$BATCH_OUT" | grep -q "XLSXFC_MANIFEST_OK"
test -f "$BATCH_OUT/recalc_manifest_bundle.json"

python3 - "$C18_OUT/workbook_ingest_report.json" \
  "$VNA_MIXTURE/formula_recalc_audit.json" \
  "$AWG_MIXTURE/formula_recalc_audit.json" \
  "$DELTA_OUT/workbook_ingest_report.json" \
  "$SCOPE_MIXTURE/formula_recalc_audit.json" \
  "$C18_AUDIT/cache_stale_audit.json" \
  "$BATCH_OUT/recalc_manifest_bundle.json" \
  "$ROOT_DIR/fixtures/workbook_shards/workbook_lane_alpha.csv" \
  "$ROOT_DIR/fixtures/manifests/workbook_lane_alpha.json" <<'PY'
from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path


def load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_detection(data: dict) -> None:
    for key in ("workbook_lane_id", "total_formula_cells", "shared_string_manifest", "persistence_slot", "recalc_window"):
        assert key in data, f"missing {key}"
    assert isinstance(data["shared_string_manifest"], list) and data["shared_string_manifest"], "empty shared_string_manifest"
    assert float(data["total_formula_cells"]) > 0.0
    share_sum = sum(float(row["cache_share_pct"]) for row in data["shared_string_manifest"])
    assert abs(share_sum - 100.0) <= 0.05, "cache_share_pct must sum to 100"


def check_isotope(data: dict) -> None:
    for key in ("workbook_lane_id", "recalc_intercept", "recalc_slope", "recalc_curvature", "residual_sum_squares", "recalc_pass", "bonus_multiplier"):
        assert key in data, f"missing {key}"
    assert data["recalc_pass"] is True, "recalc_pass must be true"


def check_audit(data: dict, shard_csv: str, manifest_path: str) -> None:
    for key in (
        "workbook_lane_id",
        "recalc_window",
        "cache_pass",
        "dependency_chain_digest",
        "shared_string_manifest",
        "residual_workbook_shards",
    ):
        assert key in data, f"missing {key}"
    assert data["cache_pass"] is True, "cache_pass must be true"
    digest = data["dependency_chain_digest"]
    assert isinstance(digest, str) and len(digest) == 64 and re.fullmatch(r"[0-9a-f]{64}", digest), "dependency_chain_digest format mismatch"
    manifest = load(manifest_path)
    exp_order = [row["shared_string_index"] for row in manifest["shared_string_manifest"]]
    got_order = [row["shared_string_index"] for row in data["shared_string_manifest"]]
    assert got_order == exp_order, "shared_string_manifest order mismatch"
    assert isinstance(data["shared_string_manifest"], list) and data["shared_string_manifest"], "empty shared_string_manifest"
    for idx, row in enumerate(data["shared_string_manifest"]):
        for key in ("shared_string_index", "cell_weight", "stale_span", "stale_residual", "assigned_shared_string_index", "snr_db"):
            assert key in row, f"missing audit row field {key}"
        assert row["assigned_shared_string_index"] == f"{row['shared_string_index']}_T{idx + 1}", "assigned_shared_string_index format mismatch"
        stale_residual = float(row["stale_residual"])
        snr_db = float(row["snr_db"])
        if stale_residual > 0.0:
            assert abs(snr_db - 20.0 * math.log10(stale_residual)) <= 0.05, "snr_db mismatch for positive stale_residual"
        else:
            assert abs(snr_db - (-120.0)) <= 0.05, "snr_db must be -120 when stale_residual is zero"
    residual = data["residual_workbook_shards"]
    assert isinstance(residual, list) and residual, "empty residual_workbook_shards"
    with Path(shard_csv).open(encoding="utf-8") as fh:
        shard_rows = list(csv.DictReader(fh))
    assert len(residual) == len(shard_rows), "residual_workbook_shards must include every workbook shard row"
    for row in residual:
        assert {"part_index", "cell_weight"} <= set(row.keys()), "residual row schema mismatch"
    ordered = [float(row["part_index"]) for row in residual]
    assert ordered == sorted(ordered), "residual_workbook_shards sort order mismatch"
    shard_sorted = sorted(
        ((float(row["part_index"]), float(row["cell_weight"])) for row in shard_rows),
        key=lambda xy: xy[0],
    )
    got_sorted = sorted(
        ((float(row["part_index"]), float(row["cell_weight"])) for row in residual),
        key=lambda xy: xy[0],
    )
    for got_row, ref_row in zip(got_sorted, shard_sorted):
        assert abs(got_row[0] - ref_row[0]) < 1e-9, "residual part_index mismatch"
        assert abs(got_row[1] - ref_row[1]) <= 1e-4, "residual cell_weight mismatch"


def check_batch(data: dict) -> None:
    for key in ("workbook_batch_id", "entry_count", "all_pass", "mean_rss", "worst_rss", "entries"):
        assert key in data, f"missing {key}"
    assert data["entry_count"] == 3
    assert isinstance(data["entries"], list) and len(data["entries"]) == 3
    rss_vals = [float(entry["residual_sum_squares"]) for entry in data["entries"]]
    assert abs(float(data["mean_rss"]) - (sum(rss_vals) / len(rss_vals))) <= 1e-6, "mean_rss rollup mismatch"
    assert abs(float(data["worst_rss"]) - max(rss_vals)) <= 1e-6, "worst_rss rollup mismatch"
    assert all(bool(entry.get("recalc_pass")) for entry in data["entries"]) == bool(data["all_pass"]), "all_pass mismatch"
    lane_ids = {entry["workbook_lane_id"] for entry in data["entries"]}
    assert lane_ids == {"workbook_lane_alpha", "workbook_lane_beta", "workbook_lane_gamma"}, "unexpected bundled lane ids"
    for entry in data["entries"]:
        for key in ("workbook_lane_id", "recalc_pass", "residual_sum_squares", "dependency_dag", "cell_values"):
            assert key in entry, f"missing entry {key}"
        dag = sorted(entry["dependency_dag"], key=lambda row: row["cell_ref"])
        values = sorted(entry["cell_values"], key=lambda row: row["cell_ref"])
        assert dag, "dependency_dag must not be empty"
        assert values, "cell_values must not be empty"
        assert len(dag) == len(values), "dependency_dag and cell_values length mismatch"
        for row in dag:
            assert {"cell_ref", "depends_on"} <= set(row.keys()), "dependency_dag row schema mismatch"
        for row in values:
            assert {"cell_ref", "numeric_value"} <= set(row.keys()), "cell_values row schema mismatch"


paths = sys.argv[1:]
check_detection(load(paths[0]))
check_isotope(load(paths[1]))
check_isotope(load(paths[2]))
check_detection(load(paths[3]))
check_isotope(load(paths[4]))
check_audit(load(paths[5]), paths[7], paths[8])
check_batch(load(paths[6]))
PY
echo "All integration tests passed."
