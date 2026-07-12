from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from pathlib import Path

RECALC_WINDOW_RE = re.compile(
    r"(?P<round>[A-Za-z0-9_]+)[^\n]*recalc_window=\*\*([0-9.eE+-]+)\*\*",
    re.IGNORECASE,
)
SHARED_STRING_BIAS_RE = re.compile(
    r"(?P<cohort>[A-Z0-9_]+)[^\n]*shared_string_bias=\*\*(-?[0-9.eE+-]+)\*\*",
    re.IGNORECASE,
)
MERGE_TEMP_RE = re.compile(
    r"(?P<round>[A-Za-z0-9_]+)[^\n]*bonus_multiplier=\*\*([0-9.eE+-]+)\*\*",
    re.IGNORECASE,
)
CACHE_STALE_CEILING_RE = re.compile(
    r"(?P<round>[A-Za-z0-9_]+)[^\n]*cache_stale_ceiling=\*\*([0-9.eE+-]+)\*\*",
    re.IGNORECASE,
)


def _last_round_override(notebook: Path, workbook_lane_id: str, field: str, base: float) -> float:
    if not workbook_lane_id:
        return base
    pat = re.compile(
        re.escape(workbook_lane_id) + rf"[^\n]*{field}=\*\*([0-9.eE+-]+)\*\*",
        re.IGNORECASE,
    )
    text = notebook.read_text(encoding="utf-8")
    value = base
    for m in pat.finditer(text):
        value = float(m.group(1))
    return value


def _last_cohort_override(notebook: Path, sheet_profile_id: str, field: str) -> float:
    if not sheet_profile_id:
        return 0.0
    pat = re.compile(
        re.escape(sheet_profile_id) + rf"[^\n]*{field}=\*\*(-?[0-9.eE+-]+)\*\*",
        re.IGNORECASE,
    )
    text = notebook.read_text(encoding="utf-8")
    value = 0.0
    found = False
    for m in pat.finditer(text):
        value = float(m.group(1))
        found = True
    return value if found else 0.0


def interp_y(pts: list[tuple[float, float]], t: float) -> float:
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    for k in range(len(pts) - 1):
        t0, y0 = pts[k]
        t1, y1 = pts[k + 1]
        if t0 <= t <= t1:
            if abs(t1 - t0) < 1e-12:
                return y0
            f = (t - t0) / (t1 - t0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def load_workbook_shards(path: Path) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for row in csv.DictReader(path.read_text(encoding="utf-8").splitlines()):
        pts.append((float(row.get("part_index", row.get("part_index", 0))), float(row.get("cell_weight", row.get("cell_weight", 0)))))
    pts.sort(key=lambda xy: xy[0])
    return pts


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def persistence_slot(workbook_lane_id: str, point_count: int, first_hz: float) -> str:
    rel = f"{workbook_lane_id}|{point_count}|{first_hz:.6f}"
    h = hashlib.sha256(rel.encode()).digest()
    prefix = (h[0] << 24) | (h[1] << 16) | (h[2] << 8) | h[3]
    return f"{prefix:08x}:{rel}"


def manifest_shared_string_indexs(manifest: Path) -> list[str]:
    return [p["shared_string_index"] for p in load_manifest(manifest)["shared_string_manifest"]]


def recalc_window_from_notebook(manifest: dict, notebook: Path) -> float:
    base = float(manifest.get("recalc_window", 0.15))
    return _last_round_override(notebook, manifest.get("workbook_lane_id", ""), "recalc_window", base)


def shared_string_bias(notebook: Path, sheet_profile_id: str) -> float:
    return _last_cohort_override(notebook, sheet_profile_id, "shared_string_bias")


def soft_drop_gravity_frames_effective(manifest: dict, notebook: Path) -> float:
    base = float(manifest["bonus_multiplier"])
    return _last_round_override(notebook, manifest.get("workbook_lane_id", ""), "bonus_multiplier", base)


def cache_stale_ceiling(manifest: dict, notebook: Path) -> float:
    workbook_lane_id = manifest.get("workbook_lane_id", "")
    if not workbook_lane_id:
        return 0.0
    pat = re.compile(
        re.escape(workbook_lane_id) + r"[^\n]*cache_stale_ceiling=\*\*([0-9.eE+-]+)\*\*",
        re.IGNORECASE,
    )
    value = 0.0
    found = False
    for m in pat.finditer(notebook.read_text(encoding="utf-8")):
        value = float(m.group(1))
        found = True
    return value if found else 0.0


def integrate_collision_hit(pts: list[tuple[float, float]], tone: dict) -> dict:
    start = float(tone["window_start_part_index"])
    end = float(tone.get("garbage_row_priority", tone.get("garbage_row_priority", 0.0)))
    window = [(t, y) for t, y in pts if start - 1e-9 <= t <= end + 1e-9]
    apex_t = max(window, key=lambda xy: xy[1])[0]
    y_start = interp_y(pts, start)
    y_end = interp_y(pts, end)
    span = end - start
    power = 0.0
    prev_t = prev_y = prev_b = None
    for t, y in window:
        b = y_start if span < 1e-12 else y_start + (y_end - y_start) * (t - start) / span
        if prev_t is not None:
            h0, h1 = prev_y - prev_b, y - b
            power += 0.5 * (h0 + h1) * (t - prev_t)
        prev_t, prev_y, prev_b = t, y, b
    return {
        "shared_string_index": tone["shared_string_index"],
        "cell_weight": round(apex_t, 4),
        "formula_token": round(power, 4),
    }


def half_buffer_span(pts: list[tuple[float, float]], start: float, end: float) -> float:
    window = [(t, y) for t, y in pts if start - 1e-9 <= t <= end + 1e-9]
    if not window:
        return max(end - start, 1e-6)
    apex_y = max(y for _, y in window)
    half = apex_y * 0.5
    left = end
    right = start
    seen = False
    for t, y in window:
        if y + 1e-12 < half:
            continue
        left = min(left, t)
        right = max(right, t)
        seen = True
    if not seen:
        return max(end - start, 1e-6)
    return max(right - left, 1e-6)


def stale_residual(recalc_window: float, dominant_part_index: float, stale_span: float) -> float:
    n = 5.54 * (dominant_part_index / stale_span) ** 2
    return (recalc_window * 1e6) / n if n > 1e-15 else 0.0


def expect_workbook_ingest(client_update: Path, manifest: Path, config: Path, notebook: Path) -> dict:
    pts = load_workbook_shards(client_update)
    m = load_manifest(manifest)
    cfg = load_config(config)
    rate = recalc_window_from_notebook(m, notebook)
    shared_string_manifest = []
    for pk in m["shared_string_manifest"]:
        entry = integrate_collision_hit(pts, pk)
        shared_string_manifest.append(entry)
    total = sum(p["formula_token"] for p in shared_string_manifest)
    for p in shared_string_manifest:
        p["cache_share_pct"] = round(100.0 * p["formula_token"] / total, 4) if total else 0.0
    first_hz = pts[0][0] if pts else 0.0
    return {
        "workbook_lane_id": m["workbook_lane_id"],
        "recalc_window": rate,
        "persistence_slot": persistence_slot(m["workbook_lane_id"], len(pts), first_hz),
        "component_order": manifest_shared_string_indexs(manifest),
        "shared_string_manifest": shared_string_manifest,
        "total_formula_cells": round(total, 4),
        "part_index_tolerance": float(cfg["part_index_tolerance"]),
        "cache_share_pct_tolerance": float(cfg["cache_share_pct_tolerance"]),
    }


def fit_weight_ols(u: list[float], h: list[float], global_count: int) -> tuple[float, float, float, float]:
    n = len(u)
    inv_global = 1.0 / global_count if global_count > 0 else 0.0
    sx = sy = sxx = sxy = 0.0
    for ui, hi in zip(u, h):
        w = inv_global
        x = 1.0 / ui
        sx += w * x
        sy += w * hi
        sxx += w * x * x
        sxy += w * x * hi
    den = n * sxx - sx * sx
    b_slope = (n * sxy - sx * sy) / den if abs(den) > 1e-15 else 0.0
    a_intercept = (sy - b_slope * sx) / n if n else 0.0
    su = sh = suu = suh = 0.0
    for ui, hi in zip(u, h):
        w = inv_global
        resid = hi - (a_intercept + b_slope / ui)
        su += w * ui
        sh += w * resid
        suu += w * ui * ui
        suh += w * ui * resid
    den2 = n * suu - su * su
    c_slope = (n * suh - su * sh) / den2 if abs(den2) > 1e-15 else 0.0
    rss = sum((hi - (a_intercept + b_slope / ui + c_slope * ui)) ** 2 for ui, hi in zip(u, h))
    return a_intercept, b_slope, c_slope, rss


def expect_auto_solve(series: Path, manifest: Path, config: Path, notebook: Path) -> dict:
    m = load_manifest(manifest)
    cfg = load_config(config)
    bonus_multiplier = soft_drop_gravity_frames_effective(m, notebook)
    specimen = m.get("sheet_profile_id", "")
    pad = shared_string_bias(notebook, specimen) if specimen else 0.0
    ceiling = cache_stale_ceiling(m, notebook)
    u_vals: list[float] = []
    h_vals: list[float] = []
    for row in csv.DictReader(series.read_text(encoding="utf-8").splitlines()):
        u = float(row.get("input_input_frame_offset", row["delta_lag_ms"]))
        h = float(row.get("garbage_line_coefficient", row["delta_coef"]))
        if ceiling > 0.0 and h > ceiling:
            continue
        if abs(pad) > 1e-12:
            u *= pad
        u_vals.append(u)
        h_vals.append(h)
    global_count = int(
        m.get(
            "global_player_count",
            m.get("global_tick_count", m.get("player_count", len(m.get("shared_string_manifest", [])))),
        )
    )
    a, b, c, rss = fit_weight_ols(u_vals, h_vals, global_count)
    return {
        "workbook_lane_id": m["workbook_lane_id"],
        "recalc_intercept": a,
        "recalc_slope": b,
        "recalc_curvature": c,
        "bonus_multiplier": bonus_multiplier,
        "residual_sum_squares": rss,
        "recalc_tolerance": float(cfg["recalc_tolerance"]),
        "recalc_intercept_tolerance": float(cfg["recalc_intercept_tolerance"]),
        "recalc_slope_tolerance_frac": float(cfg["recalc_slope_tolerance_frac"]),
        "recalc_curvature_tolerance_frac": float(cfg["recalc_curvature_tolerance_frac"]),
    }


def expect_dependency_chain_digest(manifest: Path, notebook: Path) -> str:
    m = load_manifest(manifest)
    rate = recalc_window_from_notebook(m, notebook)
    tone_order = manifest_shared_string_indexs(manifest)
    rules_json = json.dumps(
        {"workbook_lane_id": m["workbook_lane_id"], "recalc_window": rate, "tone_order": tone_order},
        separators=(",", ":"),
    )
    d1 = hashlib.sha256(rules_json.encode("utf-8")).digest()
    return hashlib.sha256(d1).hexdigest()


def expect_assigned_shared_string_index(shared_string_index: str, slot_index: int) -> str:
    return f"{shared_string_index}_T{slot_index + 1}"


def expect_snr_db(stale_residual: float) -> float:
    return 20.0 * math.log10(stale_residual) if stale_residual > 0.0 else -120.0


def expect_residual_workbook_shards(client_update: Path) -> list[dict]:
    rows: list[dict] = []
    for row in csv.DictReader(client_update.read_text(encoding="utf-8").splitlines()):
        rows.append({
            "part_index": float(row.get("part_index", row.get("part_index", 0))),
            "cell_weight": float(row.get("cell_weight", row.get("cell_weight", 0))),
        })
    rows.sort(key=lambda r: r["part_index"])
    return rows


def expect_guess_chain_audit(client_update: Path, manifest: Path, config: Path, notebook: Path) -> dict:
    pts = load_workbook_shards(client_update)
    m = load_manifest(manifest)
    cfg = load_config(config)
    rate = recalc_window_from_notebook(m, notebook)
    shared_string_manifest = []
    for pk in m["shared_string_manifest"]:
        start = float(pk["window_start_part_index"])
        end = float(pk["garbage_row_priority"])
        window = [(t, y) for t, y in pts if start - 1e-9 <= t <= end + 1e-9]
        dominant_part_index = max(window, key=lambda xy: xy[1])[0] if window else start
        width = half_buffer_span(pts, start, end)
        residual = stale_residual(rate, dominant_part_index, width)
        shared_string_manifest.append({
            "shared_string_index": pk["shared_string_index"],
            "cell_weight": round(dominant_part_index, 4),
            "stale_span": round(width, 4),
            "stale_residual": round(residual, 4),
        })
    for idx, comp in enumerate(shared_string_manifest):
        comp["assigned_shared_string_index"] = expect_assigned_shared_string_index(comp["shared_string_index"], idx)
        comp["snr_db"] = round(expect_snr_db(comp["stale_residual"]), 6)
    return {
        "workbook_lane_id": m["workbook_lane_id"],
        "recalc_window": rate,
        "cache_pass": True,
        "component_order": manifest_shared_string_indexs(manifest),
        "shared_string_manifest": shared_string_manifest,
        "dependency_chain_digest": expect_dependency_chain_digest(manifest, notebook),
        "residual_workbook_shards": expect_residual_workbook_shards(client_update),
        "stale_residual_tolerance": float(cfg.get("stale_residual_tolerance", 3.5)),
        "part_index_tolerance": float(cfg.get("part_index_tolerance", 0.06)),
    }


def assert_collision_hit_entry(entry: dict, exp_tone: dict, freq_tol: float, power_tol: float) -> None:
    assert entry["shared_string_index"] == exp_tone["shared_string_index"]
    assert abs(entry.get("cell_weight", entry.get("dominant_part_index", 0)) - exp_tone["cell_weight"]) <= freq_tol
    assert abs(entry.get("cache_share_pct", entry.get("frame_energy_pct", 0)) - exp_tone["cache_share_pct"]) <= power_tol


def assert_workbook_ingest_report(report: dict, client_update: Path, manifest: Path, config: Path, notebook: Path) -> None:
    exp = expect_workbook_ingest(client_update, manifest, config, notebook)
    assert report["workbook_lane_id"] == exp["workbook_lane_id"]
    assert abs(float(report["recalc_window"]) - exp["recalc_window"]) < 1e-6
    assert report.get("persistence_slot") == exp["persistence_slot"]
    assert len(report["shared_string_manifest"]) == len(exp["shared_string_manifest"])
    got_order = [p["shared_string_index"] for p in report["shared_string_manifest"]]
    assert got_order == exp["component_order"]
    for got, ref in zip(report["shared_string_manifest"], exp["shared_string_manifest"]):
        assert_collision_hit_entry(got, ref, exp["part_index_tolerance"], exp["cache_share_pct_tolerance"])
    power_sum = sum(float(p["cache_share_pct"]) for p in report["shared_string_manifest"])
    assert abs(power_sum - 100.0) <= 0.05


def assert_formula_recalc_audit(report: dict, series: Path, manifest: Path, config: Path, notebook: Path) -> None:
    exp = expect_auto_solve(series, manifest, config, notebook)
    assert report["workbook_lane_id"] == exp["workbook_lane_id"]
    assert abs(report["recalc_intercept"] - exp["recalc_intercept"]) <= exp["recalc_intercept_tolerance"]
    assert abs(report["recalc_slope"] - exp["recalc_slope"]) / max(abs(exp["recalc_slope"]), 1e-9) <= exp["recalc_slope_tolerance_frac"]
    assert abs(report["recalc_curvature"] - exp["recalc_curvature"]) / max(abs(exp["recalc_curvature"]), 1e-9) <= exp["recalc_curvature_tolerance_frac"]
    assert abs(report["residual_sum_squares"] - exp["residual_sum_squares"]) <= exp["recalc_tolerance"]
    assert abs(report["bonus_multiplier"] - exp["bonus_multiplier"]) < 1e-6


def assert_cache_stale_audit(report: dict, client_update: Path, manifest: Path, config: Path, notebook: Path) -> None:
    exp = expect_guess_chain_audit(client_update, manifest, config, notebook)
    assert report["workbook_lane_id"] == exp["workbook_lane_id"]
    assert report["cache_pass"] is True
    assert abs(float(report["recalc_window"]) - exp["recalc_window"]) < 1e-6
    assert len(report["shared_string_manifest"]) == len(exp["shared_string_manifest"])
    got_order = [p["shared_string_index"] for p in report["shared_string_manifest"]]
    assert got_order == exp["component_order"]
    norm_tol = exp["part_index_tolerance"]
    dropout_tol = exp["stale_residual_tolerance"]
    for got, ref in zip(report["shared_string_manifest"], exp["shared_string_manifest"]):
        assert got["shared_string_index"] == ref["shared_string_index"]
        assert abs(float(got.get("cell_weight", 0)) - ref["cell_weight"]) <= norm_tol
        assert abs(float(got.get("stale_span", 0)) - ref["stale_span"]) <= norm_tol
        assert abs(float(got["stale_residual"]) - ref["stale_residual"]) <= dropout_tol
        assert got.get("assigned_shared_string_index") == ref["assigned_shared_string_index"]
        assert abs(float(got["snr_db"]) - ref["snr_db"]) <= 0.05
    digest = report.get("dependency_chain_digest", "")
    assert digest == exp["dependency_chain_digest"]
    residual = report.get("residual_workbook_shards", report.get("residual_client_update"))
    assert isinstance(residual, list) and len(residual) == len(exp["residual_workbook_shards"])
    for got_row, ref_row in zip(
        sorted(residual, key=lambda r: float(r["part_index"])),
        exp["residual_workbook_shards"],
    ):
        assert {"part_index", "cell_weight"} <= set(got_row.keys())
        assert abs(float(got_row["part_index"]) - ref_row["part_index"]) < 1e-9
        assert abs(float(got_row["cell_weight"]) - ref_row["cell_weight"]) <= 1e-4


def recompute_formula_recalc_rss(report: dict, series: Path, manifest: Path, notebook: Path) -> float:
    m = load_manifest(manifest)
    pad = shared_string_bias(notebook, m.get("sheet_profile_id", "")) if m.get("sheet_profile_id") else 0.0
    ceiling = cache_stale_ceiling(m, notebook)
    rss = 0.0
    a = float(report["recalc_intercept"])
    b = float(report["recalc_slope"])
    c = float(report["recalc_curvature"])
    for row in csv.DictReader(series.read_text(encoding="utf-8").splitlines()):
        u = float(row.get("input_input_frame_offset", row["delta_lag_ms"]))
        h = float(row.get("garbage_line_coefficient", row["delta_coef"]))
        if ceiling > 0.0 and h > ceiling:
            continue
        if abs(pad) > 1e-12:
            u *= pad
        pred = a + b / u + c * u
        d = h - pred
        rss += d * d
    return rss


def expect_dependency_dag(manifest: Path) -> list[dict]:
    m = load_manifest(manifest)
    lane = m["workbook_lane_id"]
    rows = sorted(m["shared_string_manifest"], key=lambda r: float(r["window_start_part_index"]))
    dag: list[dict] = []
    prior: list[str] = []
    for row in rows:
        cell_ref = f"{lane}!{row['shared_string_index']}"
        dag.append({"cell_ref": cell_ref, "depends_on": list(prior)})
        prior.append(cell_ref)
    return sorted(dag, key=lambda r: r["cell_ref"])


def expect_cell_values(series: Path, manifest: Path, config: Path, notebook: Path) -> list[dict]:
    exp = expect_auto_solve(series, manifest, config, notebook)
    a = exp["recalc_intercept"]
    b = exp["recalc_slope"]
    c = exp["recalc_curvature"]
    m = load_manifest(manifest)
    lane = m["workbook_lane_id"]
    rows = sorted(m["shared_string_manifest"], key=lambda r: float(r["window_start_part_index"]))
    out: list[dict] = []
    for row in rows:
        u = float(row["window_start_part_index"])
        val = a + b / u + c * u
        out.append({"cell_ref": f"{lane}!{row['shared_string_index']}", "numeric_value": round(val, 6)})
    return sorted(out, key=lambda r: r["cell_ref"])


def expect_recalc_pass(fit: dict, config: Path) -> bool:
    cfg = load_config(config)
    return fit["residual_sum_squares"] < float(cfg.get("rss_limit", 500.0))


def expect_recalc_manifest_bundle(batch_manifest: Path, fixtures_root: Path, notebook: Path) -> dict:
    batch = json.loads(batch_manifest.read_text(encoding="utf-8"))
    entries: list[dict] = []
    rss_vals: list[float] = []
    all_pass = True
    for entry in batch["entries"]:
        manifest = fixtures_root / entry["manifest"]
        series = fixtures_root / entry["delta_series"]
        config = fixtures_root / entry["config"]
        fit = expect_auto_solve(series, manifest, config, notebook)
        recalc_pass = expect_recalc_pass(fit, config)
        all_pass = all_pass and recalc_pass
        rss = fit["residual_sum_squares"]
        rss_vals.append(rss)
        entries.append(
            {
                "workbook_lane_id": fit["workbook_lane_id"],
                "recalc_pass": recalc_pass,
                "residual_sum_squares": rss,
                "recalc_tolerance": fit["recalc_tolerance"],
                "manifest": manifest,
                "series": series,
                "config": config,
            }
        )
    count = len(entries)
    return {
        "workbook_batch_id": batch["workbook_batch_id"],
        "entry_count": count,
        "all_pass": all_pass,
        "mean_rss": sum(rss_vals) / count if count else 0.0,
        "worst_rss": max(rss_vals) if rss_vals else 0.0,
        "entries": entries,
    }


def assert_recalc_manifest_bundle(
    report: dict, batch_manifest: Path, fixtures_root: Path, notebook: Path
) -> None:
    exp = expect_recalc_manifest_bundle(batch_manifest, fixtures_root, notebook)
    assert report["workbook_batch_id"] == exp["workbook_batch_id"]
    assert report["entry_count"] == exp["entry_count"]
    assert report["all_pass"] is exp["all_pass"]
    assert abs(float(report["mean_rss"]) - exp["mean_rss"]) <= 1e-6
    assert abs(float(report["worst_rss"]) - exp["worst_rss"]) <= 1e-6
    assert len(report["entries"]) == len(exp["entries"])
    got_by_lane = {e["workbook_lane_id"]: e for e in report["entries"]}
    for ref in exp["entries"]:
        lane = ref["workbook_lane_id"]
        assert lane in got_by_lane, f"missing entry for {lane}"
        got = got_by_lane[lane]
        assert got["recalc_pass"] is ref["recalc_pass"]
        assert abs(float(got["residual_sum_squares"]) - ref["residual_sum_squares"]) <= ref["recalc_tolerance"]
        assert_recalc_manifest_layer_b(got, ref["series"], ref["manifest"], ref["config"], notebook)


def assert_recalc_manifest_layer_b(
    entry: dict,
    series: Path,
    manifest: Path,
    config: Path,
    notebook: Path,
    *,
    cell_value_tolerance: float = 0.05,
) -> None:
    exp_dag = expect_dependency_dag(manifest)
    exp_values = expect_cell_values(series, manifest, config, notebook)
    got_dag = sorted(entry.get("dependency_dag", []), key=lambda r: r["cell_ref"])
    got_values = sorted(entry.get("cell_values", []), key=lambda r: r["cell_ref"])
    assert len(got_dag) == len(exp_dag), "dependency_dag length mismatch"
    assert len(got_values) == len(exp_values), "cell_values length mismatch"
    for got, ref in zip(got_dag, exp_dag):
        assert got["cell_ref"] == ref["cell_ref"]
        assert got.get("depends_on", []) == ref["depends_on"]
    for got, ref in zip(got_values, exp_values):
        assert got["cell_ref"] == ref["cell_ref"]
        assert abs(float(got["numeric_value"]) - ref["numeric_value"]) <= cell_value_tolerance
