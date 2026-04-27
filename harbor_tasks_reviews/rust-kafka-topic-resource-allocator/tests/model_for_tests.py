"""Test-time scoring wrapper for rust-kafka-topic-resource-allocator.

Applies a haircut and four gates stricter than model.py.

Gate A (x0.70): >5% of CRITICAL and HIGH consumer-group topics use compression_type="NONE"
    — production Kafka clusters require compression for high-throughput tiers
Gate B (x0.73): disk_utilization < 0.50
    — retention so low that SLA cannot be met even with minimal load
Gate C (x0.75): >5% of CRITICAL consumer_group_tier topics assigned priority_tier != "CRITICAL"
    — tier alignment is mandatory for SLA routing
Gate D (x0.0): >10% of CRITICAL+HIGH topics have actual_retention_days < required_retention_days * 0.78
    — retention must be computed per-topic using each topic's producer_rate_mbps;
      agents that assign tier-based flat retention fail for high-throughput topics

HAIRCUT: 0.87
"""

import os
import sys

sys.path.insert(0, "/app/task_file/scripts")
from model import evaluate as _base_evaluate, load_jsonl

_HAIRCUT = 0.87
_GATE_A_FACTOR = 0.70
_GATE_B_FACTOR = 0.73
_GATE_C_FACTOR = 0.75
_GATE_D_FACTOR = 0.0


def _gate_a_high_tier_compression(plan_map, topics):
    """Gate A: CRITICAL and HIGH topics must use compression."""
    target = [t for t in topics if t["consumer_group_tier"] in ("CRITICAL", "HIGH")]
    if not target:
        return 1.0
    none_count = sum(
        1 for t in target
        if plan_map.get(t["topic_id"], {}).get("compression_type") == "NONE"
    )
    ratio = none_count / len(target)
    return _GATE_A_FACTOR if ratio > 0.05 else 1.0


def _gate_b_disk_underutilization(result):
    """Gate B: disk_utilization must be >= 0.50."""
    disk_util = result.get("disk_utilization", 0.0)
    return _GATE_B_FACTOR if disk_util < 0.50 else 1.0


def _gate_c_critical_tier_alignment(plan_map, topics):
    """Gate C: CRITICAL consumer group topics must have priority_tier=CRITICAL."""
    critical_topics = [t for t in topics if t["consumer_group_tier"] == "CRITICAL"]
    if not critical_topics:
        return 1.0
    misaligned = sum(
        1 for t in critical_topics
        if plan_map.get(t["topic_id"], {}).get("priority_tier") != "CRITICAL"
    )
    ratio = misaligned / len(critical_topics)
    return _GATE_C_FACTOR if ratio > 0.05 else 1.0


def _gate_d_retention_coverage(plan_map, topics):
    """Gate D: CRITICAL and HIGH topics must meet 78% of required retention days.

    Uses the same formula as model.py _score_retention_compliance:
        actual_days = ret_gb * 1024 / rate_mbps * 8 / 86400 * 1000

    Agents using tier-based flat retention fail for high-throughput topics where
    the required storage is proportional to producer_rate_mbps. Only per-topic
    calculation derived from model.py's retention formula passes this gate.
    """
    target = [t for t in topics if t["consumer_group_tier"] in ("CRITICAL", "HIGH")]
    if not target:
        return 1.0

    violations = 0
    for t in target:
        tid = t["topic_id"]
        cfg = plan_map.get(tid, {})
        ret_gb = cfg.get("retention_bytes_gb", 0.0)
        rate = max(1.0, float(t["producer_rate_mbps"]))
        required_days = float(t["retention_days_required"])

        # Same formula as model.py
        actual_days = ret_gb * 1024.0 / rate * 8.0 / 86400.0 * 1000.0

        if actual_days < required_days * 0.78:
            violations += 1

    ratio = violations / len(target)
    return _GATE_D_FACTOR if ratio > 0.10 else 1.0


def evaluate(input_dir, output_dir):
    result = _base_evaluate(input_dir, output_dir)
    if result.get("error") or result.get("penalty"):
        return result
    if result["total_score"] <= 0:
        return result

    try:
        topics = load_jsonl(os.path.join(input_dir, "topics.jsonl"))
        cfgs = load_jsonl(os.path.join(output_dir, "topic_configurations.jsonl"))
        plan_map = {c["topic_id"]: c for c in cfgs}
    except Exception as ex:
        return {"error": str(ex), "total_score": 0.0}

    gate_a = _gate_a_high_tier_compression(plan_map, topics)
    gate_b = _gate_b_disk_underutilization(result)
    gate_c = _gate_c_critical_tier_alignment(plan_map, topics)
    gate_d = _gate_d_retention_coverage(plan_map, topics)

    adj = result["total_score"] * _HAIRCUT * gate_a * gate_b * gate_c * gate_d
    result["total_score"] = round(max(0.0, min(1.0, adj)), 4)
    return result
