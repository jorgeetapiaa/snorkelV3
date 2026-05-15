#!/bin/bash
# Oracle solution for Distributed Lease Duration Optimizer

cd /app

python3 << 'PYTHON_SCRIPT'
import json
import math
from collections import defaultdict
from pathlib import Path


def load_json(path):
    with open(path) as f:
        return json.load(f)


def load_jsonl(path):
    items = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


def compute_optimal_lease_duration(resource, pattern, sla, type_override, global_constraints):
    """
    Compute optimal lease duration targeting the sweet spot for failure detection.

    The scoring model gives highest scores when lease_duration / max_failover is 0.30-0.50.
    We need to balance:
    - Failure detection: prefer shorter leases (ratio 0.30-0.50)
    - Hold duration coverage: lease must exceed p99 hold time
    - Safety margins: renewal must complete before expiration
    """
    criticality = resource.get("criticality", "medium")
    res_type = resource.get("resource_type", "lock")
    contention = resource.get("contention_level", "medium")

    max_failover = sla.get("max_failover_time_ms", 60000)
    safety_margin = type_override.get("renewal_safety_margin", 0.3)
    min_lease = global_constraints.get("min_lease_duration_ms", 1000)
    max_lease = global_constraints.get("max_lease_duration_ms", 600000)

    p99_hold = pattern.get("p99_hold_duration_ms", 10000)
    avg_hold = pattern.get("avg_hold_duration_ms", 5000)

    # Target ratio for optimal failure detection score
    # The scoring model rewards ratios around 0.35-0.45 most
    if criticality == "critical":
        target_ratio = 0.40  # 40% of max failover
    elif criticality == "high":
        target_ratio = 0.42
    elif criticality == "medium":
        target_ratio = 0.45
    else:
        target_ratio = 0.50

    # Compute target duration from ratio
    target_duration = int(max_failover * target_ratio)

    # Ensure we can cover the p99 hold duration with some margin
    min_safe_duration = int(p99_hold * 1.3)

    # Adjust for contention - high contention needs more frequent renewals (shorter leases)
    # but we don't want to go too short
    contention_adjustment = {
        "high": 0.90,
        "medium": 1.0,
        "low": 1.05,
        "none": 1.10
    }.get(contention, 1.0)

    adjusted_duration = int(target_duration * contention_adjustment)

    # Final duration: max of minimum safe and adjusted target, but cap at SLA
    final_duration = max(min_safe_duration, adjusted_duration)

    # Critical constraint: cannot exceed max_failover (Hard Constraint #2)
    final_duration = min(final_duration, max_failover)

    # Global bounds (Hard Constraint #3)
    final_duration = max(min_lease, min(max_lease, final_duration))

    return final_duration


def compute_renewal_interval(lease_duration, pattern, type_override, global_constraints):
    """
    Compute renewal interval optimizing for efficiency while meeting safety requirements.

    The renewal efficiency score rewards:
    - Aligning with access patterns (piggyback renewals)
    - Not renewing more than necessary
    """
    safety_margin = type_override.get("renewal_safety_margin", 0.3)
    min_renewal = global_constraints.get("min_renewal_interval_ms", 500)

    access_freq = pattern.get("access_frequency_per_hour", 60)

    # Maximum safe renewal interval (Hard Constraint #8)
    max_safe_renewal = int(lease_duration * (1 - safety_margin))

    # Access pattern interval
    access_interval = int(3600000 / access_freq) if access_freq > 0 else 60000

    # Try to align with access pattern for efficiency
    if access_interval <= max_safe_renewal * 0.95:
        # Align with access pattern
        interval = int(access_interval * 0.95)
    else:
        # Use a good portion of max safe interval
        interval = int(max_safe_renewal * 0.85)

    # Ensure minimum (Hard Constraint #4)
    interval = max(min_renewal, interval)

    # Ensure we don't exceed max safe
    interval = min(interval, max_safe_renewal)

    return interval


def compute_grace_period(lease_duration, renewal_interval, nodes, owning_node):
    """
    Compute grace period ensuring adequate time for network delays.

    Grace period affects latency optimization score.
    """
    node = nodes.get(owning_node, {})
    network_latency = node.get("capacity", {}).get("network_latency_ms", 50)

    # Grace should be at least 3x network latency for good latency score
    ideal_grace = network_latency * 3

    # Available space: must satisfy renewal_interval + grace < lease_duration
    available = lease_duration - renewal_interval - 100  # 100ms safety buffer

    # Use ideal grace if possible, otherwise use what's available
    grace = min(ideal_grace, int(available * 0.9))
    grace = max(1000, grace)  # Minimum 1 second

    return grace


def select_backup_nodes(resource, nodes, node_zones, node_regions):
    """
    Select backup nodes ensuring proper diversity for failover readiness.

    The failover readiness score rewards:
    - Multiple backup nodes (2-3 ideal)
    - Zone diversity (different AZs)
    - Region diversity (especially for critical)
    - Capacity availability

    Hard Constraint #11: High-contention resources need 2+ backups
    """
    owning_node = resource.get("owning_node", "")
    criticality = resource.get("criticality", "medium")
    contention = resource.get("contention_level", "medium")

    owner_zone = node_zones.get(owning_node, "")
    owner_region = node_regions.get(owning_node, "")

    # Get candidate nodes (different zone from owner)
    candidates = []
    for node_id, node in nodes.items():
        if node_id == owning_node:
            continue
        zone = node.get("availability_zone", "")
        region = node.get("region", "")
        capacity = node.get("capacity", {}).get("max_leases", 0)
        latency = node.get("capacity", {}).get("network_latency_ms", 100)

        # Hard Constraint #7: must be different zone
        if zone != owner_zone and capacity > 0:
            candidates.append({
                "node_id": node_id,
                "zone": zone,
                "region": region,
                "same_region": region == owner_region,
                "capacity": capacity,
                "latency": latency
            })

    # Sort: prefer lower latency first (for latency score), then higher capacity
    candidates.sort(key=lambda x: (x["latency"], -x["capacity"]))

    backups = []
    used_zones = {owner_zone}
    used_regions = set()

    if criticality == "critical":
        # Critical: Hard Constraint #9 requires 2+ backups in different regions
        # First priority: get backups from different regions
        for c in candidates:
            if c["region"] != owner_region and c["region"] not in used_regions:
                backups.append(c["node_id"])
                used_zones.add(c["zone"])
                used_regions.add(c["region"])
                if len(backups) >= 2:
                    break

        # If we need more, add from same region but different zone
        if len(backups) < 2:
            for c in candidates:
                if c["node_id"] not in backups and c["zone"] not in used_zones:
                    backups.append(c["node_id"])
                    used_zones.add(c["zone"])
                    if len(backups) >= 2:
                        break

        # Try to get a third backup for extra resilience
        for c in candidates:
            if len(backups) >= 3:
                break
            if c["node_id"] not in backups:
                backups.append(c["node_id"])
                used_zones.add(c["zone"])

    elif criticality == "high":
        # High: aim for 2 backups with zone diversity
        for c in candidates:
            if len(backups) >= 2:
                break
            if c["zone"] not in used_zones:
                backups.append(c["node_id"])
                used_zones.add(c["zone"])
                if c["region"] != owner_region:
                    used_regions.add(c["region"])

    elif criticality == "medium":
        # Medium: 2 backups, zone diversity preferred
        for c in candidates:
            if len(backups) >= 2:
                break
            if c["zone"] not in used_zones:
                backups.append(c["node_id"])
                used_zones.add(c["zone"])

    else:
        # Low: 1-2 backups
        for c in candidates:
            if len(backups) >= 2:
                break
            if c["zone"] not in used_zones:
                backups.append(c["node_id"])
                used_zones.add(c["zone"])

    # Hard Constraint #11: High-contention resources need at least 2 backups
    if contention == "high" and len(backups) < 2:
        for c in candidates:
            if len(backups) >= 2:
                break
            if c["node_id"] not in backups:
                backups.append(c["node_id"])
                used_zones.add(c["zone"])

    return backups


def compute_failover_priority(resource, resources, dependency_graph):
    """
    Compute failover priority respecting dependencies.

    Hard Constraint #6: if A depends on B, then A.priority > B.priority
    (B must fail over first, i.e., have lower priority number)
    """
    resource_id = resource.get("resource_id", "")
    dependencies = resource.get("dependencies", [])
    criticality = resource.get("criticality", "medium")

    # Base priority by criticality (lower = fails over first)
    base = {
        "critical": 100,
        "high": 200,
        "medium": 300,
        "low": 400
    }.get(criticality, 300)

    # Resources that others depend on should fail over first (lower number)
    dependent_count = dependency_graph.get(resource_id, 0)
    priority = base - dependent_count * 10

    return priority


def get_renewal_strategy(contention):
    """
    Determine renewal strategy based on contention.

    Hard Constraint #10:
    - high contention -> eager
    - none contention -> lazy
    """
    if contention == "high":
        return "eager"
    elif contention == "none":
        return "lazy"
    else:
        return "adaptive"


def main():
    base_path = Path("/app/task_file")

    # Load inputs
    resources_list = load_jsonl(base_path / "input_data" / "resources.jsonl")
    resources = {r["resource_id"]: r for r in resources_list}

    nodes_data = load_json(base_path / "input_data" / "nodes.json")
    nodes = {n["node_id"]: n for n in nodes_data.get("nodes", [])}

    patterns_list = load_jsonl(base_path / "input_data" / "access_patterns.jsonl")
    access_patterns = {p["resource_id"]: p for p in patterns_list}

    sla_requirements = load_json(base_path / "input_data" / "sla_requirements.json")
    criticality_slas = sla_requirements.get("criticality_slas", {})
    type_overrides = sla_requirements.get("type_overrides", {})
    global_constraints = sla_requirements.get("global_constraints", {})

    # Build node zone/region maps
    node_zones = {n["node_id"]: n.get("availability_zone", "") for n in nodes_data.get("nodes", [])}
    node_regions = {n["node_id"]: n.get("region", "") for n in nodes_data.get("nodes", [])}

    # Build dependency graph (count how many resources depend on each)
    dependency_graph = defaultdict(int)
    for r in resources_list:
        for dep in r.get("dependencies", []):
            dependency_graph[dep] += 1

    # Compute base priorities
    base_priorities = {}
    for resource in resources_list:
        base_priorities[resource["resource_id"]] = compute_failover_priority(
            resource, resources, dependency_graph
        )

    # Ensure dependency ordering: if A depends on B, A.priority > B.priority
    # Iterate until no changes (topological adjustment)
    changed = True
    iterations = 0
    while changed and iterations < 100:
        changed = False
        iterations += 1
        for resource in resources_list:
            rid = resource["resource_id"]
            my_priority = base_priorities[rid]
            for dep_id in resource.get("dependencies", []):
                dep_priority = base_priorities.get(dep_id, 0)
                if my_priority <= dep_priority:
                    base_priorities[rid] = dep_priority + 1
                    changed = True

    # Assign globally unique priorities respecting dependency ordering
    # Sort all resources by their adjusted priority (which respects dependencies),
    # using criticality as a secondary sort key, then resource_id for stability
    criticality_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}

    all_items = []
    for rid, priority in base_priorities.items():
        crit = resources[rid].get("criticality", "medium")
        crit_order = criticality_order.get(crit, 2)
        all_items.append((priority, crit_order, rid))

    # Sort by adjusted priority first (respects dependencies),
    # then criticality, then resource_id
    all_items.sort(key=lambda x: (x[0], x[1], x[2]))

    final_priorities = {}
    for i, (_, _, rid) in enumerate(all_items):
        final_priorities[rid] = i + 1  # Priorities start at 1

    # Generate lease assignments
    lease_assignments = []
    node_lease_counts = defaultdict(int)
    node_renewal_rates = defaultdict(float)

    for resource in resources_list:
        resource_id = resource["resource_id"]
        res_type = resource["resource_type"]
        criticality = resource["criticality"]
        contention = resource["contention_level"]
        owning_node = resource["owning_node"]

        pattern = access_patterns.get(resource_id, {})
        sla = criticality_slas.get(criticality, {})
        type_override = type_overrides.get(res_type, {})

        # Compute lease parameters
        lease_duration = compute_optimal_lease_duration(
            resource, pattern, sla, type_override, global_constraints
        )
        renewal_interval = compute_renewal_interval(
            lease_duration, pattern, type_override, global_constraints
        )
        grace_period = compute_grace_period(
            lease_duration, renewal_interval, nodes, owning_node
        )

        # Validate Hard Constraint #1: renewal_interval + grace_period < lease_duration
        if renewal_interval + grace_period >= lease_duration:
            # Reduce grace period to fit
            grace_period = max(500, lease_duration - renewal_interval - 100)

        # Final validation of safety margin (Hard Constraint #8)
        safety_margin = type_override.get("renewal_safety_margin", 0.3)
        max_safe_renewal = int(lease_duration * (1 - safety_margin))
        if renewal_interval > max_safe_renewal:
            renewal_interval = int(max_safe_renewal * 0.90)
            renewal_interval = max(500, renewal_interval)

        # Re-check grace period
        if renewal_interval + grace_period >= lease_duration:
            grace_period = max(500, lease_duration - renewal_interval - 100)

        backup_nodes = select_backup_nodes(
            resource, nodes, node_zones, node_regions
        )
        strategy = get_renewal_strategy(contention)

        assignment = {
            "resource_id": resource_id,
            "lease_duration_ms": lease_duration,
            "renewal_interval_ms": renewal_interval,
            "failover_priority": final_priorities[resource_id],
            "backup_nodes": backup_nodes,
            "renewal_strategy": strategy,
            "grace_period_ms": grace_period
        }
        lease_assignments.append(assignment)

        # Track node usage
        node_lease_counts[owning_node] += 1
        if renewal_interval > 0:
            node_renewal_rates[owning_node] += 1000.0 / renewal_interval

    # Sort by priority, then resource_id
    lease_assignments.sort(key=lambda x: (x["failover_priority"], x["resource_id"]))

    # Generate node budgets
    node_budgets = []
    for node_id, node in nodes.items():
        capacity = node.get("capacity", {})
        max_leases = capacity.get("max_leases", 100)
        max_throughput = capacity.get("renewal_throughput_per_sec", 50)

        allocated = node_lease_counts.get(node_id, 0)
        renewals = node_renewal_rates.get(node_id, 0.0)

        headroom = 1.0 - max(
            allocated / max_leases if max_leases > 0 else 1.0,
            renewals / max_throughput if max_throughput > 0 else 1.0
        )

        node_budgets.append({
            "node_id": node_id,
            "allocated_leases": allocated,
            "expected_renewals_per_sec": round(renewals, 1),
            "headroom_percentage": round(max(0.0, headroom), 2)
        })

    # Compute metadata
    total_resources = len(lease_assignments)
    avg_duration = sum(a["lease_duration_ms"] for a in lease_assignments) / total_resources if total_resources > 0 else 0
    total_renewals = sum(nb["expected_renewals_per_sec"] for nb in node_budgets)

    resources_with_backups = sum(1 for a in lease_assignments if a["backup_nodes"])
    failover_coverage = resources_with_backups / total_resources if total_resources > 0 else 0

    config = {
        "lease_assignments": lease_assignments,
        "node_budgets": node_budgets,
        "metadata": {
            "total_resources_configured": total_resources,
            "avg_lease_duration_ms": round(avg_duration, 1),
            "total_renewal_load_per_sec": round(total_renewals, 1),
            "estimated_failover_coverage": round(failover_coverage, 2),
            "optimization_timestamp_ms": 1699930000000
        }
    }

    # Write output
    output_path = base_path / "output_data" / "lease_config.json"
    with open(output_path, "w") as f:
        json.dump(config, f, indent=2)

    print(f"Generated lease config for {total_resources} resources")
    print(f"Average lease duration: {avg_duration:.0f}ms")
    print(f"Total renewal load: {total_renewals:.1f}/sec")
    print(f"Failover coverage: {failover_coverage:.1%}")


if __name__ == "__main__":
    main()
PYTHON_SCRIPT
