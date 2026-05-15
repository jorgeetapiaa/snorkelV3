"""
Distributed Lease Duration Optimizer - Scoring Model

This module contains all scoring logic for evaluating lease configurations.
The scoring uses multiple competing objectives that must be balanced:
- Failure detection speed (shorter leases)
- Renewal efficiency (fewer renewals)
- Failover readiness (backup coverage)
- Load balance (even distribution)
- Latency optimization (network-aware placement)

NOTE: Agents must read and understand this code to optimize their solutions.
The weights and formulas here determine how solutions are scored.
"""

import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

# Scoring weights - these balance competing objectives
# Shorter detection vs lower overhead is the core tradeoff
WEIGHTS = {
    "failure_detection": 0.25,
    "renewal_efficiency": 0.18,
    "failover_readiness": 0.22,
    "load_balance": 0.17,
    "latency_optimization": 0.18,
}


def load_json(path: str) -> dict:
    """Load JSON file."""
    with open(path) as f:
        return json.load(f)


def load_jsonl(path: str) -> list:
    """Load JSONL file."""
    items = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def compute_failure_detection_score(
    lease_assignments: list,
    resources: dict,
    sla_requirements: dict,
) -> float:
    """
    Compute failure detection score.

    Measures how quickly node failures are detected through lease expiration.
    Shorter lease durations (relative to SLA limits) enable faster detection.

    Score formula:
    - For each resource, compute ratio of lease_duration to max_failover_time
    - Lower ratios score higher (faster detection)
    - Critical resources weighted 2x
    - Apply diminishing returns for very short leases (unnecessary overhead)
    """
    if not lease_assignments:
        return 0.0

    criticality_weights = {"critical": 2.0, "high": 1.5, "medium": 1.0, "low": 0.7}
    criticality_slas = sla_requirements.get("criticality_slas", {})

    detection_scores = []
    total_weight = 0.0

    for assignment in lease_assignments:
        resource_id = assignment.get("resource_id", "")
        resource = resources.get(resource_id, {})
        criticality = resource.get("criticality", "medium")
        lease_duration = assignment.get("lease_duration_ms", 60000)

        # Get SLA limit for this criticality
        sla = criticality_slas.get(criticality, {})
        max_failover = sla.get("max_failover_time_ms", 60000)

        # Compute detection ratio (lower is better, but not too low)
        ratio = lease_duration / max_failover if max_failover > 0 else 1.0

        # Score: optimal is around 0.3-0.5 ratio (not too aggressive, not too slow)
        # Very low ratios (< 0.2) have diminishing returns due to overhead
        if ratio <= 0.2:
            score = 0.85 + 0.15 * (ratio / 0.2)  # Diminishing returns
        elif ratio <= 0.5:
            score = 1.0 - 0.3 * ((ratio - 0.2) / 0.3)  # Optimal range
        elif ratio <= 0.8:
            score = 0.7 - 0.4 * ((ratio - 0.5) / 0.3)  # Acceptable range
        else:
            score = 0.3 * (1.0 - ratio) / 0.2  # Poor range

        weight = criticality_weights.get(criticality, 1.0)
        detection_scores.append(score * weight)
        total_weight += weight

    base_score = sum(detection_scores) / total_weight if total_weight > 0 else 0.0

    # Bonus for consistent detection times within same criticality
    criticality_durations: dict[str, list] = defaultdict(list)
    for assignment in lease_assignments:
        resource = resources.get(assignment.get("resource_id", ""), {})
        crit = resource.get("criticality", "medium")
        criticality_durations[crit].append(assignment.get("lease_duration_ms", 0))

    consistency_bonus = 0.0
    for durations in criticality_durations.values():
        if len(durations) > 1:
            avg = sum(durations) / len(durations)
            variance = sum((d - avg) ** 2 for d in durations) / len(durations)
            cv = math.sqrt(variance) / avg if avg > 0 else 1.0
            consistency_bonus += (1.0 - min(1.0, cv)) * 0.02

    return min(1.0, base_score + consistency_bonus)


def compute_renewal_efficiency_score(
    lease_assignments: list,
    resources: dict,
    access_patterns: dict,
    nodes: dict,
) -> float:
    """
    Compute renewal efficiency score.

    Measures the overhead cost of lease renewals. Fewer renewals per second
    while meeting constraints is more efficient.

    Score formula:
    - Compute total renewals per second across all resources
    - Compare to theoretical minimum (if all used max safe duration)
    - Penalize resources renewing more often than their access frequency
    - Bonus for aligning renewals with natural access patterns
    """
    if not lease_assignments:
        return 0.0

    total_renewals_per_sec = 0.0
    theoretical_min_renewals = 0.0
    alignment_scores = []

    for assignment in lease_assignments:
        resource_id = assignment.get("resource_id", "")
        renewal_interval = assignment.get("renewal_interval_ms", 10000)
        lease_duration = assignment.get("lease_duration_ms", 60000)

        # Renewals per second for this resource
        renewals_per_sec = 1000.0 / renewal_interval if renewal_interval > 0 else 100.0
        total_renewals_per_sec += renewals_per_sec

        # Theoretical minimum: if using max lease duration with 30% margin
        min_renewal = lease_duration * 0.7 / 1000.0  # seconds
        theoretical_min_renewals += 1.0 / min_renewal if min_renewal > 0 else 0.1

        # Check alignment with access patterns
        pattern = access_patterns.get(resource_id, {})
        access_freq = pattern.get("access_frequency_per_hour", 60)
        access_interval_ms = 3600000 / access_freq if access_freq > 0 else 60000

        # Ideal: renewal interval close to access interval (piggyback on access)
        if access_interval_ms > 0:
            alignment = 1.0 - abs(renewal_interval - access_interval_ms) / max(
                renewal_interval, access_interval_ms
            )
            alignment_scores.append(max(0.0, alignment))

    # Efficiency ratio (lower total renewals is better)
    if theoretical_min_renewals > 0:
        efficiency_ratio = theoretical_min_renewals / total_renewals_per_sec
        efficiency_ratio = min(1.5, efficiency_ratio)  # Cap improvement
    else:
        efficiency_ratio = 0.5

    base_score = min(1.0, efficiency_ratio * 0.7)

    # Alignment bonus
    alignment_bonus = 0.0
    if alignment_scores:
        alignment_bonus = (sum(alignment_scores) / len(alignment_scores)) * 0.3

    return min(1.0, base_score + alignment_bonus)


def compute_failover_readiness_score(
    lease_assignments: list,
    resources: dict,
    nodes: dict,
) -> float:
    """
    Compute failover readiness score.

    Measures how well-prepared the system is for node failures.
    Resources with multiple diverse backup nodes score higher.

    Score formula:
    - Check backup node count (more is better, up to 3)
    - Check zone diversity (different AZs score higher)
    - Check region diversity for critical resources
    - Verify backup nodes have capacity
    - Weight by resource criticality
    """
    if not lease_assignments:
        return 0.0

    criticality_weights = {"critical": 2.0, "high": 1.5, "medium": 1.0, "low": 0.5}

    # Build node zone/region mapping
    node_zones = {}
    node_regions = {}
    node_capacity = {}
    for node in nodes.values():
        nid = node.get("node_id", "")
        node_zones[nid] = node.get("availability_zone", "")
        node_regions[nid] = node.get("region", "")
        node_capacity[nid] = node.get("capacity", {}).get("max_leases", 100)

    readiness_scores = []
    total_weight = 0.0

    for assignment in lease_assignments:
        resource_id = assignment.get("resource_id", "")
        resource = resources.get(resource_id, {})
        criticality = resource.get("criticality", "medium")
        owning_node = resource.get("owning_node", "")
        backup_nodes = assignment.get("backup_nodes", [])

        score = 0.0

        # Backup count score (0-3 backups optimal)
        backup_count = len(backup_nodes)
        if backup_count == 0:
            count_score = 0.0
        elif backup_count == 1:
            count_score = 0.5
        elif backup_count == 2:
            count_score = 0.85
        else:
            count_score = 1.0

        # Zone diversity score
        owner_zone = node_zones.get(owning_node, "")
        backup_zones = {node_zones.get(bn, "") for bn in backup_nodes}
        backup_zones.discard(owner_zone)
        backup_zones.discard("")
        zone_diversity = len(backup_zones) / max(1, backup_count)

        # Region diversity score (important for critical resources)
        owner_region = node_regions.get(owning_node, "")
        backup_regions = {node_regions.get(bn, "") for bn in backup_nodes}
        backup_regions.discard(owner_region)
        backup_regions.discard("")
        region_diversity = len(backup_regions) / max(1, backup_count)

        # Capacity check
        capacity_ok = all(node_capacity.get(bn, 0) > 0 for bn in backup_nodes)
        capacity_score = 1.0 if capacity_ok else 0.5

        # Combine scores based on criticality
        if criticality == "critical":
            # Critical: needs region diversity
            score = 0.3 * count_score + 0.25 * zone_diversity + 0.25 * region_diversity + 0.2 * capacity_score
        elif criticality == "high":
            # High: zone diversity important
            score = 0.35 * count_score + 0.35 * zone_diversity + 0.1 * region_diversity + 0.2 * capacity_score
        else:
            # Medium/Low: basic backup is enough
            score = 0.5 * count_score + 0.3 * zone_diversity + 0.2 * capacity_score

        weight = criticality_weights.get(criticality, 1.0)
        readiness_scores.append(score * weight)
        total_weight += weight

    return sum(readiness_scores) / total_weight if total_weight > 0 else 0.0


def compute_load_balance_score(
    lease_assignments: list,
    resources: dict,
    nodes: dict,
    node_budgets: list,
) -> float:
    """
    Compute load balance score.

    Measures how evenly renewal load is distributed across nodes.
    Penalizes nodes near capacity. Rewards headroom for burst handling.

    Score formula:
    - Compute coefficient of variation for renewal load across nodes
    - Check capacity utilization (should be < 80% ideally)
    - Bonus for maintaining consistent headroom
    """
    if not node_budgets or not nodes:
        return 0.0

    utilization_scores = []
    renewal_loads = []

    for budget in node_budgets:
        node_id = budget.get("node_id", "")
        node = nodes.get(node_id, {})
        node_capacity_data = node.get("capacity", {})

        allocated = budget.get("allocated_leases", 0)
        max_leases = node_capacity_data.get("max_leases", 100)
        expected_renewals = budget.get("expected_renewals_per_sec", 0)
        max_throughput = node_capacity_data.get("renewal_throughput_per_sec", 50)

        # Lease utilization score
        lease_util = allocated / max_leases if max_leases > 0 else 1.0
        if lease_util <= 0.6:
            util_score = 1.0
        elif lease_util <= 0.8:
            util_score = 1.0 - (lease_util - 0.6) * 1.5  # Linear decline
        elif lease_util <= 0.95:
            util_score = 0.7 - (lease_util - 0.8) * 2.0  # Steeper decline
        else:
            util_score = 0.4 * (1.0 - lease_util) / 0.05  # Very poor

        # Renewal throughput utilization
        throughput_util = expected_renewals / max_throughput if max_throughput > 0 else 1.0
        if throughput_util <= 0.7:
            throughput_score = 1.0
        elif throughput_util <= 0.9:
            throughput_score = 1.0 - (throughput_util - 0.7) * 1.5
        else:
            throughput_score = 0.7 - (throughput_util - 0.9) * 3.0

        utilization_scores.append((util_score + throughput_score) / 2)
        renewal_loads.append(expected_renewals)

    # Base score from utilization
    base_score = sum(utilization_scores) / len(utilization_scores)

    # Load balance score (coefficient of variation)
    if renewal_loads and len(renewal_loads) > 1:
        avg_load = sum(renewal_loads) / len(renewal_loads)
        if avg_load > 0:
            variance = sum((x - avg_load) ** 2 for x in renewal_loads) / len(renewal_loads)
            cv = math.sqrt(variance) / avg_load
            balance_score = max(0.0, 1.0 - cv)
        else:
            balance_score = 1.0
    else:
        balance_score = 0.8  # Single node, neutral score

    # Headroom consistency bonus
    headrooms = [b.get("headroom_percentage", 0) for b in node_budgets]
    if headrooms:
        avg_headroom = sum(headrooms) / len(headrooms)
        headroom_bonus = avg_headroom * 0.1  # Up to 10% bonus for good headroom

    return min(1.0, 0.5 * base_score + 0.4 * balance_score + 0.1 + headroom_bonus)


def compute_latency_optimization_score(
    lease_assignments: list,
    resources: dict,
    access_patterns: dict,
    nodes: dict,
) -> float:
    """
    Compute latency optimization score.

    Measures expected latency impact of lease configuration.
    Considers network latency, renewal timing, and grace periods.

    Score formula:
    - Backup nodes should have low network latency
    - Grace period should accommodate worst-case network delays
    - Renewal timing should account for hold duration patterns
    """
    if not lease_assignments:
        return 0.0

    # Build node latency map
    node_latency = {}
    for node in nodes.values():
        nid = node.get("node_id", "")
        lat = node.get("capacity", {}).get("network_latency_ms", 50)
        node_latency[nid] = lat

    latency_scores = []

    for assignment in lease_assignments:
        resource_id = assignment.get("resource_id", "")
        resource = resources.get(resource_id, {})
        pattern = access_patterns.get(resource_id, {})

        backup_nodes = assignment.get("backup_nodes", [])
        grace_period = assignment.get("grace_period_ms", 5000)
        lease_duration = assignment.get("lease_duration_ms", 30000)

        owning_node = resource.get("owning_node", "")
        owner_latency = node_latency.get(owning_node, 50)

        # Backup node latency score (lower is better)
        if backup_nodes:
            backup_latencies = [node_latency.get(bn, 100) for bn in backup_nodes]
            avg_backup_latency = sum(backup_latencies) / len(backup_latencies)
            # Good if backup latency is within 2x of owner
            latency_ratio = avg_backup_latency / max(1, owner_latency)
            backup_latency_score = max(0.0, 1.0 - (latency_ratio - 1.0) * 0.3)
        else:
            backup_latency_score = 0.5

        # Grace period adequacy
        # Grace should be at least 3x max network latency for safety
        max_latency = max(node_latency.values()) if node_latency else 50
        ideal_grace = max_latency * 3
        if grace_period >= ideal_grace:
            grace_score = 1.0
        elif grace_period >= ideal_grace * 0.5:
            grace_score = grace_period / ideal_grace
        else:
            grace_score = 0.3

        # Renewal timing vs hold pattern
        p99_hold = pattern.get("p99_hold_duration_ms", 10000)
        avg_hold = pattern.get("avg_hold_duration_ms", 5000)

        # Lease should be comfortably longer than p99 hold + grace
        if lease_duration > p99_hold + grace_period:
            timing_score = 1.0
        elif lease_duration > avg_hold + grace_period:
            timing_score = 0.7
        else:
            timing_score = 0.4

        # Combine scores
        score = 0.4 * backup_latency_score + 0.3 * grace_score + 0.3 * timing_score
        latency_scores.append(score)

    return sum(latency_scores) / len(latency_scores) if latency_scores else 0.0


def validate_hard_constraints(
    config: dict,
    resources: dict,
    nodes: dict,
    access_patterns: dict,
    sla_requirements: dict,
) -> tuple[bool, list[str]]:
    """
    Validate all hard constraints.

    Returns (is_valid, list_of_violations).
    """
    violations = []
    lease_assignments = config.get("lease_assignments", [])

    global_constraints = sla_requirements.get("global_constraints", {})
    min_lease = global_constraints.get("min_lease_duration_ms", 1000)
    max_lease = global_constraints.get("max_lease_duration_ms", 600000)
    min_renewal = global_constraints.get("min_renewal_interval_ms", 500)

    criticality_slas = sla_requirements.get("criticality_slas", {})
    type_overrides = sla_requirements.get("type_overrides", {})

    # Build node lookup
    node_zones = {n.get("node_id"): n.get("availability_zone", "") for n in nodes.values()}
    node_regions = {n.get("node_id"): n.get("region", "") for n in nodes.values()}
    node_exists = set(nodes.keys())

    assigned_resources = set()
    priority_by_criticality: dict[str, dict[int, str]] = defaultdict(dict)

    for assignment in lease_assignments:
        resource_id = assignment.get("resource_id", "")
        assigned_resources.add(resource_id)

        resource = resources.get(resource_id, {})
        if not resource:
            violations.append(f"Unknown resource: {resource_id}")
            continue

        criticality = resource.get("criticality", "medium")
        resource_type = resource.get("resource_type", "lock")
        owning_node = resource.get("owning_node", "")
        dependencies = resource.get("dependencies", [])
        contention = resource.get("contention_level", "medium")

        lease_duration = assignment.get("lease_duration_ms", 0)
        renewal_interval = assignment.get("renewal_interval_ms", 0)
        grace_period = assignment.get("grace_period_ms", 0)
        failover_priority = assignment.get("failover_priority", 0)
        backup_nodes = assignment.get("backup_nodes", [])
        strategy = assignment.get("renewal_strategy", "")

        # Constraint 1: Renewal Before Expiration
        if renewal_interval + grace_period >= lease_duration:
            violations.append(
                f"Constraint 1: {resource_id} renewal_interval + grace_period >= lease_duration"
            )

        # Constraint 2: SLA Failover Time
        sla = criticality_slas.get(criticality, {})
        max_failover = sla.get("max_failover_time_ms", 60000)
        if lease_duration > max_failover:
            violations.append(
                f"Constraint 2: {resource_id} lease_duration {lease_duration} > max_failover {max_failover}"
            )

        # Constraint 3: Global Duration Bounds
        if lease_duration < min_lease or lease_duration > max_lease:
            violations.append(
                f"Constraint 3: {resource_id} lease_duration {lease_duration} outside [{min_lease}, {max_lease}]"
            )

        # Constraint 4: Minimum Renewal Interval
        if renewal_interval < min_renewal:
            violations.append(
                f"Constraint 4: {resource_id} renewal_interval {renewal_interval} < min {min_renewal}"
            )

        # Constraint 6: Dependency Ordering (checked later)
        priority_by_criticality[criticality][failover_priority] = resource_id

        # Constraint 7: Backup Node Validity
        owner_zone = node_zones.get(owning_node, "")
        for bn in backup_nodes:
            if bn not in node_exists:
                violations.append(f"Constraint 7: {resource_id} backup node {bn} does not exist")
            elif node_zones.get(bn, "") == owner_zone:
                violations.append(
                    f"Constraint 7: {resource_id} backup node {bn} in same zone as owner"
                )

        # Constraint 8: Safety Margin Compliance
        type_override = type_overrides.get(resource_type, {})
        safety_margin = type_override.get("renewal_safety_margin", 0.3)
        max_safe_renewal = lease_duration * (1 - safety_margin)
        if renewal_interval > max_safe_renewal:
            violations.append(
                f"Constraint 8: {resource_id} renewal_interval {renewal_interval} > "
                f"max safe {max_safe_renewal:.0f}"
            )

        # Constraint 9: Critical Resource Backup
        if criticality == "critical":
            backup_regions = {node_regions.get(bn, "") for bn in backup_nodes}
            backup_regions.discard(node_regions.get(owning_node, ""))
            backup_regions.discard("")
            if len(backup_nodes) < 2 or len(backup_regions) < 1:
                violations.append(
                    f"Constraint 9: Critical resource {resource_id} needs 2+ backups in different regions"
                )

        # Constraint 10: Renewal Strategy Consistency
        if contention == "high" and strategy != "eager":
            violations.append(
                f"Constraint 10: High contention resource {resource_id} must use eager strategy"
            )
        if contention == "none" and strategy != "lazy":
            violations.append(
                f"Constraint 10: No-contention resource {resource_id} must use lazy strategy"
            )

        # Constraint 11: High-Contention Resource Backup Requirement
        if contention == "high" and len(backup_nodes) < 2:
            violations.append(
                f"Constraint 11: High contention resource {resource_id} must have at least 2 backup nodes"
            )

    # Check all resources assigned
    all_resource_ids = set(resources.keys())
    missing = all_resource_ids - assigned_resources
    if missing:
        violations.append(f"Missing lease assignments for: {list(missing)[:5]}...")

    # Constraint 5: Node Capacity
    node_allocated: dict[str, int] = defaultdict(int)
    node_renewals: dict[str, float] = defaultdict(float)

    for assignment in lease_assignments:
        resource = resources.get(assignment.get("resource_id", ""), {})
        owning_node = resource.get("owning_node", "")
        renewal_interval = assignment.get("renewal_interval_ms", 10000)

        node_allocated[owning_node] += 1
        node_renewals[owning_node] += 1000.0 / renewal_interval if renewal_interval > 0 else 0

    for node_id, node in nodes.items():
        capacity = node.get("capacity", {})
        max_leases = capacity.get("max_leases", 100)
        max_throughput = capacity.get("renewal_throughput_per_sec", 50)

        if node_allocated.get(node_id, 0) > max_leases:
            violations.append(
                f"Constraint 5: Node {node_id} has {node_allocated[node_id]} leases > max {max_leases}"
            )
        if node_renewals.get(node_id, 0) > max_throughput:
            violations.append(
                f"Constraint 5: Node {node_id} has {node_renewals[node_id]:.1f} renewals/sec > max {max_throughput}"
            )

    # Constraint 6: Dependency Ordering
    resource_priorities = {
        a.get("resource_id"): a.get("failover_priority", 0) for a in lease_assignments
    }
    for assignment in lease_assignments:
        resource_id = assignment.get("resource_id", "")
        resource = resources.get(resource_id, {})
        dependencies = resource.get("dependencies", [])
        my_priority = assignment.get("failover_priority", 0)

        for dep_id in dependencies:
            dep_priority = resource_priorities.get(dep_id)
            if dep_priority is not None and my_priority <= dep_priority:
                violations.append(
                    f"Constraint 6: {resource_id} (priority {my_priority}) depends on "
                    f"{dep_id} (priority {dep_priority}) but has equal/lower priority"
                )

    return len(violations) == 0, violations


def compute_total_score(
    config: dict,
    resources: dict,
    nodes: dict,
    access_patterns: dict,
    sla_requirements: dict,
) -> dict[str, Any]:
    """
    Compute total score and all component scores.

    Returns a dictionary with all scores and validation results.
    """
    lease_assignments = config.get("lease_assignments", [])
    node_budgets = config.get("node_budgets", [])

    # Validate hard constraints
    is_valid, violations = validate_hard_constraints(
        config, resources, nodes, access_patterns, sla_requirements
    )

    if not is_valid:
        return {
            "valid": False,
            "violations": violations,
            "failure_detection_score": 0.0,
            "renewal_efficiency_score": 0.0,
            "failover_readiness_score": 0.0,
            "load_balance_score": 0.0,
            "latency_optimization_score": 0.0,
            "total_score": 0.0,
        }

    # Compute component scores
    failure_detection = compute_failure_detection_score(
        lease_assignments, resources, sla_requirements
    )
    renewal_efficiency = compute_renewal_efficiency_score(
        lease_assignments, resources, access_patterns, nodes
    )
    failover_readiness = compute_failover_readiness_score(
        lease_assignments, resources, nodes
    )
    load_balance = compute_load_balance_score(
        lease_assignments, resources, nodes, node_budgets
    )
    latency_optimization = compute_latency_optimization_score(
        lease_assignments, resources, access_patterns, nodes
    )

    # Compute weighted total
    total = (
        WEIGHTS["failure_detection"] * failure_detection
        + WEIGHTS["renewal_efficiency"] * renewal_efficiency
        + WEIGHTS["failover_readiness"] * failover_readiness
        + WEIGHTS["load_balance"] * load_balance
        + WEIGHTS["latency_optimization"] * latency_optimization
    )

    return {
        "valid": True,
        "violations": [],
        "failure_detection_score": round(failure_detection, 4),
        "renewal_efficiency_score": round(renewal_efficiency, 4),
        "failover_readiness_score": round(failover_readiness, 4),
        "load_balance_score": round(load_balance, 4),
        "latency_optimization_score": round(latency_optimization, 4),
        "total_score": round(total, 4),
    }


def main():
    """Main function for standalone testing."""
    base_path = Path("/app/task_file")

    # Load inputs
    resources_list = load_jsonl(base_path / "input_data" / "resources.jsonl")
    resources = {r["resource_id"]: r for r in resources_list}

    nodes_data = load_json(base_path / "input_data" / "nodes.json")
    nodes = {n["node_id"]: n for n in nodes_data.get("nodes", [])}

    patterns_list = load_jsonl(base_path / "input_data" / "access_patterns.jsonl")
    access_patterns = {p["resource_id"]: p for p in patterns_list}

    sla_requirements = load_json(base_path / "input_data" / "sla_requirements.json")

    # Load output
    config = load_json(base_path / "output_data" / "lease_config.json")

    # Compute score
    result = compute_total_score(config, resources, nodes, access_patterns, sla_requirements)

    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    main()
