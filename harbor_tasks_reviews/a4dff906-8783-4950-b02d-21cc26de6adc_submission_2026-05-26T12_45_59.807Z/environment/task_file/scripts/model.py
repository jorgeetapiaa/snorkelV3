from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path("/app/task_file")
INP = BASE / "input_data"
OUT = BASE / "output_data"

VALID_MODES = {"NORMAL", "BOOST", "BUFFER"}


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _load_inputs(input_dir: Path | None = None):
    inp = input_dir or INP
    zones = {row["zone_id"]: row for row in _load_jsonl(inp / "zones.jsonl")}
    tanks = {row["tank_id"]: row for row in _load_jsonl(inp / "tanks.jsonl")}
    pumps = {row["pump_id"]: row for row in _load_jsonl(inp / "pumps.jsonl")}
    windows = {str(row["window"]): row for row in json.loads((inp / "windows.json").read_text())["windows"]}
    district_quotas = json.loads((inp / "district_quotas.json").read_text())["districts"]
    config = json.loads((inp / "plant_config.json").read_text())
    return zones, tanks, pumps, windows, district_quotas, config


def _load_plan(output_dir: Path | None = None) -> list[dict]:
    out = output_dir or OUT
    path = out / "treatment_plan.jsonl"
    if not path.exists():
        raise FileNotFoundError("treatment_plan.jsonl is missing")
    return _load_jsonl(path)


def _load_summary(output_dir: Path | None = None) -> dict:
    out = output_dir or OUT
    path = out / "plan_summary.json"
    if not path.exists():
        raise FileNotFoundError("plan_summary.json is missing")
    return json.loads(path.read_text())


def _chemical_kg(dose_mg_l: float, flow_m3: float) -> float:
    return dose_mg_l * flow_m3 / 1000.0


def _quality_after(zone: dict, row: dict, config: dict) -> tuple[float, float]:
    flow = float(row["flow_m3"])
    residual = (
        float(zone["source_chlorine_mg_l"])
        + float(row["chlorine_dose_mg_l"]) * config["chlorine_residual_factor"]
        - float(zone["travel_decay_mg_l"])
        - flow * config["flow_decay_per_m3"]
    )
    turbidity = float(zone["raw_turbidity_ntu"]) - float(row["coagulant_dose_mg_l"]) * config["coagulant_turbidity_factor"]
    return residual, turbidity


def _rank(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda idx: values[idx])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _spearman(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2 or len(xs) != len(ys):
        return 0.0
    rx = _rank(xs)
    ry = _rank(ys)
    mx = sum(rx) / len(rx)
    my = sum(ry) / len(ry)
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(len(rx)))
    dx = sum((x - mx) ** 2 for x in rx)
    dy = sum((y - my) ** 2 for y in ry)
    if dx <= 0 or dy <= 0:
        return 0.0
    return num / math.sqrt(dx * dy)


def _entropy_score(counts: Counter, expected_k: int) -> float:
    total = sum(counts.values())
    if total <= 0 or expected_k <= 1:
        return 0.0
    entropy = 0.0
    for count in counts.values():
        if count:
            p = count / total
            entropy -= p * math.log(p)
    return min(1.0, entropy / math.log(expected_k))


def _compute_summary(rows: list[dict], zones: dict, tanks: dict, pumps: dict) -> dict:
    window_counts = Counter(str(int(row["window"])) for row in rows)
    district_counts = Counter(zones[row["zone_id"]]["district"] for row in rows)
    tank_counts = Counter(row["tank_id"] for row in rows)
    mode_counts = Counter(row["treatment_mode"] for row in rows)
    total_flow = sum(float(row["flow_m3"]) for row in rows)
    total_chlorine = sum(_chemical_kg(float(row["chlorine_dose_mg_l"]), float(row["flow_m3"])) for row in rows)
    total_coagulant = sum(_chemical_kg(float(row["coagulant_dose_mg_l"]), float(row["flow_m3"])) for row in rows)
    total_energy = sum(float(row["flow_m3"]) * float(pumps[row["pump_id"]]["kw_per_m3"]) for row in rows)
    return {
        "assigned_count": len(rows),
        "window_counts": dict(sorted(window_counts.items())),
        "district_counts": dict(sorted(district_counts.items())),
        "tank_counts": dict(sorted(tank_counts.items())),
        "mode_counts": dict(sorted(mode_counts.items())),
        "total_flow_m3": round(total_flow, 6),
        "total_energy_kwh": round(total_energy, 6),
        "total_chlorine_kg": round(total_chlorine, 6),
        "total_coagulant_kg": round(total_coagulant, 6),
    }


def _validate(rows: list[dict], zones: dict, tanks: dict, pumps: dict, windows: dict, district_quotas: dict, config: dict) -> str | None:
    required = {
        "zone_id",
        "tank_id",
        "pump_id",
        "window",
        "flow_m3",
        "chlorine_dose_mg_l",
        "coagulant_dose_mg_l",
        "priority_rank",
        "treatment_mode",
    }
    seen = set()
    priorities = []
    tank_flow = defaultdict(float)
    pump_window_flow = defaultdict(float)
    window_energy = defaultdict(float)
    window_chlorine = defaultdict(float)
    window_coagulant = defaultdict(float)
    corridor_flow = defaultdict(float)
    corridor_boost = defaultdict(int)
    district_flow = defaultdict(float)

    chlorine_min, chlorine_max = config["chlorine_dose_range_mg_l"]
    coagulant_min, coagulant_max = config["coagulant_dose_range_mg_l"]

    for row in rows:
        if not required.issubset(row):
            return f"missing required fields in {row}"
        zone_id = row["zone_id"]
        tank_id = row["tank_id"]
        pump_id = row["pump_id"]
        if zone_id in seen:
            return f"duplicate zone_id {zone_id}"
        seen.add(zone_id)
        if zone_id not in zones:
            return f"unknown zone_id {zone_id}"
        if tank_id not in tanks:
            return f"unknown tank_id {tank_id}"
        if pump_id not in pumps:
            return f"unknown pump_id {pump_id}"

        zone = zones[zone_id]
        tank = tanks[tank_id]
        pump = pumps[pump_id]
        window = str(int(row["window"]))
        if window not in windows:
            return f"invalid window {row['window']}"
        if not (int(zone["earliest_window"]) <= int(row["window"]) <= int(zone["latest_window"])):
            return f"{zone_id} scheduled outside allowed window"
        if tank["district"] != zone["district"]:
            return f"{zone_id} assigned to tank in district {tank['district']}"
        if pump["tank_id"] != tank_id:
            return f"{pump_id} does not draw from {tank_id}"
        if pump["pressure_class"] != zone["pressure_class"]:
            return f"{pump_id} pressure class incompatible with {zone_id}"

        mode = row["treatment_mode"]
        if mode not in VALID_MODES:
            return f"invalid treatment_mode {mode}"
        flow = float(row["flow_m3"])
        if flow < float(zone["demand_m3"]) or flow > float(zone["demand_m3"]) * 1.08:
            return f"{zone_id} flow {flow:.3f} does not cover demand within allowed oversupply"
        chlorine = float(row["chlorine_dose_mg_l"])
        coagulant = float(row["coagulant_dose_mg_l"])
        if not (chlorine_min <= chlorine <= chlorine_max):
            return f"{zone_id} chlorine dose {chlorine:.3f} out of range"
        if not (coagulant_min <= coagulant <= coagulant_max):
            return f"{zone_id} coagulant dose {coagulant:.3f} out of range"
        residual, turbidity = _quality_after(zone, row, config)
        if residual < float(zone["min_residual_mg_l"]):
            return f"{zone_id} residual {residual:.3f} below target"
        if residual > config["max_residual_mg_l"]:
            return f"{zone_id} residual {residual:.3f} above plant max"
        if turbidity > float(zone["max_turbidity_ntu"]):
            return f"{zone_id} turbidity {turbidity:.3f} above target"

        priorities.append(int(row["priority_rank"]))
        tank_flow[tank_id] += flow
        pump_window_flow[(pump_id, window)] += flow
        energy = flow * float(pump["kw_per_m3"])
        window_energy[window] += energy
        window_chlorine[window] += _chemical_kg(chlorine, flow)
        window_coagulant[window] += _chemical_kg(coagulant, flow)
        corridor_flow[(zone["hydraulic_corridor"], window)] += flow
        if mode == "BOOST":
            corridor_boost[(zone["hydraulic_corridor"], window)] += 1
        district_flow[zone["district"]] += flow

    if sorted(priorities) != list(range(1, len(priorities) + 1)):
        return "priority_rank must be the permutation 1..N"
    missing_mandatory = [zone_id for zone_id, zone in zones.items() if zone["mandatory"] and zone_id not in seen]
    if missing_mandatory:
        return f"mandatory zones missing: {missing_mandatory[:5]}"
    for tank_id, used in tank_flow.items():
        if used > float(tanks[tank_id]["available_volume_m3"]) + 1e-6:
            return f"{tank_id} flow {used:.3f} exceeds available volume"
    for (pump_id, window), used in pump_window_flow.items():
        cap = float(pumps[pump_id]["max_flow_m3h"]) * float(windows[window]["duration_h"])
        if used > cap + 1e-6:
            return f"{pump_id} window {window} flow {used:.3f} exceeds pump capacity"
    for window, row in windows.items():
        if window_energy[window] > float(row["energy_cap_kwh"]) + 1e-6:
            return f"window {window} energy exceeds cap"
        if window_chlorine[window] > float(row["chlorine_cap_kg"]) + 1e-6:
            return f"window {window} chlorine exceeds cap"
        if window_coagulant[window] > float(row["coagulant_cap_kg"]) + 1e-6:
            return f"window {window} coagulant exceeds cap"
    for key, used in corridor_flow.items():
        if used > config["corridor_window_flow_cap_m3"] + 1e-6:
            return f"corridor/window {key} flow exceeds cap"
    for key, count in corridor_boost.items():
        if count > config["max_boost_per_corridor_window"]:
            return f"too many BOOST rows for corridor/window {key}"
    total_flow = sum(district_flow.values())
    if total_flow <= 0:
        return "no flow assigned"
    for district, quota in district_quotas.items():
        share = district_flow[district] / total_flow
        if share < quota["min_share"] - 1e-9:
            return f"district {district} share {share:.3f} below min"
        if share > quota["max_share"] + 1e-9:
            return f"district {district} share {share:.3f} above max"
    return None


def evaluate(input_dir: str | Path | None = None, output_dir: str | Path | None = None, verbose: bool = False) -> dict:
    inp = Path(input_dir) if input_dir is not None else INP
    out = Path(output_dir) if output_dir is not None else OUT
    try:
        zones, tanks, pumps, windows, district_quotas, config = _load_inputs(inp)
        rows = _load_plan(out)
        summary = _load_summary(out)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc), "total_score": 0.0}

    violation = _validate(rows, zones, tanks, pumps, windows, district_quotas, config)
    if violation:
        return {"penalty": violation, "total_score": 0.0}

    expected_summary = _compute_summary(rows, zones, tanks, pumps)
    for key, expected in expected_summary.items():
        got = summary.get(key)
        if isinstance(expected, dict):
            normalized = {str(k): int(v) for k, v in got.items()} if key.endswith("_counts") else got
            if normalized != expected:
                return {"penalty": f"summary field {key} does not match plan", "total_score": 0.0}
        elif abs(float(got) - float(expected)) > 1e-4:
            return {"penalty": f"summary field {key} does not match plan", "total_score": 0.0}

    total_demand = sum(float(zone["demand_m3"]) for zone in zones.values())
    total_weighted = sum(float(zone["demand_m3"]) * float(zone["criticality"]) for zone in zones.values())
    served = sum(float(row["flow_m3"]) for row in rows)
    weighted_served = sum(float(row["flow_m3"]) * float(zones[row["zone_id"]]["criticality"]) for row in rows)
    coverage_score = min(1.0, served / (total_demand * config["target_served_fraction"]))
    critical_score = min(1.0, weighted_served / (total_weighted * config["target_weighted_fraction"]))

    quality_parts = []
    tariff_weighted = 0.0
    for row in rows:
        zone = zones[row["zone_id"]]
        residual, turbidity = _quality_after(zone, row, config)
        residual_margin = min(1.0, (residual - float(zone["min_residual_mg_l"])) / config["residual_margin_target"])
        turbidity_margin = min(1.0, (float(zone["max_turbidity_ntu"]) - turbidity) / config["turbidity_margin_target"])
        quality_parts.append(max(0.0, 0.55 * residual_margin + 0.45 * turbidity_margin))
        tariff_weighted += float(row["flow_m3"]) * float(windows[str(int(row["window"]))]["tariff"])
    quality_score = sum(quality_parts) / len(quality_parts) if quality_parts else 0.0

    min_tariff = min(float(row["tariff"]) for row in windows.values())
    max_tariff = max(float(row["tariff"]) for row in windows.values())
    avg_tariff = tariff_weighted / served if served else max_tariff
    energy_score = 1.0 - 0.7 * ((avg_tariff - min_tariff) / (max_tariff - min_tariff))
    energy_score = max(0.0, min(1.0, energy_score))

    window_score = _entropy_score(Counter(str(int(row["window"])) for row in rows), len(windows))
    tank_score = min(1.0, len({row["tank_id"] for row in rows}) / config["target_tanks_used"])
    district_score = _entropy_score(Counter(zones[row["zone_id"]]["district"] for row in rows), len(district_quotas))
    balance_score = 0.45 * window_score + 0.30 * tank_score + 0.25 * district_score

    modes = Counter(row["treatment_mode"] for row in rows)
    mode_entropy = _entropy_score(modes, len(VALID_MODES))
    boost_share = modes["BOOST"] / len(rows)
    buffer_share = modes["BUFFER"] / len(rows)
    shape_penalty = abs(boost_share - config["target_boost_share"]) + 0.5 * abs(buffer_share - config["target_buffer_share"])
    mode_shape_score = max(0.0, min(1.0, mode_entropy - shape_penalty))

    spike_scores = [float(zones[row["zone_id"]]["spike_risk"]) for row in rows]
    boost_values = [1.0 if row["treatment_mode"] == "BOOST" else 0.5 if row["treatment_mode"] == "BUFFER" else 0.0 for row in rows]
    mode_spike_corr = _spearman(spike_scores, boost_values)

    total_score = (
        0.30 * coverage_score
        + 0.20 * critical_score
        + 0.20 * quality_score
        + 0.15 * energy_score
        + 0.10 * balance_score
        + 0.05 * mode_shape_score
    )
    result = {
        "total_score": round(total_score, 6),
        "coverage_score": round(coverage_score, 6),
        "critical_score": round(critical_score, 6),
        "quality_score": round(quality_score, 6),
        "energy_score": round(energy_score, 6),
        "balance_score": round(balance_score, 6),
        "mode_shape_score": round(mode_shape_score, 6),
        "mode_spike_corr": round(mode_spike_corr, 6),
        "served_flow_m3": round(served, 6),
        "assigned_count": len(rows),
        "summary": expected_summary,
    }
    if verbose:
        print(json.dumps(result, indent=2, sort_keys=True))
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(verbose=False), indent=2, sort_keys=True))
