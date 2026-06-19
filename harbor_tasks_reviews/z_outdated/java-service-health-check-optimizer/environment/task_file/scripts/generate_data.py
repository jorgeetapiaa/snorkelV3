#!/usr/bin/env python3
"""Generate deterministic input data for java-service-health-check-optimizer."""
import json
import math
import random
import hashlib
import sys
from pathlib import Path

random.seed(4242)

N_GROUPS = 35
N_PER_GROUP = 8
N_SERVICES = N_GROUPS * N_PER_GROUP  # 280

services = []
for grp in range(1, N_GROUPS + 1):
    group_id = f"grp_{grp:02d}"
    grp_base_ms = math.exp(random.uniform(2.5, 6.5))  # 12–660 ms base
    grp_critical_prob = random.uniform(0.10, 0.35)

    for idx in range(1, N_PER_GROUP + 1):
        svc_num = (grp - 1) * N_PER_GROUP + idx
        service_id = f"svc_{svc_num:03d}"

        avg_response_ms = grp_base_ms * random.uniform(0.4, 2.8)
        avg_response_ms = round(max(8.0, min(8000.0, avg_response_ms)), 1)

        failure_rate_percent = round(random.betavariate(1.3, 9.0) * 25.0, 2)

        # log-normal traffic, 1–500 rps
        traffic_rps = round(math.exp(random.uniform(0.0, 6.2)), 1)
        traffic_rps = max(0.5, min(500.0, traffic_rps))

        is_mission_critical = random.random() < grp_critical_prob

        downstream_count = random.randint(0, 18)

        restart_cost = round(random.uniform(1.0, 10.0), 1)
        if is_mission_critical:
            restart_cost = round(max(5.5, restart_cost), 1)

        services.append({
            "service_id": service_id,
            "group_id": group_id,
            "avg_response_time_ms": avg_response_ms,
            "failure_rate_percent": failure_rate_percent,
            "is_mission_critical": is_mission_critical,
            "traffic_volume_rps": traffic_rps,
            "restart_cost_score": restart_cost,
            "downstream_services_count": downstream_count,
        })

cluster_config = {
    "max_check_rps": 28.0,
    "max_critical_class_count": 90,
    "valid_health_classes": ["critical", "important", "normal", "best_effort"],
    "min_check_interval_sec": 5,
    "max_check_interval_sec": 300,
    "min_check_timeout_sec": 1,
    "max_check_timeout_sec": 60,
    "min_failure_threshold": 1,
    "max_failure_threshold": 10,
}

sla_config = {
    "critical_max_interval_sec": 30,
    "important_max_interval_sec": 60,
    "critical_min_failure_threshold": 2,
    "min_timeout_response_ratio": 1.15,
}

out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/app/task_file/input_data")
out_dir.mkdir(parents=True, exist_ok=True)

services_path = out_dir / "services.jsonl"
with open(services_path, "w") as f:
    for svc in services:
        f.write(json.dumps(svc) + "\n")

with open(out_dir / "cluster_config.json", "w") as f:
    json.dump(cluster_config, f, indent=2)

with open(out_dir / "sla_config.json", "w") as f:
    json.dump(sla_config, f, indent=2)

# Write input hash for test integrity check
def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

hashes = {
    "services.jsonl": sha256_file(out_dir / "services.jsonl"),
    "cluster_config.json": sha256_file(out_dir / "cluster_config.json"),
    "sla_config.json": sha256_file(out_dir / "sla_config.json"),
}
with open(out_dir / "input_hash.json", "w") as f:
    json.dump(hashes, f, indent=2)

print(f"Generated {len(services)} services in {out_dir}")
print(json.dumps(hashes, indent=2))
