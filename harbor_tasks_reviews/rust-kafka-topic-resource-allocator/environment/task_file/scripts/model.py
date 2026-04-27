#!/usr/bin/env python3
"""
model.py — scoring model for rust-kafka-topic-resource-allocator.

Usage (standalone):
    python model.py <input_dir> <output_dir>

Or imported:
    from model import evaluate
    result = evaluate(input_dir, output_dir)
"""

import hashlib
import json
import os
import sys

# ---------------------------------------------------------------------------
# Constants (must match generate_data.py)
# ---------------------------------------------------------------------------

SORTED_INPUT_FILES = [
    "broker_config.json",
    "compliance.json",
    "consumer_groups.json",
    "topics.jsonl",
]

VALID_COMPRESSION_TYPES = {"NONE", "SNAPPY", "LZ4", "ZSTD"}
VALID_TIERS = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def load_jsonl(path: str) -> list:
    """Load a JSON-Lines file and return list of dicts."""
    records = []
    with open(path, "r") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"JSON parse error on line {lineno} of {path}: {e}")
    return records


def _hex_jitter(seed_str: str, half_range: float) -> float:
    """Return a deterministic jitter in [-half_range, +half_range] from sha256 of seed_str."""
    digest = hashlib.sha256(seed_str.encode()).hexdigest()
    val = int(digest[:8], 16)
    # Normalise to [0, 1) then map to [-half_range, +half_range]
    normalised = val / 0xFFFFFFFF
    return (normalised - 0.5) * 2.0 * half_range


def _util_score(u: float, low: float, high: float, penalty_factor: float = 2.0) -> float:
    """
    Score a utilisation value u against a sweet-spot [low, high].
    Below low  → ramp from 0.5 to 1.0
    In range   → 1.0
    Above high → linear drop, floored at 0.0
    Above 1.0  → 0.0
    """
    if u < low:
        return 0.5 + u / low * 0.5
    elif u <= high:
        return 1.0
    elif u <= 1.0:
        return max(0.0, 1.0 - (u - high) / (1.0 - high) * penalty_factor)
    else:
        return 0.0


# ---------------------------------------------------------------------------
# Hash verification
# ---------------------------------------------------------------------------

def _verify_input_hash(input_dir: str) -> None:
    hash_path = os.path.join(input_dir, "input_hash.sha256")
    if not os.path.exists(hash_path):
        raise FileNotFoundError(f"Missing input_hash.sha256 in {input_dir}")

    with open(hash_path, "r") as f:
        expected = f.read().strip()

    h = hashlib.sha256()
    for fname in SORTED_INPUT_FILES:
        fpath = os.path.join(input_dir, fname)
        with open(fpath, "rb") as f:
            h.update(f.read())

    actual = h.hexdigest()
    if actual != expected:
        raise ValueError(
            f"Input data hash mismatch!\n  expected: {expected}\n  actual:   {actual}\n"
            "The input files may have been modified."
        )


# ---------------------------------------------------------------------------
# Load inputs
# ---------------------------------------------------------------------------

def _load_inputs(input_dir: str) -> tuple:
    bc_path = os.path.join(input_dir, "broker_config.json")
    comp_path = os.path.join(input_dir, "compliance.json")
    cg_path = os.path.join(input_dir, "consumer_groups.json")
    topics_path = os.path.join(input_dir, "topics.jsonl")

    with open(bc_path) as f:
        broker_cfg = json.load(f)
    with open(comp_path) as f:
        compliance = json.load(f)
    with open(cg_path) as f:
        consumer_groups = json.load(f)
    topics = load_jsonl(topics_path)

    return broker_cfg, compliance, consumer_groups, topics


# ---------------------------------------------------------------------------
# Load outputs
# ---------------------------------------------------------------------------

def _load_outputs(output_dir: str) -> tuple:
    tc_path = os.path.join(output_dir, "topic_configurations.jsonl")
    summary_path = os.path.join(output_dir, "allocation_summary.json")

    if not os.path.exists(tc_path):
        raise FileNotFoundError(f"Missing output file: {tc_path}")
    if not os.path.exists(summary_path):
        raise FileNotFoundError(f"Missing output file: {summary_path}")

    topic_cfgs = load_jsonl(tc_path)

    with open(summary_path) as f:
        summary = json.load(f)

    return topic_cfgs, summary


# ---------------------------------------------------------------------------
# Hard-constraint checks
# ---------------------------------------------------------------------------

def _check_hard_constraints(
    topic_cfgs: list,
    topic_map: dict,
    broker_cfg: dict,
) -> dict | None:
    """Return a penalty dict if any hard constraint is violated, else None."""

    broker_count = broker_cfg["broker_count"]
    max_part_per_broker = broker_cfg["max_partitions_per_broker"]
    total_disk_budget = broker_cfg["total_disk_budget_gb"]
    max_total_partitions = broker_count * max_part_per_broker  # 2400

    total_partitions = 0
    total_disk_used = 0.0

    for cfg in topic_cfgs:
        tid = cfg.get("topic_id", "")
        pc = cfg.get("partition_count")
        rf = cfg.get("replication_factor")
        ret_gb = cfg.get("retention_bytes_gb")
        comp = cfg.get("compression_type", "")
        priority = cfg.get("priority_tier", "")

        # --- Field validation ---
        if pc is None or not isinstance(pc, int) or not (1 <= pc <= 64):
            return {
                "total_score": 0.0,
                "penalty": f"partition_count out of range [1,64] for topic {tid}: {pc}",
            }

        if rf is None or not isinstance(rf, int):
            return {
                "total_score": 0.0,
                "penalty": f"replication_factor missing or not int for topic {tid}",
            }

        if comp not in VALID_COMPRESSION_TYPES:
            return {
                "total_score": 0.0,
                "penalty": f"Invalid compression_type '{comp}' for topic {tid}",
            }

        if priority not in VALID_TIERS:
            return {
                "total_score": 0.0,
                "penalty": f"Invalid priority_tier '{priority}' for topic {tid}",
            }

        # --- Constraint 1: CRITICAL topics need replication_factor >= 2 ---
        input_topic = topic_map.get(tid, {})
        if input_topic.get("consumer_group_tier") == "CRITICAL" and rf < 2:
            return {
                "total_score": 0.0,
                "penalty": (
                    f"CRITICAL topic {tid} has replication_factor={rf} < 2"
                ),
            }

        # --- Constraint 3: replication_factor <= broker_count ---
        if rf > broker_count:
            return {
                "total_score": 0.0,
                "penalty": (
                    f"replication_factor={rf} exceeds broker_count={broker_count} "
                    f"for topic {tid}"
                ),
            }

        total_partitions += pc
        total_disk_used += ret_gb * rf

    # --- Constraint 2: Total partitions ---
    if total_partitions > max_total_partitions:
        return {
            "total_score": 0.0,
            "penalty": (
                f"Total partitions {total_partitions} exceeds "
                f"broker_count × max_partitions_per_broker = {max_total_partitions}"
            ),
        }

    # --- Constraint 4: Disk budget (allow up to 10% over) ---
    if total_disk_used > total_disk_budget * 1.10:
        return {
            "total_score": 0.0,
            "penalty": (
                f"Total disk usage {total_disk_used:.1f} GB exceeds budget "
                f"{total_disk_budget * 1.10:.1f} GB (110% of {total_disk_budget} GB)"
            ),
        }

    return None


# ---------------------------------------------------------------------------
# Scoring functions
# ---------------------------------------------------------------------------

def _score_throughput(
    topic_cfgs: list,
    topic_map: dict,
    compression_cpu_cost: dict,
) -> float:
    """Weight 0.28 — hash-jittered capacity vs demand ratio."""
    weighted_sum = 0.0
    total_weight = 0.0

    cfg_map = {c["topic_id"]: c for c in topic_cfgs}

    for tid, inp in topic_map.items():
        cfg = cfg_map.get(tid)
        if cfg is None:
            continue

        pc = cfg["partition_count"]
        comp = cfg["compression_type"]
        required = inp["producer_rate_mbps"] * inp["peak_multiplier"]

        processing_factor = 1.0 + compression_cpu_cost.get(comp, 0.0) / 10.0
        capacity = pc * 100.0 / processing_factor

        ratio = capacity / max(required, 1e-9)

        jitter = _hex_jitter(
            f"{tid}|{pc}|{comp}",
            half_range=0.08,
        )
        effective_ratio = ratio * (1.0 + jitter)

        if effective_ratio >= 1.0:
            topic_score = 1.0
        elif effective_ratio >= 0.7:
            topic_score = (effective_ratio - 0.7) / 0.3
        else:
            topic_score = 0.0

        weight = required  # proportional to throughput demand
        weighted_sum += topic_score * weight
        total_weight += weight

    if total_weight == 0:
        return 0.0
    return weighted_sum / total_weight


def _score_lag_compliance(
    topic_cfgs: list,
    topic_map: dict,
    consumer_groups: list,
) -> float:
    """Weight 0.22 — group-level capacity vs required throughput with lag jitter."""
    cfg_map = {c["topic_id"]: c for c in topic_cfgs}

    tier_weight = {"CRITICAL": 4.0, "HIGH": 2.0, "MEDIUM": 1.0, "LOW": 0.5}

    weighted_sum = 0.0
    total_weight = 0.0

    for grp in consumer_groups:
        gid = grp["group_id"]
        tier = grp["tier"]

        # Topics belonging to this group
        group_topics = [inp for inp in topic_map.values() if inp["consumer_group_id"] == gid]
        if not group_topics:
            continue

        group_partition_total = sum(
            cfg_map[inp["topic_id"]]["partition_count"]
            for inp in group_topics
            if inp["topic_id"] in cfg_map
        )
        group_throughput_capacity = group_partition_total * 80.0
        group_required_throughput = sum(inp["producer_rate_mbps"] for inp in group_topics)

        capacity_ratio = group_throughput_capacity / max(1.0, group_required_throughput)

        jitter = _hex_jitter(
            f"{gid}{group_partition_total}",
            half_range=0.1,
        )
        effective_ratio = capacity_ratio * (1.0 + jitter)

        if effective_ratio >= 1.0:
            lag_score = 1.0
        elif effective_ratio >= 0.7:
            lag_score = (effective_ratio - 0.7) / 0.3
        else:
            lag_score = 0.0

        # Weight by average lag sensitivity of the group's topics
        avg_sensitivity = sum(inp["avg_lag_sensitivity"] for inp in group_topics) / len(group_topics)
        weight = avg_sensitivity * tier_weight.get(tier, 1.0)

        weighted_sum += lag_score * weight
        total_weight += weight

    if total_weight == 0:
        return 0.0
    return weighted_sum / total_weight


def _score_resource_efficiency(
    topic_cfgs: list,
    topic_map: dict,
    broker_cfg: dict,
) -> float:
    """Weight 0.15 — disk and CPU utilisation sweet-spot."""
    total_disk_budget = broker_cfg["total_disk_budget_gb"]
    total_cpu_budget = broker_cfg["total_compression_cpu_budget"]
    cpu_cost = broker_cfg["compression_cpu_cost"]

    cfg_map = {c["topic_id"]: c for c in topic_cfgs}

    total_disk_used = 0.0
    total_cpu_used = 0.0

    for tid, inp in topic_map.items():
        cfg = cfg_map.get(tid)
        if cfg is None:
            continue
        total_disk_used += cfg["retention_bytes_gb"] * cfg["replication_factor"]
        total_cpu_used += inp["producer_rate_mbps"] * cpu_cost.get(cfg["compression_type"], 0.0) / 1000.0

    disk_utilization = total_disk_used / max(total_disk_budget, 1e-9)
    cpu_utilization = total_cpu_used / max(total_cpu_budget, 1e-9)

    disk_score = _util_score(disk_utilization, 0.55, 0.85, penalty_factor=2.0)
    cpu_score = _util_score(cpu_utilization, 0.40, 0.80, penalty_factor=3.0)

    return (disk_score + cpu_score) / 2.0, disk_utilization, cpu_utilization


def _score_retention_compliance(
    topic_cfgs: list,
    topic_map: dict,
) -> float:
    """Weight 0.18 — actual vs required retention days, hash-jittered."""
    cfg_map = {c["topic_id"]: c for c in topic_cfgs}
    tier_weight = {"CRITICAL": 4.0, "HIGH": 2.0, "MEDIUM": 1.0, "LOW": 0.5}

    weighted_sum = 0.0
    total_weight = 0.0

    for tid, inp in topic_map.items():
        cfg = cfg_map.get(tid)
        if cfg is None:
            continue

        ret_gb = cfg["retention_bytes_gb"]
        rate_mbps = inp["producer_rate_mbps"]
        required_days = inp["retention_days_required"]
        tier = inp["consumer_group_tier"]

        # Approximate actual retention in days
        # retention_bytes_gb × 1024 (→MB) / rate_mbps (MB/s = Mb/s, 1 MB = 8 Mb)
        # actual seconds = ret_gb * 1024 * 8 / rate_mbps  (Mbps cancels)
        actual_retention_days = (
            ret_gb * 1024.0 / max(1.0, rate_mbps) * 8.0 / 86400.0 * 1000.0
        )

        ratio = actual_retention_days / max(required_days, 1e-9)

        jitter_seed = f"{tid}|retention|{str(ret_gb)[:6]}"
        jitter = _hex_jitter(jitter_seed, half_range=0.05)

        topic_score = min(1.0, max(0.0, ratio * (1.0 + jitter)))

        weight = tier_weight.get(tier, 1.0)
        weighted_sum += topic_score * weight
        total_weight += weight

    if total_weight == 0:
        return 0.0
    return weighted_sum / total_weight


def _score_partition_balance(
    topic_cfgs: list,
    broker_cfg: dict,
) -> float:
    """Weight 0.17 — overall partition distribution balance.

    Uses raw partition count (not replica count) for the utilisation ratio,
    since max_partitions_per_broker is the per-broker leader limit, not a
    replica limit.  Heavy-topic penalty discourages concentrating all load
    into a handful of very large topics.
    """
    broker_count = broker_cfg["broker_count"]
    max_per_broker = broker_cfg["max_partitions_per_broker"]

    # Raw partition count determines leader distribution across brokers
    total_partitions = sum(c["partition_count"] for c in topic_cfgs)
    # balance_ratio: fraction of total broker partition capacity used
    balance_ratio = total_partitions / (broker_count * max_per_broker)

    heavy_topics = sum(1 for c in topic_cfgs if c["partition_count"] > 32)
    heavy_penalty = (heavy_topics / max(len(topic_cfgs), 1)) * 0.5

    balance_score = 1.0 - max(0.0, balance_ratio - 0.60) * 3.0 - heavy_penalty
    return max(0.0, balance_score)


# ---------------------------------------------------------------------------
# Portfolio quality adjustments
# ---------------------------------------------------------------------------

def _apply_portfolio_adjustments(score: float, topic_cfgs: list) -> float:
    n = len(topic_cfgs)
    if n == 0:
        return score

    comp_types = [c["compression_type"] for c in topic_cfgs]
    rf_values = [c["replication_factor"] for c in topic_cfgs]
    pc_values = [c["partition_count"] for c in topic_cfgs]

    # Fewer than 120 topics with non-NONE compression
    non_none_count = sum(1 for ct in comp_types if ct != "NONE")
    if non_none_count < 120:
        score *= 0.85

    # All topics same compression type → anti-uniformity penalty
    if len(set(comp_types)) == 1:
        score *= 0.82

    # All topics same replication factor
    if len(set(rf_values)) == 1:
        score *= 0.88

    # All topics partition_count == 1
    if all(pc == 1 for pc in pc_values):
        score *= 0.70

    return score


# ---------------------------------------------------------------------------
# Main evaluate function
# ---------------------------------------------------------------------------

def evaluate(input_dir: str, output_dir: str) -> dict:
    # 1. Verify input hash
    _verify_input_hash(input_dir)

    # 2. Load inputs
    broker_cfg, compliance, consumer_groups, topics = _load_inputs(input_dir)

    # Build fast lookup
    topic_map = {t["topic_id"]: t for t in topics}
    compression_cpu_cost = broker_cfg["compression_cpu_cost"]

    # 3. Load outputs
    try:
        topic_cfgs, summary = _load_outputs(output_dir)
    except FileNotFoundError as e:
        return {"total_score": 0.0, "penalty": str(e)}

    if len(topic_cfgs) != len(topics):
        return {
            "total_score": 0.0,
            "penalty": (
                f"Expected {len(topics)} topic configurations, "
                f"got {len(topic_cfgs)}"
            ),
        }

    # 4. Hard constraints
    penalty = _check_hard_constraints(topic_cfgs, topic_map, broker_cfg)
    if penalty is not None:
        return penalty

    # 5. Compute sub-scores
    throughput_score = _score_throughput(topic_cfgs, topic_map, compression_cpu_cost)
    lag_score = _score_lag_compliance(topic_cfgs, topic_map, consumer_groups)
    eff_result = _score_resource_efficiency(topic_cfgs, topic_map, broker_cfg)
    efficiency_score, disk_util, cpu_util = eff_result
    retention_score = _score_retention_compliance(topic_cfgs, topic_map)
    balance_score = _score_partition_balance(topic_cfgs, broker_cfg)

    # 6. Composite score
    total_score = (
        0.28 * throughput_score
        + 0.22 * lag_score
        + 0.15 * efficiency_score
        + 0.18 * retention_score
        + 0.17 * balance_score
    )

    # 7. Portfolio quality adjustments
    total_score = _apply_portfolio_adjustments(total_score, topic_cfgs)

    # 8. Clamp to [0, 1]
    total_score = max(0.0, min(1.0, total_score))

    # 9. Compute reporting metrics
    total_partitions = sum(c["partition_count"] for c in topic_cfgs)
    total_disk_gb = sum(c["retention_bytes_gb"] * c["replication_factor"] for c in topic_cfgs)
    critical_count = sum(
        1 for t in topics if t.get("consumer_group_tier") == "CRITICAL"
    )

    return {
        "total_score": round(total_score, 6),
        "throughput_score": round(throughput_score, 6),
        "lag_compliance_score": round(lag_score, 6),
        "resource_efficiency_score": round(efficiency_score, 6),
        "retention_compliance_score": round(retention_score, 6),
        "partition_balance_score": round(balance_score, 6),
        "total_partitions": total_partitions,
        "total_disk_gb": round(total_disk_gb, 3),
        "disk_utilization": round(disk_util, 6),
        "compression_cpu_utilization": round(cpu_util, 6),
        "critical_topics_count": critical_count,
        "n_topics_configured": len(topic_cfgs),
    }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(f"Usage: {sys.argv[0]} <input_dir> <output_dir>", file=sys.stderr)
        sys.exit(1)

    input_dir = sys.argv[1]
    output_dir = sys.argv[2]

    try:
        result = evaluate(input_dir, output_dir)
    except Exception as exc:
        print(json.dumps({"total_score": 0.0, "error": str(exc)}, indent=2))
        sys.exit(1)

    print(json.dumps(result, indent=2))
