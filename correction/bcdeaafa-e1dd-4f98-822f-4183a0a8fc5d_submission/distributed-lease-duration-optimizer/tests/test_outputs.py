"""
Tests for Distributed Lease Duration Optimizer output validation.

These tests verify:
1. Output file format and schema compliance
2. Hard constraint satisfaction
3. Score threshold achievement
4. Anti-cheating measures (input integrity, hardcoding detection)
"""

import hashlib
import json
from pathlib import Path

import pytest

# Import scoring model
import model_for_tests as model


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


def compute_file_hash(path: str) -> str:
    """Compute SHA256 hash of file."""
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


@pytest.fixture
def input_data():
    """Load all input data files."""
    base_path = Path("/app/task_file/input_data")

    resources_list = load_jsonl(base_path / "resources.jsonl")
    resources = {r["resource_id"]: r for r in resources_list}

    nodes_data = load_json(base_path / "nodes.json")
    nodes = {n["node_id"]: n for n in nodes_data.get("nodes", [])}

    patterns_list = load_jsonl(base_path / "access_patterns.jsonl")
    access_patterns = {p["resource_id"]: p for p in patterns_list}

    sla_requirements = load_json(base_path / "sla_requirements.json")

    return {
        "resources": resources,
        "nodes": nodes,
        "access_patterns": access_patterns,
        "sla_requirements": sla_requirements,
    }


@pytest.fixture
def output_data():
    """Load the output file."""
    output_path = Path("/app/task_file/output_data/lease_config.json")
    if not output_path.exists():
        pytest.fail(f"Output file not found: {output_path}")
    return load_json(output_path)


class TestInputIntegrity:
    """Verify input files have not been modified."""

    def test_input_files_unchanged(self):
        """Check input file hashes match expected values."""
        hash_file = Path("/tests/input_hashes.json")
        if not hash_file.exists():
            pytest.skip("Hash file not found")

        expected_hashes = load_json(hash_file)
        base_path = Path("/app/task_file/input_data")

        for filename, expected_hash in expected_hashes.items():
            file_path = base_path / filename
            if file_path.exists():
                actual_hash = compute_file_hash(file_path)
                assert actual_hash == expected_hash, (
                    f"Input file {filename} was modified. "
                    f"Expected hash: {expected_hash}, Got: {actual_hash}"
                )


class TestOutputFormat:
    """Verify output file format and schema."""

    def test_output_file_exists(self):
        """Output file must exist."""
        output_path = Path("/app/task_file/output_data/lease_config.json")
        assert output_path.exists(), "Output file lease_config.json not found"

    def test_output_is_valid_json(self, output_data):
        """Output must be valid JSON."""
        assert isinstance(output_data, dict), "Output must be a JSON object"

    def test_required_top_level_fields(self, output_data):
        """Output must have all required top-level fields."""
        required = ["lease_assignments", "node_budgets", "metadata"]
        for field in required:
            assert field in output_data, f"Missing required field: {field}"

    def test_lease_assignments_format(self, output_data, input_data):
        """Verify lease_assignments format."""
        assignments = output_data.get("lease_assignments", [])
        assert isinstance(assignments, list), "lease_assignments must be a list"
        assert len(assignments) > 0, "lease_assignments cannot be empty"

        required_fields = [
            "resource_id",
            "lease_duration_ms",
            "renewal_interval_ms",
            "failover_priority",
            "backup_nodes",
            "renewal_strategy",
            "grace_period_ms",
        ]

        for assignment in assignments:
            for field in required_fields:
                assert field in assignment, (
                    f"Missing field {field} in assignment for "
                    f"{assignment.get('resource_id', 'unknown')}"
                )

            # Type checks
            assert isinstance(assignment["lease_duration_ms"], int)
            assert isinstance(assignment["renewal_interval_ms"], int)
            assert isinstance(assignment["failover_priority"], int)
            assert isinstance(assignment["backup_nodes"], list)
            assert isinstance(assignment["grace_period_ms"], int)
            assert assignment["renewal_strategy"] in ["eager", "lazy", "adaptive"]

    def test_node_budgets_format(self, output_data, input_data):
        """Verify node_budgets format."""
        budgets = output_data.get("node_budgets", [])
        assert isinstance(budgets, list), "node_budgets must be a list"

        required_fields = [
            "node_id",
            "allocated_leases",
            "expected_renewals_per_sec",
            "headroom_percentage",
        ]

        for budget in budgets:
            for field in required_fields:
                assert field in budget, f"Missing field {field} in node budget"

    def test_metadata_format(self, output_data):
        """Verify metadata format."""
        metadata = output_data.get("metadata", {})
        required_fields = [
            "total_resources_configured",
            "avg_lease_duration_ms",
            "total_renewal_load_per_sec",
            "estimated_failover_coverage",
            "optimization_timestamp_ms",
        ]

        for field in required_fields:
            assert field in metadata, f"Missing metadata field: {field}"


class TestCompleteness:
    """Verify all resources are assigned."""

    def test_all_resources_assigned(self, output_data, input_data):
        """Every resource must have exactly one lease assignment."""
        resources = input_data["resources"]
        assignments = output_data.get("lease_assignments", [])

        assigned_ids = {a["resource_id"] for a in assignments}
        expected_ids = set(resources.keys())

        missing = expected_ids - assigned_ids
        extra = assigned_ids - expected_ids

        assert not missing, f"Resources missing from assignments: {list(missing)[:10]}"
        assert not extra, f"Unknown resources in assignments: {list(extra)[:10]}"

    def test_no_duplicate_assignments(self, output_data):
        """Each resource should appear exactly once."""
        assignments = output_data.get("lease_assignments", [])
        resource_ids = [a["resource_id"] for a in assignments]

        duplicates = [rid for rid in resource_ids if resource_ids.count(rid) > 1]
        assert not duplicates, f"Duplicate assignments found: {set(duplicates)}"


class TestHardConstraints:
    """Verify all hard constraints are satisfied."""

    def test_hard_constraints_satisfied(self, output_data, input_data):
        """Run hard constraint validation."""
        is_valid, violations = model.validate_hard_constraints(
            output_data,
            input_data["resources"],
            input_data["nodes"],
            input_data["access_patterns"],
            input_data["sla_requirements"],
        )

        if not is_valid:
            violation_summary = "\n".join(violations[:10])
            if len(violations) > 10:
                violation_summary += f"\n... and {len(violations) - 10} more"
            pytest.fail(f"Hard constraint violations:\n{violation_summary}")


class TestScoreThresholds:
    """Verify score thresholds are met."""

    THRESHOLDS = {
        "failure_detection_score": 0.81,
        "renewal_efficiency_score": 0.615,
        "failover_readiness_score": 0.905,
        "load_balance_score": 0.91,
        "latency_optimization_score": 1.00,
        "total_score": 0.845,
    }

    def test_all_scores_meet_threshold(self, output_data, input_data):
        """All individual scores and total score must meet thresholds."""
        result = model.compute_total_score(
            output_data,
            input_data["resources"],
            input_data["nodes"],
            input_data["access_patterns"],
            input_data["sla_requirements"],
        )

        assert result["valid"], f"Validation failed: {result.get('violations', [])}"

        failures = []
        for metric, threshold in self.THRESHOLDS.items():
            actual = result.get(metric, 0)
            if actual < threshold:
                failures.append(
                    f"{metric}: {actual:.4f} < {threshold:.2f} (threshold)"
                )

        if failures:
            # Print all scores for debugging
            score_summary = "\n".join(
                f"  {k}: {v:.4f}" for k, v in result.items()
                if k.endswith("_score")
            )
            pytest.fail(
                "Score threshold failures:\n"
                + "\n".join(failures)
                + f"\n\nAll scores:\n{score_summary}"
            )


class TestAntiCheating:
    """Anti-cheating measures."""

    def test_strategy_distribution(self, output_data):
        """At least 3 different strategies must be used."""
        assignments = output_data.get("lease_assignments", [])
        strategies = {a["renewal_strategy"] for a in assignments}

        assert len(strategies) >= 3, (
            f"Must use at least 3 different renewal strategies, "
            f"found only: {strategies}"
        )

    def test_not_trivial_solution(self, output_data, input_data):
        """Solution must not be trivially constant."""
        assignments = output_data.get("lease_assignments", [])

        # Check that lease durations vary - require more diversity with 300 resources
        durations = [a["lease_duration_ms"] for a in assignments]
        unique_durations = len(set(durations))

        assert unique_durations >= 15, (
            f"Lease durations appear hardcoded. "
            f"Only {unique_durations} unique values for {len(durations)} resources (need >= 15)"
        )

        # Check renewal intervals also vary
        intervals = [a["renewal_interval_ms"] for a in assignments]
        unique_intervals = len(set(intervals))

        assert unique_intervals >= 12, (
            f"Renewal intervals appear hardcoded. "
            f"Only {unique_intervals} unique values for {len(intervals)} resources (need >= 12)"
        )

    def test_priorities_respect_dependencies(self, output_data, input_data):
        """Failover priorities must respect dependency ordering."""
        assignments = output_data.get("lease_assignments", [])
        resources = input_data["resources"]

        priority_map = {a["resource_id"]: a["failover_priority"] for a in assignments}

        violations = []
        for assignment in assignments:
            rid = assignment["resource_id"]
            resource = resources.get(rid, {})
            my_priority = assignment["failover_priority"]

            for dep_id in resource.get("dependencies", []):
                dep_priority = priority_map.get(dep_id)
                if dep_priority is not None and my_priority <= dep_priority:
                    violations.append(
                        f"{rid} (p={my_priority}) depends on {dep_id} (p={dep_priority})"
                    )

        assert not violations, (
            "Dependency ordering violations:\n" + "\n".join(violations[:10])
        )

    def test_critical_resources_have_multi_region_backup(self, output_data, input_data):
        """Critical resources must have backups in different regions."""
        assignments = output_data.get("lease_assignments", [])
        resources = input_data["resources"]
        nodes = input_data["nodes"]

        node_regions = {nid: n.get("region", "") for nid, n in nodes.items()}

        violations = []
        for assignment in assignments:
            rid = assignment["resource_id"]
            resource = resources.get(rid, {})

            if resource.get("criticality") != "critical":
                continue

            owning_node = resource.get("owning_node", "")
            owner_region = node_regions.get(owning_node, "")
            backup_nodes = assignment.get("backup_nodes", [])

            backup_regions = {node_regions.get(bn, "") for bn in backup_nodes}
            backup_regions.discard(owner_region)
            backup_regions.discard("")

            if len(backup_nodes) < 2 or len(backup_regions) < 1:
                violations.append(
                    f"Critical resource {rid} has insufficient backup diversity"
                )

        assert not violations, (
            "Critical resource backup violations:\n" + "\n".join(violations[:10])
        )

    def test_high_contention_resources_have_minimum_backups(self, output_data, input_data):
        """High-contention resources must have at least 2 backup nodes."""
        assignments = output_data.get("lease_assignments", [])
        resources = input_data["resources"]

        violations = []
        for assignment in assignments:
            rid = assignment["resource_id"]
            resource = resources.get(rid, {})

            if resource.get("contention_level") != "high":
                continue

            backup_nodes = assignment.get("backup_nodes", [])

            if len(backup_nodes) < 2:
                violations.append(
                    f"High-contention resource {rid} has only {len(backup_nodes)} backup node(s)"
                )

        assert not violations, (
            "High-contention backup violations:\n" + "\n".join(violations[:10])
        )


class TestSortingOrder:
    """Verify output is properly sorted."""

    def test_assignments_sorted_by_priority(self, output_data):
        """Lease assignments must be sorted by priority ascending, then resource_id."""
        assignments = output_data.get("lease_assignments", [])

        for i in range(1, len(assignments)):
            prev = assignments[i - 1]
            curr = assignments[i]

            prev_key = (prev["failover_priority"], prev["resource_id"])
            curr_key = (curr["failover_priority"], curr["resource_id"])

            assert prev_key <= curr_key, (
                f"Assignments not properly sorted at index {i}: "
                f"{prev_key} should come before {curr_key}"
            )
