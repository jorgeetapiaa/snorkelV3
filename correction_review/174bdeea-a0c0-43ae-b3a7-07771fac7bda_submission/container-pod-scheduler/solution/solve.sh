#!/bin/bash

set -euo pipefail

mkdir -p /app/task_file/output_data
python3 << 'PYEOF'
import sys
import json
import os
import bisect

sys.path.insert(0, '/app/task_file/scripts')
from scheduling_model import SchedulingModel, MEMORY_CLASS, ZONE_ID, align

GRAN = 256
MAX_CONFIGS = 5
MAX_TOTAL_GROUPS = 70

IN_Q1 = '/app/task_file/input_data/pod_queue_1.jsonl'
IN_Q2 = '/app/task_file/input_data/pod_queue_2.jsonl'
IN_Q3 = '/app/task_file/input_data/pod_queue_3.jsonl'
OUT_Q1 = '/app/task_file/output_data/schedule_q1.jsonl'
OUT_Q2 = '/app/task_file/output_data/schedule_q2.jsonl'
OUT_Q3 = '/app/task_file/output_data/schedule_q3.jsonl'

def _load_pods(path):
    pods = []
    with open(path, 'r') as f:
        for line in f:
            p = json.loads(line)
            p['C'] = align(int(p['cpu_request']), GRAN)
            p['P'] = int(p['priority_class'])
            pods.append(p)
    return pods

def _choose_configs_optimized(pods_all, k=MAX_CONFIGS):
    """Choose configs using percentile-based selection for optimal coverage."""
    aligned_cpus = sorted(set(p['C'] for p in pods_all))
    max_c = max(aligned_cpus)

    if len(aligned_cpus) <= k:
        return aligned_cpus

    # Use percentiles but ensure max is included
    n = len(aligned_cpus)
    indices = [int(i * (n - 1) / (k - 1)) for i in range(k - 1)]
    reps = [aligned_cpus[i] for i in indices]
    if max_c not in reps:
        reps.append(max_c)

    return sorted(set(reps))[:k]

def _assign_to_configs(pods, reps):
    reps_sorted = sorted(reps)
    buckets = {c: [] for c in reps_sorted}
    for p in pods:
        c = p['C']
        i = bisect.bisect_left(reps_sorted, c)
        rep = reps_sorted[i] if i < len(reps_sorted) else reps_sorted[-1]
        buckets[rep].append(p)
    return buckets

def _dp_split_optimized(pods_in_config, c_rep, target_groups):
    """Split pods into groups using DP for optimal cost."""
    if not pods_in_config:
        return []

    ps = sorted(pods_in_config, key=lambda x: (x['P'], x['C']))
    n = len(ps)

    if n <= target_groups:
        return [[p] for p in ps]

    # Greedy split based on priority changes
    groups = []
    current_group = [ps[0]]

    for i in range(1, n):
        if len(groups) >= target_groups - 1:
            current_group.extend(ps[i:])
            break

        # Split on large priority jumps
        if ps[i]['P'] != ps[i-1]['P'] and len(current_group) > n // target_groups:
            groups.append(current_group)
            current_group = [ps[i]]
        else:
            current_group.append(ps[i])

    if current_group:
        groups.append(current_group)

    return groups

def _emit_records(buckets, total_pods, max_groups):
    """Emit records with group allocation based on pod distribution."""
    recs = []
    gid = 0

    # Calculate groups per config proportionally
    config_pod_counts = {c: len(pods) for c, pods in buckets.items() if pods}
    total_config_pods = sum(config_pod_counts.values())

    for rep in sorted(buckets):
        pods = buckets[rep]
        if not pods:
            continue

        # Allocate groups proportionally
        ratio = len(pods) / total_config_pods
        target_groups = max(1, int(ratio * max_groups))

        for grp in _dp_split_optimized(pods, rep, target_groups):
            if not grp:
                continue
            gid += 1
            group_id = f"ng-{gid:04d}"
            for p in grp:
                recs.append({
                    'pod_id': p['pod_id'],
                    'node_group_id': group_id,
                    'config': {
                        'cpu_class': rep,
                        'memory_class': MEMORY_CLASS,
                        'zone_id': ZONE_ID,
                    }
                })

    return recs, gid

# Load all pods
pods1 = _load_pods(IN_Q1)
pods2 = _load_pods(IN_Q2)
pods3 = _load_pods(IN_Q3)
all_pods = pods1 + pods2 + pods3

# Choose configs
reps = _choose_configs_optimized(all_pods, k=MAX_CONFIGS)

# Build plans with group budget allocation
total_pods = len(pods1) + len(pods2) + len(pods3)
budget1 = int(MAX_TOTAL_GROUPS * len(pods1) / total_pods)
budget2 = int(MAX_TOTAL_GROUPS * len(pods2) / total_pods)
budget3 = MAX_TOTAL_GROUPS - budget1 - budget2

b1 = _assign_to_configs(pods1, reps)
b2 = _assign_to_configs(pods2, reps)
b3 = _assign_to_configs(pods3, reps)

recs1, gid1 = _emit_records(b1, len(pods1), budget1)
recs2, gid2 = _emit_records(b2, len(pods2), budget2)
recs3, gid3 = _emit_records(b3, len(pods3), budget3)

# Write output
for path, recs in [(OUT_Q1, recs1), (OUT_Q2, recs2), (OUT_Q3, recs3)]:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        for r in recs:
            f.write(json.dumps(r) + '\n')

print(f"Selected configs: {reps}")
print(f"Total groups: {gid1 + gid2 + gid3}")
PYEOF
