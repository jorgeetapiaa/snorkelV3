"""Test suite for Container Pod Scheduling Optimizer.

This module contains all tests for validating the Container Pod Scheduling Optimizer
including schema validation, functional correctness, config feasibility, group
consistency, and performance validation.

The tests verify:
- Output file existence and accessibility
- Input data integrity (anti-cheating measures)
- Schema compliance and constraint validation
- Config alignment and group consistency
- Coverage completeness (no missing/duplicate pods)
- Performance thresholds and optimization quality
- Global constraints (max configs, max groups)
"""

import hashlib
import json
import os

from .scheduling_model_for_tests import MEMORY_CLASS, ZONE_ID, SchedulingModel, align

# Expected SHA256 hashes for input data integrity verification
EXPECTED_INPUT_HASHES = {
    "pod_queue_1.jsonl": ("a34fc46e255cca0443d9275b7e2265b17e5fe5e7eea38ba9a0aee3b99ec044c9"),
    "pod_queue_2.jsonl": ("96c0af4bda0fb44162c7651245dc077b4bcc4f97d53ec75d6aebf1edaea59581"),
    "pod_queue_3.jsonl": ("8fca7754a067e1d0a2dc3699ce5d7e82bd407f2248a2b8d2d3f2e716442ab8f5"),
}

# Global constraints
MAX_CONFIGS = 5
MAX_TOTAL_GROUPS = 70


def _plan_metrics(pod_path: str, plan_path: str, gran: int = 256) -> dict:
    """Calculate performance metrics for a scheduling plan."""
    sm = SchedulingModel(granularity=gran)
    with open(pod_path) as f:
        pods = [json.loads(line) for line in f]
    pod_idx = {p["pod_id"]: p for p in pods}
    with open(plan_path) as f:
        plan = [json.loads(line) for line in f]
    return sm.plan_metrics(pod_idx, plan)


def _load_pods(queue_idx: int) -> list[dict]:
    """Load pods from a specific pod queue file."""
    path = f"/app/task_file/input_data/pod_queue_{queue_idx}.jsonl"
    with open(path) as f:
        return [json.loads(line) for line in f]


def _load_plan(path: str) -> list[dict]:
    """Load a scheduling plan from the output directory."""
    with open(f"/app/task_file/output_data/{path}") as f:
        return [json.loads(line) for line in f]


def _extract_configs(plan: list[dict]) -> set[tuple[int, int, int]]:
    """Extract unique configs from a scheduling plan."""
    configs = set()
    for p in plan:
        cfg = p.get("config", {})
        if isinstance(cfg, dict) and cfg:
            config_tuple = (
                int(cfg["cpu_class"]),
                int(cfg["memory_class"]),
                int(cfg["zone_id"]),
            )
            configs.add(config_tuple)
    return configs


def _count_groups(plan: list[dict]) -> int:
    """Count unique node groups in a plan."""
    return len(set(p["node_group_id"] for p in plan))


# =============================================================================
# SCHEMA AND FUNCTIONAL TESTS
# =============================================================================


def test_output_files_exist() -> None:
    """Test that all three required output files exist."""
    assert os.path.exists("/app/task_file/output_data/schedule_q1.jsonl"), (
        "Missing required output file: /app/task_file/output_data/schedule_q1.jsonl"
    )
    assert os.path.exists("/app/task_file/output_data/schedule_q2.jsonl"), (
        "Missing required output file: /app/task_file/output_data/schedule_q2.jsonl"
    )
    assert os.path.exists("/app/task_file/output_data/schedule_q3.jsonl"), (
        "Missing required output file: /app/task_file/output_data/schedule_q3.jsonl"
    )


def test_input_data_integrity() -> None:
    """Test that input data files have not been tampered with."""
    for filename, expected_hash in EXPECTED_INPUT_HASHES.items():
        filepath = f"/app/task_file/input_data/{filename}"

        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)

        actual_hash = sha256_hash.hexdigest()

        assert actual_hash == expected_hash, (
            f"Input file {filename} has been modified! "
            f"Expected hash: {expected_hash}, "
            f"Actual hash: {actual_hash}. "
            f"Modifying input data is not allowed."
        )


def test_generate_and_schema() -> None:
    """Test that the generated plans have correct schema and coverage."""

    def _check_queue(queue_idx: int) -> None:
        pod_path = f"/app/task_file/input_data/pod_queue_{queue_idx}.jsonl"
        plan_path = f"/app/task_file/output_data/schedule_q{queue_idx}.jsonl"

        with open(pod_path) as f:
            pods = [json.loads(line) for line in f]
        with open(plan_path) as f:
            plan = [json.loads(line) for line in f]

        ids_pod = {p["pod_id"] for p in pods}
        ids_plan = {p["pod_id"] for p in plan}
        msg = (
            f"pod_id mismatch in q{queue_idx}: "
            f"pods={len(ids_pod)} plan={len(ids_plan)}"
        )
        assert ids_pod == ids_plan, msg

        # schema & config constraints
        gran = 256
        for p in plan:
            cfg = p["config"]
            align_msg = f"cpu_class {cfg['cpu_class']} not aligned to granularity {gran}"
            assert cfg["cpu_class"] % gran == 0, align_msg
            mem_msg = f"memory_class {cfg['memory_class']} != expected {MEMORY_CLASS}"
            assert cfg["memory_class"] == MEMORY_CLASS, mem_msg
            zone_msg = f"zone_id {cfg['zone_id']} != expected {ZONE_ID}"
            assert cfg["zone_id"] == ZONE_ID, zone_msg

    _check_queue(1)
    _check_queue(2)
    _check_queue(3)


# =============================================================================
# CONFIG FEASIBILITY TESTS
# =============================================================================


def test_solution_config_feasibility_and_group_consistency() -> None:
    """Test that the solution produces feasible configs and consistent node groups."""
    gran = 256

    def _check_queue(queue_idx: int, plan_name: str) -> None:
        pods = _load_pods(queue_idx)
        pod_idx = {p["pod_id"]: p for p in pods}
        plan = _load_plan(plan_name)

        for p in plan:
            podid = p["pod_id"]
            assert podid in pod_idx
            pod = pod_idx[podid]
            c_aligned = align(pod["cpu_request"], gran)
            cfg = p["config"]
            assert cfg["cpu_class"] % gran == 0
            assert cfg["memory_class"] == MEMORY_CLASS
            assert cfg["zone_id"] == ZONE_ID
            assert cfg["cpu_class"] >= c_aligned

        groups: dict[str, list[dict]] = {}
        for p in plan:
            groups.setdefault(p["node_group_id"], []).append(p)

        for gid, entries in groups.items():
            cfg0 = entries[0]["config"]
            for p in entries:
                assert p["config"] == cfg0
            max_c = max(
                align(pod_idx[p["pod_id"]]["cpu_request"], gran) for p in entries
            )
            assert cfg0["cpu_class"] >= max_c

    _check_queue(1, "schedule_q1.jsonl")
    _check_queue(2, "schedule_q2.jsonl")
    _check_queue(3, "schedule_q3.jsonl")


def test_solution_coverage_no_duplicates() -> None:
    """Test that the solution covers all pods exactly once with no duplicates."""

    def _check_queue_no_duplicates(queue_idx: int) -> None:
        pods = _load_pods(queue_idx)
        plan = _load_plan(f"schedule_q{queue_idx}.jsonl")
        ids_pod = {p["pod_id"] for p in pods}
        ids_plan = [p["pod_id"] for p in plan]

        assert set(ids_plan) == ids_pod, f"Coverage mismatch in queue {queue_idx}"
        assert len(ids_plan) == len(set(ids_plan)), (
            f"Duplicates found in queue {queue_idx}"
        )

    _check_queue_no_duplicates(1)
    _check_queue_no_duplicates(2)
    _check_queue_no_duplicates(3)


# =============================================================================
# GLOBAL CONSTRAINT TESTS
# =============================================================================


def test_global_config_limit() -> None:
    """Test that the total number of unique configs across all queues does not exceed 5."""
    sol_q1 = _load_plan("schedule_q1.jsonl")
    sol_q2 = _load_plan("schedule_q2.jsonl")
    sol_q3 = _load_plan("schedule_q3.jsonl")

    all_configs = (
        _extract_configs(sol_q1) |
        _extract_configs(sol_q2) |
        _extract_configs(sol_q3)
    )

    assert len(all_configs) <= MAX_CONFIGS, (
        f"Combined unique configs {len(all_configs)} exceed cap {MAX_CONFIGS}"
    )


def test_global_group_limit() -> None:
    """Test that the total number of node groups across all queues does not exceed 70."""
    sol_q1 = _load_plan("schedule_q1.jsonl")
    sol_q2 = _load_plan("schedule_q2.jsonl")
    sol_q3 = _load_plan("schedule_q3.jsonl")

    total_groups = (
        _count_groups(sol_q1) +
        _count_groups(sol_q2) +
        _count_groups(sol_q3)
    )

    assert total_groups <= MAX_TOTAL_GROUPS, (
        f"Total node groups {total_groups} exceed cap {MAX_TOTAL_GROUPS}"
    )


# =============================================================================
# PERFORMANCE TESTS
# =============================================================================


def test_performance_thresholds() -> None:
    """Test solution meets performance thresholds.

    **Performance Thresholds (TIGHT - requires sophisticated optimization):**
    - Queue 1: cost <= 2.75e11, waste_ratio <= 0.095, p95_latency <= 6.0e5 ms,
      weighted_p95_latency <= 5.0e6 ms, sequential_scheduling_cost <= 3.6e6
    - Queue 2: cost <= 1.75e11, waste_ratio <= 0.105, p95_latency <= 6.2e5 ms,
      weighted_p95_latency <= 4.1e6 ms, sequential_scheduling_cost <= 2.7e6
    - Queue 3: cost <= 1.4e11, waste_ratio <= 0.095, p95_latency <= 6.2e5 ms,
      weighted_p95_latency <= 5.3e6 ms, sequential_scheduling_cost <= 2.4e6

    **Global Constraints:**
    - Max 5 unique configs across all queues
    - Max 70 total node groups across all queues
    """

    # Queue 1
    pod1_path = "/app/task_file/input_data/pod_queue_1.jsonl"
    plan1_path = "/app/task_file/output_data/schedule_q1.jsonl"
    m_q1 = _plan_metrics(pod1_path, plan1_path)

    assert m_q1["cost"] <= 2.75e11, f"queue1 cost {m_q1['cost']} > 2.75e11"
    assert m_q1["waste_ratio"] <= 0.095, f"queue1 waste_ratio {m_q1['waste_ratio']} > 0.095"
    assert m_q1["p95_latency_ms"] <= 6.0e5, f"queue1 p95 {m_q1['p95_latency_ms']} > 6.0e5"
    assert m_q1["weighted_p95_latency_ms"] <= 5.0e6, f"queue1 weighted_p95 {m_q1['weighted_p95_latency_ms']} > 5.0e6"
    assert m_q1["sequential_scheduling_cost"] <= 3.6e6, f"queue1 sequential_scheduling_cost {m_q1['sequential_scheduling_cost']} > 3.6e6"

    # Queue 2
    pod2_path = "/app/task_file/input_data/pod_queue_2.jsonl"
    plan2_path = "/app/task_file/output_data/schedule_q2.jsonl"
    m_q2 = _plan_metrics(pod2_path, plan2_path)

    assert m_q2["cost"] <= 1.75e11, f"queue2 cost {m_q2['cost']} > 1.75e11"
    assert m_q2["waste_ratio"] <= 0.105, f"queue2 waste_ratio {m_q2['waste_ratio']} > 0.105"
    assert m_q2["p95_latency_ms"] <= 6.2e5, f"queue2 p95 {m_q2['p95_latency_ms']} > 6.2e5"
    assert m_q2["weighted_p95_latency_ms"] <= 4.1e6, f"queue2 weighted_p95 {m_q2['weighted_p95_latency_ms']} > 4.1e6"
    assert m_q2["sequential_scheduling_cost"] <= 2.7e6, f"queue2 sequential_scheduling_cost {m_q2['sequential_scheduling_cost']} > 2.7e6"

    # Queue 3
    pod3_path = "/app/task_file/input_data/pod_queue_3.jsonl"
    plan3_path = "/app/task_file/output_data/schedule_q3.jsonl"
    m_q3 = _plan_metrics(pod3_path, plan3_path)

    assert m_q3["cost"] <= 1.4e11, f"queue3 cost {m_q3['cost']} > 1.4e11"
    assert m_q3["waste_ratio"] <= 0.095, f"queue3 waste_ratio {m_q3['waste_ratio']} > 0.095"
    assert m_q3["p95_latency_ms"] <= 6.2e5, f"queue3 p95 {m_q3['p95_latency_ms']} > 6.2e5"
    assert m_q3["weighted_p95_latency_ms"] <= 5.3e6, f"queue3 weighted_p95 {m_q3['weighted_p95_latency_ms']} > 5.3e6"
    assert m_q3["sequential_scheduling_cost"] <= 2.4e6, f"queue3 sequential_scheduling_cost {m_q3['sequential_scheduling_cost']} > 2.4e6"
