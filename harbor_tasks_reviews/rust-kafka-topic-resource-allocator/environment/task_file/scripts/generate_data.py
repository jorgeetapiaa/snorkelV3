#!/usr/bin/env python3
"""
generate_data.py — deterministic data generator for rust-kafka-topic-resource-allocator.
Writes all input files to OUTPUT_DIR (default: /app/task_file/input_data).
Usage: python generate_data.py [output_dir]
"""

import hashlib
import json
import math
import os
import random
import sys

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SEED = 42
NUM_TOPICS = 300
NUM_GROUPS = 40

TIER_GROUPS = {
    "CRITICAL": list(range(1, 9)),    # cg_01 .. cg_08
    "HIGH":     list(range(9, 21)),   # cg_09 .. cg_20
    "MEDIUM":   list(range(21, 33)),  # cg_21 .. cg_32
    "LOW":      list(range(33, 41)),  # cg_33 .. cg_40
}

BROKER_CONFIG = {
    "total_disk_budget_gb": 8000,
    "total_compression_cpu_budget": 180,
    "broker_count": 12,
    "max_partitions_per_broker": 200,
    "replication_overhead_factor": 0.12,
    "compression_cpu_cost": {
        "NONE":   0.0,
        "SNAPPY": 0.8,
        "LZ4":    1.5,
        "ZSTD":   3.2,
    },
}

COMPLIANCE = {
    "critical_min_replication_factor": 2,
    "max_total_partitions": 1800,
    "min_throughput_efficiency": 0.72,
    "max_partition_imbalance_ratio": 1.5,
    "max_compression_cpu_utilization": 0.85,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def group_id_str(n: int) -> str:
    return f"cg_{n:02d}"


def group_tier(n: int) -> str:
    for tier, ids in TIER_GROUPS.items():
        if n in ids:
            return tier
    raise ValueError(f"Unknown group number {n}")


def lognormal_in_range(rng: random.Random, lo: float, hi: float) -> float:
    """Draw a lognormal sample clipped to [lo, hi]."""
    mid = (lo + hi) / 2.0
    sigma = 0.6
    mu = math.log(max(mid, 1e-9))
    for _ in range(50):
        v = rng.lognormvariate(mu, sigma)
        if lo <= v <= hi:
            return round(v, 4)
    return round(rng.uniform(lo, hi), 4)


# ---------------------------------------------------------------------------
# Generate consumer_groups.json
# ---------------------------------------------------------------------------

def generate_consumer_groups(rng: random.Random) -> list:
    groups = []
    lag_sla = {"CRITICAL": (5, 30), "HIGH": (30, 120), "MEDIUM": (120, 600), "LOW": (600, 3600)}
    min_tput = {"CRITICAL": (100, 500), "HIGH": (20, 100), "MEDIUM": (5, 30), "LOW": (0.5, 5)}

    for tier, ids in TIER_GROUPS.items():
        for n in ids:
            lo_lag, hi_lag = lag_sla[tier]
            lo_tp, hi_tp = min_tput[tier]
            groups.append({
                "group_id": group_id_str(n),
                "tier": tier,
                "lag_sla_seconds": rng.randint(lo_lag, hi_lag),
                "min_throughput_mbps": round(rng.uniform(lo_tp, hi_tp), 3),
            })

    # Sort by group number for determinism
    groups.sort(key=lambda g: int(g["group_id"].split("_")[1]))
    return groups


# ---------------------------------------------------------------------------
# Generate topics.jsonl
# ---------------------------------------------------------------------------

def generate_topics(rng: random.Random, groups: list) -> list:
    # Build assignment table: distribute 300 topics across 40 groups.
    # Each group gets base 6 topics; remaining 60 go to CRITICAL groups (extra 1-2 each).
    group_assignment = []
    per_group = {}

    base = NUM_TOPICS // NUM_GROUPS  # 7 (300 // 40 = 7 remainder 20)
    remainder = NUM_TOPICS - base * NUM_GROUPS  # 20

    all_group_ids = [g["group_id"] for g in groups]

    # Start with base allocation
    for gid in all_group_ids:
        per_group[gid] = base

    # Give remainder slots preferentially to CRITICAL, then HIGH groups
    priority_gids = (
        [g["group_id"] for g in groups if g["tier"] == "CRITICAL"] +
        [g["group_id"] for g in groups if g["tier"] == "HIGH"]
    )
    for i in range(remainder):
        per_group[priority_gids[i % len(priority_gids)]] += 1

    # Build flat list of group_id assignments in order
    for gid in all_group_ids:
        group_assignment.extend([gid] * per_group[gid])

    # Shuffle slightly but deterministically so topics aren't purely block-ordered
    rng.shuffle(group_assignment)

    # Map group_id → tier
    tier_map = {g["group_id"]: g["tier"] for g in groups}

    # Rate ranges by tier
    rate_range = {
        "CRITICAL": (50.0, 500.0),
        "HIGH":     (10.0, 200.0),
        "MEDIUM":   (2.0,  80.0),
        "LOW":      (0.1,  20.0),
    }
    lag_sens_range = {
        "CRITICAL": (0.7, 1.0),
        "HIGH":     (0.4, 0.8),
        "MEDIUM":   (0.2, 0.6),
        "LOW":      (0.0, 0.3),
    }
    retention_range = {
        "CRITICAL": (7,  30),
        "HIGH":     (3,  14),
        "MEDIUM":   (1,  7),
        "LOW":      (1,  3),
    }
    peak_range = {
        "CRITICAL": (2.0, 4.0),
        "HIGH":     (1.5, 3.0),
        "MEDIUM":   (1.2, 2.5),
        "LOW":      (1.2, 2.0),
    }

    # Pre-select 15% of topics as compacted
    compacted_indices = set(rng.sample(range(NUM_TOPICS), int(NUM_TOPICS * 0.15)))

    topics = []
    for i in range(NUM_TOPICS):
        tid = f"topic_{i+1:03d}"
        gid = group_assignment[i]
        tier = tier_map[gid]

        lo_r, hi_r = rate_range[tier]
        producer_rate = lognormal_in_range(rng, lo_r, hi_r)

        lo_lag, hi_lag = lag_sens_range[tier]
        lag_sens = round(rng.uniform(lo_lag, hi_lag), 4)

        lo_ret, hi_ret = retention_range[tier]
        retention_days = rng.randint(lo_ret, hi_ret)

        lo_pk, hi_pk = peak_range[tier]
        peak_mult = round(rng.uniform(lo_pk, hi_pk), 4)

        topics.append({
            "topic_id": tid,
            "consumer_group_id": gid,
            "consumer_group_tier": tier,
            "producer_rate_mbps": producer_rate,
            "message_size_bytes": rng.randint(100, 65536),
            "is_compacted": i in compacted_indices,
            "avg_lag_sensitivity": lag_sens,
            "retention_days_required": retention_days,
            "peak_multiplier": peak_mult,
            "base_data_rate_gbps": round(producer_rate / 8000.0, 8),
        })

    return topics


# ---------------------------------------------------------------------------
# Hash
# ---------------------------------------------------------------------------

def compute_hash(out_dir: str) -> str:
    files_ordered = [
        "broker_config.json",
        "compliance.json",
        "consumer_groups.json",
        "topics.jsonl",
    ]
    h = hashlib.sha256()
    for fname in files_ordered:
        fpath = os.path.join(out_dir, fname)
        with open(fpath, "rb") as f:
            h.update(f.read())
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "/app/task_file/input_data"
    os.makedirs(out_dir, exist_ok=True)

    rng = random.Random(SEED)

    # 1. consumer_groups.json
    groups = generate_consumer_groups(rng)
    cg_path = os.path.join(out_dir, "consumer_groups.json")
    with open(cg_path, "w") as f:
        json.dump(groups, f, indent=2)
    print(f"Wrote {cg_path} ({len(groups)} groups)")

    # 2. topics.jsonl
    topics = generate_topics(rng, groups)
    topics_path = os.path.join(out_dir, "topics.jsonl")
    with open(topics_path, "w") as f:
        for t in topics:
            f.write(json.dumps(t) + "\n")
    print(f"Wrote {topics_path} ({len(topics)} topics)")

    # 3. broker_config.json
    bc_path = os.path.join(out_dir, "broker_config.json")
    with open(bc_path, "w") as f:
        json.dump(BROKER_CONFIG, f, indent=2)
    print(f"Wrote {bc_path}")

    # 4. compliance.json
    comp_path = os.path.join(out_dir, "compliance.json")
    with open(comp_path, "w") as f:
        json.dump(COMPLIANCE, f, indent=2)
    print(f"Wrote {comp_path}")

    # 5. input_hash.sha256
    digest = compute_hash(out_dir)
    hash_path = os.path.join(out_dir, "input_hash.sha256")
    with open(hash_path, "w") as f:
        f.write(digest + "\n")
    print(f"Wrote {hash_path}  [{digest}]")


if __name__ == "__main__":
    main()
