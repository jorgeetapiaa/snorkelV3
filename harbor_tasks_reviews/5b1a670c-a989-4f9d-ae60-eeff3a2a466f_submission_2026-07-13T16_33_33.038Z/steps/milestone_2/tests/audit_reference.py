"""Reference audit helpers for ballistic muzzle energy lab verifiers."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

SHIFT_LOG = "/workspace/data/operator-shift-log.jsonl"
VOLUME1 = "/workspace/docs/operator-corpus/volume-1-binding-policy.md"
VOLUME2 = "/workspace/docs/operator-corpus/volume-2-scoped-exceptions.md"

CABLE_SAG_RAD = {
    ("shift_header", "steel"): 0.12,
    ("shift_header", "nylon"): 0.31,
    ("handbook_cable_sag_override", "steel"): 0.39,
    ("handbook_cable_sag_override", "nylon"): 0.39,
}

HUMIDITY_TABLE = {
    21.5: 997.9,
    22.0: 997.8,
    22.5: 997.6,
    23.0: 997.4,
    24.0: 997.0,
}

STRETCH_MU = {
    "steel": 1.0,
    "nylon": math.cos(math.radians(95.0)),
}

TOLERANCES = {
    "peak_angle_rad": 0.08,
    "muzzle_energy_j": 0.0035,
    "snr_rad": 0.15,
    "heavy_bob_mean_energy": 0.0035,
    "light_bob_mean_energy": 0.0035,
}

G = 9.80665


def extract_section(text: str, heading: str, next_heading: str) -> str:
    start = text.find(heading)
    if start < 0:
        return ""
    rest = text[start + len(heading) :]
    end = rest.find(next_heading)
    if end < 0:
        return rest
    return rest[:end]


def parse_backtick_pair(line: str) -> tuple[str, str]:
    parts: list[str] = []
    while "`" in line:
        start = line.find("`")
        rest = line[start + 1 :]
        end = rest.find("`")
        if end < 0:
            break
        parts.append(rest[:end])
        line = rest[end + 1 :]
    if len(parts) >= 2:
        return parts[0], parts[1]
    return "", ""


def parse_first_backtick(line: str) -> str:
    if "`" not in line:
        return ""
    start = line.find("`")
    rest = line[start + 1 :]
    end = rest.find("`")
    if end < 0:
        return ""
    return rest[:end]


def load_excluded_codes() -> set[str]:
    text = Path(VOLUME1).read_text(encoding="utf-8")
    section = extract_section(
        text, "## Bulletin exclusions", "## Draft bulletin codes logged but not binding"
    )
    codes: set[str] = set()
    for line in section.splitlines():
        field = parse_first_backtick(line)
        if field.startswith("BP-"):
            codes.add(field)
    return codes


def load_reinstatement_trims() -> dict[str, int]:
    text = Path(VOLUME2).read_text(encoding="utf-8")
    heading = "## Reinstatement rule"
    start = text.find(heading)
    if start < 0:
        return {}
    section = text[start + len(heading) :]
    trim: dict[str, int] = {}
    for line in section.splitlines():
        if "run-bp-" not in line:
            continue
        run_id, value = parse_backtick_pair(line)
        if run_id.startswith("run-bp-") and value:
            trim[run_id] = int(value)
    return trim


def load_trim_table() -> dict[str, int]:
    text = Path(VOLUME2).read_text(encoding="utf-8")
    section = extract_section(text, "## Trim points", "## Handbook cable sag override")
    trim: dict[str, int] = {}
    for line in section.splitlines():
        if "run-bp-" not in line:
            continue
        run_id, value = parse_backtick_pair(line)
        if run_id.startswith("run-bp-") and value:
            trim[run_id] = int(value)
    trim.update(load_reinstatement_trims())
    return trim


def load_calibration_table() -> dict[str, str]:
    text = Path(VOLUME2).read_text(encoding="utf-8")
    section = extract_section(text, "## Handbook cable sag override", "## Reinstatement rule")
    calibration: dict[str, str] = {}
    for line in section.splitlines():
        if "run-bp-" not in line:
            continue
        run_id, value = parse_backtick_pair(line)
        if run_id.startswith("run-bp-") and value:
            calibration[run_id] = value
    return calibration


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_schema(doc: dict, schema_path: str) -> None:
    import jsonschema

    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    jsonschema.validate(doc, schema)


def load_jsonl(path: str) -> list[dict]:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def round3(value: float) -> float:
    return round(value, 3)


def round4(value: float) -> float:
    return round(value, 4)


def round2(value: float) -> float:
    return round(value, 2)


def bulletin_exclusion(code: str | None) -> str | None:
    if code and code in load_excluded_codes():
        return code
    return None


def expected_generated_at(shift_log: str = SHIFT_LOG) -> str:
    rows = load_jsonl(shift_log)
    newest = max(row["logged_at"] for row in rows)
    date = newest.split("T", 1)[0]
    return f"{date}T00:00:00Z"


def humidity_for_temp(temp_c: float) -> float:
    if temp_c in HUMIDITY_TABLE:
        return HUMIDITY_TABLE[temp_c]
    keys = sorted(HUMIDITY_TABLE)
    if temp_c < keys[0]:
        lo, hi = keys[0], keys[1]
        frac = (temp_c - lo) / (hi - lo)
        return HUMIDITY_TABLE[lo] + frac * (HUMIDITY_TABLE[hi] - HUMIDITY_TABLE[lo])
    if temp_c > keys[-1]:
        lo, hi = keys[-2], keys[-1]
        frac = (temp_c - lo) / (hi - lo)
        return HUMIDITY_TABLE[lo] + frac * (HUMIDITY_TABLE[hi] - HUMIDITY_TABLE[lo])
    for idx in range(len(keys) - 1):
        lo = keys[idx]
        hi = keys[idx + 1]
        if lo <= temp_c <= hi:
            frac = (temp_c - lo) / (hi - lo)
            return HUMIDITY_TABLE[lo] + frac * (HUMIDITY_TABLE[hi] - HUMIDITY_TABLE[lo])
    return HUMIDITY_TABLE[keys[-1]]


def expected_run_decisions(shift_log: str = SHIFT_LOG) -> dict:
    shift_rows = load_jsonl(shift_log)
    trim = load_trim_table()
    calibration = load_calibration_table()
    decisions = []
    for row in sorted(shift_rows, key=lambda item: item["run_id"]):
        run_id = row["run_id"]
        if bulletin_exclusion(row.get("bulletin_code")):
            code = bulletin_exclusion(row.get("bulletin_code"))
            decisions.append(
                {
                    "run_id": run_id,
                    "pendulum_set": row["pendulum_set"],
                    "cable_pack": row["cable_pack"],
                    "status": "excluded",
                    "exclusion_code": code,
                    "trim_points": 0,
                    "calibration_source": "excluded",
                }
            )
            continue
        cal = calibration.get(run_id, "shift_header")
        decisions.append(
            {
                "run_id": run_id,
                "pendulum_set": row["pendulum_set"],
                "cable_pack": row["cable_pack"],
                "status": "included",
                "exclusion_code": None,
                "trim_points": trim.get(run_id, 0),
                "calibration_source": cal,
            }
        )
    return {
        "archive_version": "2025.03",
        "generated_at": expected_generated_at(shift_log),
        "rejected_notes": [
            "volume-3-draft-bulletin-codes",
            "volume-3-legacy-trim-table",
        ],
        "decisions": decisions,
    }


def read_profile(path: str) -> tuple[list[float], list[float]]:
    times: list[float] = []
    omegas: list[float] = []
    with Path(path).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row["time_s"]:
                continue
            times.append(float(row["time_s"]))
            omegas.append(float(row["theta_rad"]))
    return times, omegas


def median(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 0:
        return (ordered[mid - 1] + ordered[mid]) / 2.0
    return ordered[mid]


def cable_sag_rad(calibration_source: str, cable_pack: str) -> float:
    return CABLE_SAG_RAD[(calibration_source, cable_pack)]


def plateau_range(omegas: list[float]) -> float:
    if len(omegas) < 15:
        return 999.0
    tail = omegas[-15:]
    return max(tail) - min(tail)


def estimate_snr(omegas: list[float]) -> float:
    if not omegas:
        return 0.0
    floor = median(omegas[:20])
    signal = max(omegas)
    return signal - floor


def analyze_profile(
    trace_path: str,
    trim_points: int,
    cable_pack: str,
    bob_mass_kg: float,
    chamber_pressure_kpa: float,
    calibration_source: str,
) -> dict[str, float | int | str]:
    _times, omegas = read_profile(trace_path)
    if trim_points:
        omegas = omegas[trim_points:]

    snr = estimate_snr(omegas)
    tail = omegas[-15:] if len(omegas) >= 15 else omegas
    plateau = plateau_range(omegas)

    if calibration_source == "handbook_cable_sag_override":
        method_id = "handbook_cable_sag_override"
    elif snr < 2.35:
        method_id = "edge_peak"
    elif len(omegas) >= 15 and plateau < 0.28:
        method_id = "ballistic_fit"
    else:
        method_id = "swing_only"

    if method_id == "edge_peak":
        eq_omega = max(omegas) if omegas else 0.0
    else:
        eq_omega = median(tail)

    offset = cable_sag_rad(calibration_source, cable_pack)
    effective = eq_omega - offset
    if cable_pack == "steel" and chamber_pressure_kpa < 22.0:
        effective *= 1.04
    humidity = humidity_for_temp(chamber_pressure_kpa)
    mu = STRETCH_MU[cable_pack]
    if effective <= 0 or mu == 0:
        inertia = 0.0
    else:
        inertia = effective * humidity * G * bob_mass_kg / (1750.0 * mu)

    return {
        "method_id": method_id,
        "peak_angle_rad": round3(eq_omega),
        "muzzle_energy_j": round4(inertia),
        "plateau_points": len(tail),
        "snr_rad": round2(snr),
    }


def expected_profile_analysis(
    shift_log: str = SHIFT_LOG,
    decisions: dict | None = None,
) -> dict:
    if decisions is None:
        decisions = expected_run_decisions(shift_log)
    shift_rows = {row["run_id"]: row for row in load_jsonl(shift_log)}
    runs = []
    method_counts: dict[str, int] = {}
    excluded_count = 0
    for decision in decisions["decisions"]:
        if decision["status"] == "excluded":
            excluded_count += 1
            continue
        shift = shift_rows[decision["run_id"]]
        metrics = analyze_profile(
            shift["trace_path"],
            decision["trim_points"],
            decision["cable_pack"],
            shift["bob_mass_kg"],
            shift["chamber_pressure_kpa"],
            decision["calibration_source"],
        )
        method_id = str(metrics["method_id"])
        method_counts[method_id] = method_counts.get(method_id, 0) + 1
        runs.append(
            {
                "run_id": decision["run_id"],
                "method_id": method_id,
                "peak_angle_rad": metrics["peak_angle_rad"],
                "muzzle_energy_j": metrics["muzzle_energy_j"],
                "plateau_points": metrics["plateau_points"],
                "snr_rad": metrics["snr_rad"],
            }
        )
    runs.sort(key=lambda row: row["run_id"])
    return {
        "generated_at": decisions["generated_at"],
        "runs": runs,
        "summary": {
            "included_runs": len(runs),
            "excluded_runs": excluded_count,
            "method_counts": dict(sorted(method_counts.items())),
        },
    }


def expected_physics_conclusion(
    shift_log: str = SHIFT_LOG,
    decisions: dict | None = None,
    analysis: dict | None = None,
) -> dict:
    if decisions is None:
        decisions = expected_run_decisions(shift_log)
    if analysis is None:
        analysis = expected_profile_analysis(shift_log, decisions)
    decision_map = {row["run_id"]: row for row in decisions["decisions"]}
    heavy_values: list[float] = []
    light_values: list[float] = []
    outliers: list[str] = []
    for run in analysis["runs"]:
        decision = decision_map[run["run_id"]]
        if decision["pendulum_set"] == "heavy_bob":
            heavy_values.append(run["muzzle_energy_j"])
        else:
            light_values.append(run["muzzle_energy_j"])
        if decision["pendulum_set"] == "heavy_bob" and run["method_id"] != "ballistic_fit":
            outliers.append(run["run_id"])

    heavy_mean = round4(sum(heavy_values) / len(heavy_values)) if heavy_values else 0.0
    light_mean = round4(sum(light_values) / len(light_values)) if light_values else 0.0
    gap = light_mean - heavy_mean
    if gap > 0.0025:
        direction = "light_bob_higher"
    elif heavy_mean - light_mean > 0.0025:
        direction = "heavy_bob_higher"
    else:
        direction = "flat"

    supports = True
    for run in analysis["runs"]:
        decision = decision_map[run["run_id"]]
        if decision["pendulum_set"] != "heavy_bob":
            continue
        if run["method_id"] != "ballistic_fit":
            supports = False
            break
        if abs(run["muzzle_energy_j"] - heavy_mean) > 0.0035:
            supports = False
            break

    notes: list[str] = []
    if outliers:
        notes.append("method_outlier_present")
    if any(
        run["muzzle_energy_j"] < 0
        for run in analysis["runs"]
        if decision_map[run["run_id"]]["pendulum_set"] == "light_bob"
    ):
        notes.append("light_bob_negative_energy")
    if not supports and not outliers:
        notes.append("heavy_energy_spread_exceeded")
    elif not supports:
        for run in analysis["runs"]:
            decision = decision_map[run["run_id"]]
            if decision["pendulum_set"] != "heavy_bob":
                continue
            if abs(run["muzzle_energy_j"] - heavy_mean) > 0.0035:
                notes.append("heavy_energy_spread_exceeded")
                break
    notes = sorted(set(notes))
    outlier_reason = "non_ballistic_fit_method" if outliers else None
    return {
        "generated_at": decisions["generated_at"],
        "hypothesis_id": "H-bp-uniform-energy",
        "supports_hypothesis": supports,
        "outlier_run_ids": sorted(outliers),
        "outlier_reason": outlier_reason,
        "trend": {
            "heavy_bob_mean_energy": heavy_mean,
            "light_bob_mean_energy": light_mean,
            "direction": direction,
        },
        "notes": notes,
    }


def write_m1_probe_shift_log(path: str) -> None:
    """Verifier-written shift log with IDs absent from the public corpus."""
    rows = [
        {
            "run_id": "run-bp-probe-a",
            "pendulum_set": "heavy_bob",
            "cable_pack": "steel",
            "bob_mass_kg": 0.35,
            "chamber_pressure_kpa": 22.0,
            "logged_at": "2025-10-01T12:00:00Z",
            "operator": "probe",
            "bulletin_code": None,
            "trace_path": "/workspace/data/profiles/run-bp-0301.csv",
        },
        {
            "run_id": "run-bp-probe-b",
            "pendulum_set": "heavy_bob",
            "cable_pack": "steel",
            "bob_mass_kg": 0.35,
            "chamber_pressure_kpa": 22.0,
            "logged_at": "2025-10-02T12:00:00Z",
            "operator": "probe",
            "bulletin_code": "BP-5102",
            "trace_path": "/workspace/data/profiles/run-bp-0301.csv",
        },
        {
            "run_id": "run-bp-probe-c",
            "pendulum_set": "light_bob",
            "cable_pack": "steel",
            "bob_mass_kg": 0.85,
            "chamber_pressure_kpa": 23.0,
            "logged_at": "2025-10-03T12:00:00Z",
            "operator": "probe",
            "bulletin_code": "BP-5200",
            "trace_path": "/workspace/data/profiles/run-bp-0408.csv",
        },
    ]
    Path(path).write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )


def write_m2_probe_inputs(decisions_path: str, shift_log_path: str, profile_path: str) -> None:
    """Synthetic low-SNR profile plus probe decisions for analyze-profiles."""
    with Path(profile_path).open("w", encoding="utf-8", newline="\n") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_s", "theta_rad"])
        for idx in range(40):
            t = idx * 0.5
            omega = 1.1 + 0.85 * math.sin(0.4 * idx)
            writer.writerow([round(t, 2), round(omega, 4)])
    shift_rows = [
        {
            "run_id": "run-bp-probe-snr",
            "pendulum_set": "heavy_bob",
            "cable_pack": "steel",
            "bob_mass_kg": 0.35,
            "chamber_pressure_kpa": 22.0,
            "logged_at": "2025-10-10T09:00:00Z",
            "operator": "probe",
            "bulletin_code": None,
            "trace_path": profile_path,
        }
    ]
    Path(shift_log_path).write_text(
        "\n".join(json.dumps(row) for row in shift_rows) + "\n",
        encoding="utf-8",
    )
    decisions = {
        "archive_version": "2025.03",
        "generated_at": "2025-10-10T00:00:00Z",
        "rejected_notes": [
            "volume-3-draft-bulletin-codes",
            "volume-3-legacy-trim-table",
        ],
        "decisions": [
            {
                "run_id": "run-bp-probe-snr",
                "pendulum_set": "heavy_bob",
                "cable_pack": "steel",
                "status": "included",
                "exclusion_code": None,
                "trim_points": 0,
                "calibration_source": "shift_header",
            }
        ],
    }
    Path(decisions_path).write_text(json.dumps(decisions, indent=2) + "\n", encoding="utf-8")


def write_m3_probe_artifacts(decisions_path: str, analysis_path: str) -> None:
    """Altered prior artifacts with a probe outlier set for validate-trends."""
    decisions = {
        "archive_version": "2025.03",
        "generated_at": "2025-10-15T00:00:00Z",
        "rejected_notes": [
            "volume-3-draft-bulletin-codes",
            "volume-3-legacy-trim-table",
        ],
        "decisions": [
            {
                "run_id": "run-bp-probe-h1",
                "pendulum_set": "heavy_bob",
                "cable_pack": "steel",
                "status": "included",
                "exclusion_code": None,
                "trim_points": 0,
                "calibration_source": "shift_header",
            },
            {
                "run_id": "run-bp-probe-h2",
                "pendulum_set": "heavy_bob",
                "cable_pack": "steel",
                "status": "included",
                "exclusion_code": None,
                "trim_points": 0,
                "calibration_source": "shift_header",
            },
            {
                "run_id": "run-bp-probe-l1",
                "pendulum_set": "light_bob",
                "cable_pack": "nylon",
                "status": "included",
                "exclusion_code": None,
                "trim_points": 0,
                "calibration_source": "shift_header",
            },
        ],
    }
    analysis = {
        "generated_at": "2025-10-15T00:00:00Z",
        "runs": [
            {
                "run_id": "run-bp-probe-h1",
                "method_id": "ballistic_fit",
                "peak_angle_rad": 40.0,
                "muzzle_energy_j": 70.0,
                "plateau_points": 15,
                "snr_rad": 10.0,
            },
            {
                "run_id": "run-bp-probe-h2",
                "method_id": "swing_only",
                "peak_angle_rad": 39.0,
                "muzzle_energy_j": 68.0,
                "plateau_points": 10,
                "snr_rad": 8.0,
            },
            {
                "run_id": "run-bp-probe-l1",
                "method_id": "ballistic_fit",
                "peak_angle_rad": 20.0,
                "muzzle_energy_j": -12.5,
                "plateau_points": 15,
                "snr_rad": 9.0,
            },
        ],
        "summary": {
            "included_runs": 3,
            "excluded_runs": 0,
            "method_counts": {"ballistic_fit": 2, "swing_only": 1},
        },
    }
    Path(decisions_path).write_text(json.dumps(decisions, indent=2) + "\n", encoding="utf-8")
    Path(analysis_path).write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")


def assert_two_space_json(path: str) -> None:
    raw = Path(path).read_text(encoding="utf-8")
    assert raw == json.dumps(json.loads(raw), indent=2) + "\n", (
        f"{path} must use two space indent and trailing newline"
    )


def assert_near(actual: float, expected: float, tolerance: float) -> None:
    assert abs(actual - expected) <= tolerance
