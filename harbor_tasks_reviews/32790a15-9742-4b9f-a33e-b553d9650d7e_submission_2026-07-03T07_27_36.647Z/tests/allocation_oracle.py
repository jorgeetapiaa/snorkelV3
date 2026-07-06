"""Independent allocation oracle for dpalloc reports."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def load_json(path: Path) -> object:
    return json.loads(path.read_text())


def round_eps(value: float, precision: int = 4) -> float:
    factor = 10**precision
    return round(value * factor) / factor


def read_corpus(data_dir: Path) -> dict:
    return {
        "budgets": load_json(data_dir / "privacy_budget_registry.json")["accounting_periods"],
        "workloads": load_json(data_dir / "query_workloads.json")["workloads"],
        "sensitivity": {
            row["dataset_id"]: row
            for row in load_json(data_dir / "dataset_sensitivity.json")["datasets"]
        },
        "utility": load_json(data_dir / "utility_requirements.json"),
        "regulatory": load_json(data_dir / "regulatory_policy.json")["caps"],
        "composition": {
            row["composition_group_id"]: row
            for row in load_json(data_dir / "composition_rules.json")["groups"]
        },
        "policy": load_json(data_dir / "allocation_policy.json"),
    }


def query_index(corpus: dict) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for workload in corpus["workloads"]:
        for query in workload["queries"]:
            rows[query["query_id"]] = {
                **query,
                "workload_id": workload["workload_id"],
                "period_id": workload["period_id"],
            }
    return rows


def requirement_for(query_id: str, corpus: dict) -> dict:
    for row in corpus["utility"]["requirements"]:
        if row["query_id"] == query_id:
            return row
    raise KeyError(query_id)


def sensitivity_multiplier(dataset_id: str, corpus: dict) -> float:
    return float(corpus["sensitivity"][dataset_id]["sensitivity_multiplier"])


def query_cap(query_id: str, corpus: dict) -> float | None:
    for cap in corpus["regulatory"]:
        if cap["scope"] == "query" and cap["scope_id"] == query_id:
            return float(cap["max_epsilon"])
    return None


def group_cap(group_id: str, corpus: dict) -> float | None:
    for cap in corpus["regulatory"]:
        if cap["scope"] == "group" and cap["scope_id"] == group_id:
            return float(cap["max_epsilon"])
    return None


def effective_epsilon(epsilon: float, dataset_id: str, corpus: dict, precision: int) -> float:
    return round_eps(epsilon * sensitivity_multiplier(dataset_id, corpus), precision)


def utility_contribution(epsilon: float, query_id: str, corpus: dict, precision: int) -> float:
    req = requirement_for(query_id, corpus)
    min_eps = float(req["min_epsilon"])
    target = float(req["target_epsilon"])
    weight = float(query_index(corpus)[query_id]["utility_weight"])
    if epsilon + 1e-12 < min_eps:
        return 0.0
    ratio = min(1.0, epsilon / target)
    return round_eps(weight * ratio, precision)


def group_queries(group_id: str, corpus: dict) -> list[str]:
    rows = []
    for query_id, row in query_index(corpus).items():
        if row["composition_group_id"] == group_id:
            rows.append(query_id)
    return sorted(rows)


def composed_group_cost(group_id: str, allocations: dict[str, float], corpus: dict, precision: int) -> float:
    group = corpus["composition"][group_id]
    dataset_id = group["dataset_id"]
    mode = group["composition_mode"]
    values = [
        effective_epsilon(allocations[qid], dataset_id, corpus, precision)
        for qid in group_queries(group_id, corpus)
    ]
    if not values:
        return 0.0
    cost = sum(values) if mode == "sequential" else max(values)
    return round_eps(cost, precision)


def total_composed_cost(allocations: dict[str, float], corpus: dict, precision: int) -> float:
    datasets: dict[str, float] = {}
    for group_id, group in corpus["composition"].items():
        dataset_id = group["dataset_id"]
        cost = composed_group_cost(group_id, allocations, corpus, precision)
        datasets[dataset_id] = round_eps(datasets.get(dataset_id, 0.0) + cost, precision)
    return round_eps(sum(datasets.values()), precision)


def clamp_allocation(query_id: str, epsilon: float, corpus: dict) -> float:
    cap = query_cap(query_id, corpus)
    if cap is not None:
        epsilon = min(epsilon, cap)
    precision = int(corpus["policy"]["epsilon_precision"])
    return round_eps(max(0.0, epsilon), precision)


def distribute_remainder(
    allocations: dict[str, float],
    corpus: dict,
    allocatable: float,
) -> dict[str, float]:
    step = float(corpus["policy"]["allocation_step"])
    precision = int(corpus["policy"]["epsilon_precision"])
    result = dict(allocations)
    while True:
        candidates = []
        for query_id, row in query_index(corpus).items():
            req = requirement_for(query_id, corpus)
            target = float(req["target_epsilon"])
            cap = query_cap(query_id, corpus)
            current = result[query_id]
            limit = target
            if cap is not None:
                limit = min(limit, cap)
            if current + 1e-12 < limit:
                weight = float(row["utility_weight"])
                mult = sensitivity_multiplier(row["dataset_id"], corpus)
                candidates.append((-(weight / mult), query_id))
        if not candidates:
            break
        candidates.sort()
        progressed = False
        for _, query_id in candidates:
            req = requirement_for(query_id, corpus)
            target = float(req["target_epsilon"])
            cap = query_cap(query_id, corpus)
            current = result[query_id]
            limit = target
            if cap is not None:
                limit = min(limit, cap)
            if current + 1e-12 >= limit:
                continue
            trial = dict(result)
            trial[query_id] = round_eps(min(limit, current + step), precision)
            if total_composed_cost(trial, corpus, precision) > allocatable + 1e-12:
                continue
            result = trial
            progressed = True
        if not progressed:
            break
    return result


def optimize_allocations(corpus: dict, period_id: str) -> dict[str, float]:
    precision = int(corpus["policy"]["epsilon_precision"])
    period = next(row for row in corpus["budgets"] if row["period_id"] == period_id)
    allocatable = round_eps(float(period["total_epsilon_budget"]) - float(period["reserve_epsilon"]), precision)

    allocations: dict[str, float] = {}
    for query_id in sorted(query_index(corpus)):
        req = requirement_for(query_id, corpus)
        allocations[query_id] = clamp_allocation(query_id, float(req["min_epsilon"]), corpus)

    allocations = distribute_remainder(allocations, corpus, allocatable)
    return allocations


def workload_utility(workload_id: str, allocations: dict[str, float], corpus: dict) -> float:
    precision = int(corpus["policy"]["utility_precision"])
    total = 0.0
    for query in next(w for w in corpus["workloads"] if w["workload_id"] == workload_id)["queries"]:
        total += utility_contribution(allocations[query["query_id"]], query["query_id"], corpus, precision)
    return round_eps(total, precision)


def workload_floor(workload_id: str, corpus: dict) -> float:
    for row in corpus["utility"]["workload_floors"]:
        if row["workload_id"] == workload_id:
            return float(row["min_total_utility"])
    return 0.0


def build_attestation(generated_at: str, sim_clock: str, total: int) -> str:
    canonical = (
        f'{{"coverage_evaluated":{total},"coverage_total":{total},'
        f'"generated_at":"{generated_at}","sim_clock":"{sim_clock}"}}'
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def reference_allocation_report(data_dir: Path, sim_clock: str, generated_at: str, period_id: str = "2025Q2") -> dict:
    corpus = read_corpus(data_dir)
    precision = int(corpus["policy"]["epsilon_precision"])
    period = next(row for row in corpus["budgets"] if row["period_id"] == period_id)
    allocatable = round_eps(float(period["total_epsilon_budget"]) - float(period["reserve_epsilon"]), precision)
    allocations = optimize_allocations(corpus, period_id)
    total_cost = total_composed_cost(allocations, corpus, precision)
    reserve_remaining = round_eps(float(period["total_epsilon_budget"]) - total_cost, precision)

    query_rows = []
    for query_id in sorted(query_index(corpus)):
        row = query_index(corpus)[query_id]
        req = requirement_for(query_id, corpus)
        eps = allocations[query_id]
        eff = effective_epsilon(eps, row["dataset_id"], corpus, precision)
        util = utility_contribution(eps, query_id, corpus, int(corpus["policy"]["utility_precision"]))
        group = corpus["composition"][row["composition_group_id"]]
        status = "allocated"
        if eps + 1e-12 < float(req["min_epsilon"]):
            status = "under_min"
        query_rows.append(
            {
                "query_id": query_id,
                "workload_id": row["workload_id"],
                "dataset_id": row["dataset_id"],
                "composition_group_id": row["composition_group_id"],
                "epsilon_allocated": eps,
                "effective_epsilon": eff,
                "utility_contribution": util,
                "allocation_status": status,
                "evidence": sorted(
                    [
                        f"dataset:{row['dataset_id']}",
                        f"effective:{eff:.4f}",
                        f"epsilon:{eps:.4f}",
                        f"group:{row['composition_group_id']}",
                        f"mode:{group['composition_mode']}",
                        f"status:{status}",
                        f"utility:{util:.4f}",
                    ]
                ),
            }
        )

    workload_rows = []
    for workload in sorted(corpus["workloads"], key=lambda row: row["workload_id"]):
        achieved = workload_utility(workload["workload_id"], allocations, corpus)
        floor = workload_floor(workload["workload_id"], corpus)
        status = "satisfied" if achieved + 1e-12 >= floor else "under_floor"
        workload_rows.append(
            {
                "workload_id": workload["workload_id"],
                "utility_achieved": achieved,
                "min_total_utility": floor,
                "allocation_status": status,
            }
        )

    ledger_rows = []
    for group_id in sorted(corpus["composition"]):
        group = corpus["composition"][group_id]
        cost = composed_group_cost(group_id, allocations, corpus, precision)
        cap = group_cap(group_id, corpus)
        compliant = cap is None or cost + 1e-12 <= cap
        ledger_rows.append(
            {
                "dataset_id": group["dataset_id"],
                "composition_group_id": group_id,
                "composition_mode": group["composition_mode"],
                "composed_epsilon": cost,
                "regulatory_compliant": compliant,
            }
        )

    regulatory_rows = []
    for cap in sorted(corpus["regulatory"], key=lambda row: (row["scope"], row["scope_id"])):
        scope_id = cap["scope_id"]
        if cap["scope"] == "query":
            if scope_id not in allocations:
                continue
            value = allocations[scope_id]
            compliant = value + 1e-12 <= float(cap["max_epsilon"])
        else:
            value = composed_group_cost(cap["scope_id"], allocations, corpus, precision)
            compliant = value + 1e-12 <= float(cap["max_epsilon"])
        regulatory_rows.append(
            {
                "scope": cap["scope"],
                "scope_id": cap["scope_id"],
                "observed_epsilon": round_eps(value, precision),
                "max_epsilon": float(cap["max_epsilon"]),
                "compliant": compliant,
            }
        )

    query_total = len(query_rows)
    return {
        "generated_at": generated_at,
        "sim_clock": sim_clock,
        "period_id": period_id,
        "allocation_summary": {
            "workloads_planned": len(workload_rows),
            "queries_allocated": query_total,
            "allocatable_budget": allocatable,
            "total_composed_cost": total_cost,
            "reserve_remaining": reserve_remaining,
            "groups_in_ledger": len(ledger_rows),
        },
        "workload_allocations": workload_rows,
        "query_allocations": query_rows,
        "composition_ledger": ledger_rows,
        "regulatory_checks": regulatory_rows,
        "coverage": {
            "coverage_total": query_total,
            "coverage_evaluated": query_total,
        },
        "attestation": {
            "witness_hash": build_attestation(generated_at, sim_clock, query_total),
        },
    }


def row_for_query(report: dict, query_id: str) -> dict:
    return next(row for row in report["query_allocations"] if row["query_id"] == query_id)
