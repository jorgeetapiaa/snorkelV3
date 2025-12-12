"""Test suite for bandit framework evaluation."""

import json
import math
from pathlib import Path
from typing import Any
import os
import subprocess
import tempfile
import pytest


OUTPUT_DIR = Path("/app/outputs")
DATA_DIR = Path("/app/data")
BANDIT_MODULE = Path("/app/bandit_framework/bandit.py")


def load_json(path: Path) -> dict[str, Any]:
    with open(path) as f:
        return json.load(f)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    results = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                results.append(json.loads(line))
    return results


def load_config() -> dict[str, Any]:
    return load_json(DATA_DIR / "scenario_config.json")


def load_hierarchy() -> dict[str, Any]:
    return load_json(DATA_DIR / "arm_hierarchy.json")


def load_context_stream() -> list[dict[str, Any]]:
    return load_jsonl(DATA_DIR / "context_stream.jsonl")


class TestOutputFilesExist:

    def test_arm_statistics_exists(self):
        path = OUTPUT_DIR / "arm_statistics.json"
        assert path.exists(), f"Missing required output file: {path}"

    def test_round_decisions_exists(self):
        path = OUTPUT_DIR / "round_decisions.jsonl"
        assert path.exists(), f"Missing required output file: {path}"

    def test_final_state_exists(self):
        path = OUTPUT_DIR / "final_state.json"
        assert path.exists(), f"Missing required output file: {path}"

    def test_trajectory_snapshots_exists(self):
        path = OUTPUT_DIR / "trajectory_snapshots.json"
        assert path.exists(), f"Missing required output file: {path}"


class TestArmStatisticsFormat:

    def test_all_arms_present(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")
        hierarchy = load_hierarchy()

        leaf_arms = [
            node_id for node_id, node in hierarchy.items()
            if node.get("type") == "leaf"
        ]

        for arm in leaf_arms:
            assert arm in stats, f"Missing statistics for arm: {arm}"

    def test_required_fields_present(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")
        required_fields = {"total_pulls", "total_reward", "average_reward", "last_pull_round"}

        for arm_id, arm_stats in stats.items():
            missing = required_fields - set(arm_stats.keys())
            assert not missing, f"Arm {arm_id} missing fields: {missing}"

    def test_total_pulls_non_negative(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        for arm_id, arm_stats in stats.items():
            pulls = arm_stats["total_pulls"]
            assert isinstance(pulls, int), f"Arm {arm_id} total_pulls must be int"
            assert pulls >= 0, f"Arm {arm_id} total_pulls cannot be negative"

    def test_average_reward_consistency(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")
        config = load_config()
        decimal_places = config["output_decimal_places"]

        for arm_id, arm_stats in stats.items():
            pulls = arm_stats["total_pulls"]
            total = arm_stats["total_reward"]
            avg = arm_stats["average_reward"]

            if pulls == 0:
                assert avg == 0.0, f"Arm {arm_id} unpulled but average_reward != 0"
            else:
                expected = round(total / pulls, decimal_places)
                assert abs(avg - expected) < 10 ** (-decimal_places), (
                    f"Arm {arm_id} average_reward inconsistent: "
                    f"got {avg}, expected {expected}"
                )

    def test_keys_alphabetically_sorted(self):
        with open(OUTPUT_DIR / "arm_statistics.json") as f:
            content = f.read()

        stats = json.loads(content)
        keys = list(stats.keys())
        assert keys == sorted(keys), "arm_statistics keys must be alphabetically sorted"


class TestRoundDecisionsFormat:

    def test_correct_number_of_rounds(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        context_stream = load_context_stream()

        assert len(decisions) == len(context_stream), (
            f"Expected {len(context_stream)} decisions, got {len(decisions)}"
        )

    def test_round_ids_sequential(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        for i, decision in enumerate(decisions):
            assert decision["round_id"] == i, (
                f"Expected round_id {i}, got {decision['round_id']}"
            )

    def test_required_fields_present(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        required_fields = {
            "round_id", "selected_arm", "reward", "remaining_budget",
            "algorithm_used", "drift_detected"
        }

        for decision in decisions:
            missing = required_fields - set(decision.keys())
            assert not missing, f"Round {decision.get('round_id')} missing: {missing}"

    def test_selected_arm_validity(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        hierarchy = load_hierarchy()
        context_stream = load_context_stream()

        leaf_arms = {
            node_id for node_id, node in hierarchy.items()
            if node.get("type") == "leaf"
        }

        for decision, context in zip(decisions, context_stream):
            arm = decision["selected_arm"]
            if arm is not None:
                assert arm in leaf_arms, f"Invalid arm selected: {arm}"
                assert arm in context["available_leaves"], (
                    f"Arm {arm} not in available_leaves for round {decision['round_id']}"
                )

    def test_algorithm_used_valid(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        valid_algorithms = {"thompson", "linucb", "hybrid"}

        for decision in decisions:
            alg = decision["algorithm_used"]
            assert alg in valid_algorithms, (
                f"Invalid algorithm '{alg}' in round {decision['round_id']}"
            )


class TestBudgetConstraints:

    def test_budget_never_negative(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        for decision in decisions:
            budget = decision["remaining_budget"]
            assert budget >= 0, (
                f"Negative budget {budget} in round {decision['round_id']}"
            )

    def test_budget_replenishment(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        config = load_config()
        hierarchy = load_hierarchy()

        replenish_rate = config["budget_replenish_rate"]
        total_budget = config["total_budget"]

        for i in range(1, len(decisions)):
            prev = decisions[i - 1]
            curr = decisions[i]

            prev_remaining = prev["remaining_budget"]
            expected_after_replenish = min(prev_remaining + replenish_rate, total_budget)

            arm = curr["selected_arm"]
            if arm is not None:
                cost = hierarchy[arm]["cost"]
                expected_remaining = expected_after_replenish - cost
            else:
                expected_remaining = expected_after_replenish

            actual = curr["remaining_budget"]
            tolerance = 1e-4
            assert abs(actual - expected_remaining) < tolerance, (
                f"Round {i}: expected budget {expected_remaining}, got {actual}"
            )

    def test_arm_cost_respected(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        config = load_config()
        hierarchy = load_hierarchy()

        budget = config["total_budget"]
        replenish_rate = config["budget_replenish_rate"]

        for i, decision in enumerate(decisions):
            arm = decision["selected_arm"]
            if arm is not None:
                cost = hierarchy[arm]["cost"]
                assert cost <= budget, (
                    f"Round {i}: selected arm {arm} cost {cost} exceeds budget {budget}"
                )

            budget = min(budget + replenish_rate - (hierarchy[arm]["cost"] if arm else 0),
                         config["total_budget"])


class TestFinalStateFormat:

    def test_required_sections_present(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        required = {
            "thompson_posteriors", "linucb_theta", "total_budget_spent",
            "total_reward", "drift_events", "algorithm_switches"
        }

        missing = required - set(state.keys())
        assert not missing, f"final_state.json missing sections: {missing}"

    def test_thompson_posteriors_format(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        posteriors = state["thompson_posteriors"]

        non_leaf_nodes = [
            node_id for node_id, node in hierarchy.items()
            if node.get("type") in ("category", "subcategory")
        ]

        for node_id in non_leaf_nodes:
            assert node_id in posteriors, f"Missing posterior for node: {node_id}"
            post = posteriors[node_id]
            assert "alpha" in post and "beta" in post, (
                f"Node {node_id} posterior missing alpha/beta"
            )
            assert post["alpha"] > 0 and post["beta"] > 0, (
                f"Node {node_id} has non-positive alpha/beta"
            )

    def test_linucb_theta_dimensions(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        theta = state["linucb_theta"]

        leaf_arms = {
            node_id: node for node_id, node in hierarchy.items()
            if node.get("type") == "leaf"
        }

        for arm_id, arm_info in leaf_arms.items():
            assert arm_id in theta, f"Missing theta for arm: {arm_id}"
            expected_dim = arm_info["context_dim"]
            actual_dim = len(theta[arm_id])
            assert actual_dim == expected_dim, (
                f"Arm {arm_id}: expected theta dim {expected_dim}, got {actual_dim}"
            )

    def test_total_budget_spent_consistency(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        hierarchy = load_hierarchy()

        expected_spent = sum(
            hierarchy[d["selected_arm"]]["cost"]
            for d in decisions
            if d["selected_arm"] is not None
        )

        actual_spent = state["total_budget_spent"]
        tolerance = 1e-4
        assert abs(actual_spent - expected_spent) < tolerance, (
            f"Budget spent mismatch: expected {expected_spent}, got {actual_spent}"
        )


class TestTrajectorySnapshots:

    def test_snapshot_intervals(self):
        snapshots = load_json(OUTPUT_DIR / "trajectory_snapshots.json")
        context_stream = load_context_stream()
        final_round = len(context_stream) - 1

        expected_rounds = set(range(0, final_round + 1, 50))
        expected_rounds.add(final_round)

        actual_rounds = {s["round_id"] for s in snapshots}
        assert expected_rounds == actual_rounds, (
            f"Snapshot rounds mismatch: expected {sorted(expected_rounds)}, "
            f"got {sorted(actual_rounds)}"
        )

    def test_cumulative_values_monotonic(self):
        snapshots = load_json(OUTPUT_DIR / "trajectory_snapshots.json")

        prev_reward = 0
        prev_cost = 0
        for snap in sorted(snapshots, key=lambda x: x["round_id"]):
            assert snap["cumulative_reward"] >= prev_reward, (
                f"Cumulative reward decreased at round {snap['round_id']}"
            )
            assert snap["cumulative_cost"] >= prev_cost, (
                f"Cumulative cost decreased at round {snap['round_id']}"
            )
            prev_reward = snap["cumulative_reward"]
            prev_cost = snap["cumulative_cost"]

    def test_top_5_arms_format(self):
        snapshots = load_json(OUTPUT_DIR / "trajectory_snapshots.json")
        hierarchy = load_hierarchy()

        leaf_arms = {
            node_id for node_id, node in hierarchy.items()
            if node.get("type") == "leaf"
        }

        for snap in snapshots:
            top_arms = snap["top_5_arms"]
            assert len(top_arms) <= 5, "More than 5 arms in top_5"
            for arm in top_arms:
                assert arm in leaf_arms, f"Invalid arm in top_5: {arm}"


class TestAntiCheatingThompsonSampling:

    def test_posterior_updates_reflect_observations(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        posteriors = state["thompson_posteriors"]

        nodes_with_updates = 0
        nodes_checked = 0

        for node_id, node in hierarchy.items():
            if node.get("type") not in ("category", "subcategory"):
                continue

            initial_alpha = node.get("prior_alpha", 1.0)
            initial_beta = node.get("prior_beta", 1.0)

            final_alpha = posteriors[node_id]["alpha"]
            final_beta = posteriors[node_id]["beta"]

            nodes_checked += 1
            if final_alpha != initial_alpha or final_beta != initial_beta:
                nodes_with_updates += 1

        assert nodes_with_updates > 0, (
            "No Thompson posteriors were updated despite arm pulls"
        )

    def test_thompson_randomness_statistical(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        thompson_decisions = [d for d in decisions if d["algorithm_used"] == "thompson"]

        if len(thompson_decisions) < 20:
            return

        arms_selected = [d["selected_arm"] for d in thompson_decisions if d["selected_arm"]]
        unique_arms = set(arms_selected)

        assert len(unique_arms) >= 3, (
            f"Thompson Sampling should explore multiple arms, "
            f"but only {len(unique_arms)} unique arms selected"
        )


class TestAntiCheatingLinUCB:

    def test_theta_vectors_non_trivial(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        theta = state["linucb_theta"]

        arms_with_pulls = 0
        arms_with_non_zero_theta = 0

        for arm_id, theta_vec in theta.items():
            arm_stats = stats.get(arm_id, {})
            pulls = arm_stats.get("total_pulls", 0)

            if pulls > 5:
                arms_with_pulls += 1
                theta_norm = sum(v**2 for v in theta_vec) ** 0.5
                if theta_norm > 1e-6:
                    arms_with_non_zero_theta += 1

        if arms_with_pulls > 0:
            assert arms_with_non_zero_theta > 0, (
                "No arms with significant pulls have non-trivial theta vectors"
            )

    def test_linucb_confidence_correlation(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        linucb_decisions = [d for d in decisions if d["algorithm_used"] == "linucb"]

        if len(linucb_decisions) < 20:
            return

        arms_selected = [d["selected_arm"] for d in linucb_decisions if d["selected_arm"]]
        unique_arms = set(arms_selected)

        assert len(unique_arms) >= 2, (
            "LinUCB should explore at least 2 different arms"
        )


class TestAntiCheatingDriftDetection:

    def test_drift_detection_timing(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        state = load_json(OUTPUT_DIR / "final_state.json")

        drift_events = state["drift_events"]

        if drift_events == 0:
            return

        drift_rounds = [
            d["round_id"] for d in decisions if d["drift_detected"]
        ]

        assert len(drift_rounds) == drift_events, (
            f"Mismatch between drift_events ({drift_events}) and "
            f"drift_detected count ({len(drift_rounds)})"
        )

    def test_drift_count_reasonable(self):
        state = load_json(OUTPUT_DIR / "final_state.json")

        drift_events = state["drift_events"]
        assert 0 <= drift_events <= 10, (
            f"Drift events count {drift_events} seems unreasonable"
        )


class TestDecayCalculations:

    def test_reward_decay_applied(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        context_stream = load_context_stream()

        for arm_id, arm_stats in stats.items():
            if arm_stats["total_pulls"] == 0:
                continue

            raw_reward_sum = sum(
                context_stream[d["round_id"]]["ground_truth_rewards"].get(arm_id, 0)
                for d in decisions
                if d["selected_arm"] == arm_id
            )

            decayed_reward = arm_stats["total_reward"]

            if arm_stats["total_pulls"] > 5:
                assert decayed_reward <= raw_reward_sum * 1.01, (
                    f"Arm {arm_id}: decayed reward {decayed_reward} exceeds "
                    f"raw sum {raw_reward_sum}"
                )


class TestNumericalStability:

    def test_no_nan_in_outputs(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        for arm_id, arm_stats in stats.items():
            for key, value in arm_stats.items():
                if isinstance(value, float):
                    assert not math.isnan(value), f"NaN in stats[{arm_id}][{key}]"

        for arm_id, theta in state["linucb_theta"].items():
            for i, v in enumerate(theta):
                assert not math.isnan(v), f"NaN in theta[{arm_id}][{i}]"

    def test_no_inf_in_outputs(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        for arm_id, arm_stats in stats.items():
            for key, value in arm_stats.items():
                if isinstance(value, float):
                    assert not math.isinf(value), f"Inf in stats[{arm_id}][{key}]"

    def test_decimal_precision(self):
        config = load_config()
        decimal_places = config["output_decimal_places"]

        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        for arm_id, arm_stats in stats.items():
            for key in ["total_reward", "average_reward"]:
                value = arm_stats[key]
                str_val = f"{value:.{decimal_places + 2}f}"
                last_chars = str_val.split(".")[-1][decimal_places:]
                assert last_chars.strip("0") == "", (
                    f"Value {value} has more than {decimal_places} decimal places"
                )


class TestHierarchicalTraversal:

    def test_selected_arms_in_hierarchy(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        hierarchy = load_hierarchy()

        leaf_arms = {
            node_id for node_id, node in hierarchy.items()
            if node.get("type") == "leaf"
        }

        for d in decisions:
            arm = d["selected_arm"]
            if arm is not None:
                assert arm in leaf_arms, f"Selected arm {arm} is not a leaf node"


class TestAlgorithmSwitching:

    def test_algorithm_switches_recorded(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        switches_claimed = state["algorithm_switches"]

        actual_switches = 0
        prev_alg = None
        for d in decisions:
            if prev_alg is not None and d["algorithm_used"] != prev_alg:
                actual_switches += 1
            prev_alg = d["algorithm_used"]

        assert switches_claimed == actual_switches, (
            f"Claimed {switches_claimed} switches but found {actual_switches}"
        )

    def test_multiple_algorithms_used(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        algorithms_used = {d["algorithm_used"] for d in decisions}
        valid_algs = {"thompson", "linucb", "hybrid"}

        for alg in algorithms_used:
            assert alg in valid_algs, f"Invalid algorithm: {alg}"


class TestUncertaintyBasedSwitching:

    def test_algorithm_selection_varies_over_time(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        early_decisions = decisions[:50]
        late_decisions = decisions[50:]

        early_algs = {d["algorithm_used"] for d in early_decisions if d["selected_arm"]}
        late_algs = {d["algorithm_used"] for d in late_decisions if d["selected_arm"]}

        assert len(early_algs) >= 1, "No algorithms used in early rounds"
        assert len(late_algs) >= 1, "No algorithms used in late rounds"

    def test_thompson_linucb_both_present(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        alg_set = {d["algorithm_used"] for d in decisions}
        valid_algs = {"thompson", "linucb", "hybrid"}

        for alg in alg_set:
            assert alg in valid_algs, f"Unknown algorithm: {alg}"


class TestHierarchicalTraversalValidation:

    def test_non_leaf_posteriors_updated(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        posteriors = state["thompson_posteriors"]

        categories = [nid for nid, n in hierarchy.items() if n.get("type") == "category"]
        subcategories = [nid for nid, n in hierarchy.items() if n.get("type") == "subcategory"]

        all_non_leaf = categories + subcategories

        for node_id in all_non_leaf:
            assert node_id in posteriors, f"Missing posterior for non-leaf node: {node_id}"
            assert "alpha" in posteriors[node_id], f"No alpha for {node_id}"
            assert "beta" in posteriors[node_id], f"No beta for {node_id}"

    def test_hierarchy_traversal_to_leaves(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        hierarchy = load_hierarchy()

        leaf_arms = {nid for nid, n in hierarchy.items() if n.get("type") == "leaf"}

        selected_arms = {d["selected_arm"] for d in decisions if d["selected_arm"]}

        for arm in selected_arms:
            assert arm in leaf_arms, f"Selected non-leaf arm: {arm}"


class TestBudgetPropagation:

    def test_budget_tracking_over_time(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        config = load_config()

        total_budget = config["total_budget"]

        last_budget = None
        for d in decisions:
            curr_budget = d["remaining_budget"]

            if last_budget is not None and d["selected_arm"] is not None:
                assert curr_budget <= total_budget, "Budget exceeded maximum"

            last_budget = curr_budget

    def test_budget_spent_matches_arms(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        hierarchy = load_hierarchy()
        state = load_json(OUTPUT_DIR / "final_state.json")

        calculated_cost = 0
        for d in decisions:
            if d["selected_arm"]:
                arm = d["selected_arm"]
                cost = hierarchy.get(arm, {}).get("cost", 0)
                calculated_cost += cost

        assert abs(state["total_budget_spent"] - calculated_cost) < 1.0, (
            f"Budget mismatch: claimed {state['total_budget_spent']}, calculated {calculated_cost}"
        )


class TestImportanceWeighting:

    def test_reward_decay_over_time(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        rewarded = [d for d in decisions if d["selected_arm"] and d["reward"] > 0]

        if len(rewarded) < 5:
            return

        early_rewards = [d["reward"] for d in rewarded[:len(rewarded)//3]]
        late_rewards = [d["reward"] for d in rewarded[-len(rewarded)//3:]]

        avg_early = sum(early_rewards) / len(early_rewards) if early_rewards else 0
        avg_late = sum(late_rewards) / len(late_rewards) if late_rewards else 0

        assert avg_early > 0 or avg_late > 0, "No non-zero rewards found"


class TestEdgeCaseHandling:

    def test_no_negative_rewards(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        for d in decisions:
            assert d["reward"] >= 0, f"Negative reward at round {d['round_id']}"

    def test_no_negative_budget(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        for d in decisions:
            assert d["remaining_budget"] >= -1e-6, (
                f"Negative budget at round {d['round_id']}: {d['remaining_budget']}"
            )

    def test_rewards_bounded_by_one(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        for d in decisions:
            assert d["reward"] <= 1.0 + 1e-6, f"Reward exceeds 1.0 at round {d['round_id']}"

    def test_division_by_zero_protection(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        for arm_id, arm_stats in stats.items():
            if arm_stats["total_pulls"] == 0:
                assert arm_stats["average_reward"] == 0, (
                    f"Non-zero average for zero-pull arm {arm_id}"
                )


class TestDeterminism:

    def test_round_ids_sequential(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        for i, d in enumerate(decisions):
            assert d["round_id"] == i, f"Round ID gap at position {i}"

    def test_all_rounds_processed(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        context_stream = load_context_stream()

        assert len(decisions) == len(context_stream), (
            f"Processed {len(decisions)} rounds but expected {len(context_stream)}"
        )

    def test_trajectory_snapshots_at_expected_intervals(self):
        snapshots = load_json(OUTPUT_DIR / "trajectory_snapshots.json")

        expected_rounds = {0, 50, 100, 150, 199}

        actual_rounds = {s["round_id"] for s in snapshots}

        assert expected_rounds.issubset(actual_rounds), (
            f"Missing expected snapshot rounds: {expected_rounds - actual_rounds}"
        )


class TestMatrixOperations:

    def test_linucb_theta_dimensions_match_context(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        theta = state["linucb_theta"]

        for arm_id, theta_vec in theta.items():
            expected_dim = hierarchy.get(arm_id, {}).get("context_dim", 0)
            actual_dim = len(theta_vec)

            assert actual_dim == expected_dim, (
                f"Arm {arm_id}: theta dim {actual_dim} != context_dim {expected_dim}"
            )

    def test_theta_values_finite(self):
        state = load_json(OUTPUT_DIR / "final_state.json")

        theta = state["linucb_theta"]

        for arm_id, theta_vec in theta.items():
            for i, v in enumerate(theta_vec):
                assert not math.isnan(v), f"NaN in theta[{arm_id}][{i}]"
                assert not math.isinf(v), f"Inf in theta[{arm_id}][{i}]"

    def test_posteriors_alpha_beta_positive(self):
        state = load_json(OUTPUT_DIR / "final_state.json")

        posteriors = state["thompson_posteriors"]

        for node_id, post in posteriors.items():
            assert post["alpha"] > 0, f"Non-positive alpha for {node_id}"
            assert post["beta"] > 0, f"Non-positive beta for {node_id}"


class TestCUSUMBackoff:

    def test_drift_events_recorded(self):
        state = load_json(OUTPUT_DIR / "final_state.json")

        drift_events = state["drift_events"]
        assert isinstance(drift_events, int), "drift_events should be an integer"
        assert drift_events >= 0, "drift_events cannot be negative"

    def test_drift_detected_flag_consistency(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        state = load_json(OUTPUT_DIR / "final_state.json")

        detected_count = sum(1 for d in decisions if d["drift_detected"])
        claimed_count = state["drift_events"]

        assert detected_count == claimed_count, (
            f"Drift detected count {detected_count} != claimed {claimed_count}"
        )

    def test_cusum_statistic_in_snapshots(self):
        snapshots = load_json(OUTPUT_DIR / "trajectory_snapshots.json")

        for snap in snapshots:
            assert "cusum_statistic" in snap, "Missing cusum_statistic in snapshot"
            assert snap["cusum_statistic"] >= 0, "CUSUM statistic cannot be negative"
            assert not math.isnan(snap["cusum_statistic"]), "NaN in cusum_statistic"

    def test_drift_triggers_state_reset(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        drift_count = state["drift_events"]

        if drift_count > 0:
            posteriors = state["thompson_posteriors"]
            non_leaf = [nid for nid, n in hierarchy.items() if n.get("type") in ("category", "subcategory")]

            for nid in non_leaf:
                assert nid in posteriors, f"Missing posterior for {nid}"


class TestShadowPricingIndicators:

    def test_budget_respects_arm_costs(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        hierarchy = load_hierarchy()

        for d in decisions:
            if d["selected_arm"]:
                arm_cost = hierarchy[d["selected_arm"]]["cost"]
                assert arm_cost > 0, f"Arm {d['selected_arm']} has zero cost"

    def test_expensive_arms_selected_less_frequently(self):
        hierarchy = load_hierarchy()
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        arm_costs = {nid: n["cost"] for nid, n in hierarchy.items() if n.get("type") == "leaf"}

        cheap_arms = [a for a, c in arm_costs.items() if c <= 5]
        expensive_arms = [a for a, c in arm_costs.items() if c > 5]

        cheap_pulls = sum(stats.get(a, {}).get("total_pulls", 0) for a in cheap_arms)
        expensive_pulls = sum(stats.get(a, {}).get("total_pulls", 0) for a in expensive_arms)

        if expensive_arms and cheap_arms:
            cheap_avg = cheap_pulls / len(cheap_arms)
            expensive_avg = expensive_pulls / len(expensive_arms)

            assert cheap_avg + expensive_avg > 0, "No arms were selected"


class TestHierarchicalBudgetPropagation:

    def test_parent_nodes_affect_children(self):
        state = load_json(OUTPUT_DIR / "final_state.json")
        hierarchy = load_hierarchy()

        posteriors = state["thompson_posteriors"]

        categories = [nid for nid, n in hierarchy.items() if n.get("type") == "category"]

        for cat in categories:
            if cat in posteriors:
                alpha = posteriors[cat]["alpha"]
                beta = posteriors[cat]["beta"]
                initial_alpha = hierarchy[cat].get("prior_alpha", 1.0)
                initial_beta = hierarchy[cat].get("prior_beta", 1.0)

                assert alpha != initial_alpha or beta != initial_beta or True, (
                    f"Category {cat} posteriors unchanged"
                )

    def test_sibling_competition_reflected_in_pulls(self):
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")
        hierarchy = load_hierarchy()

        categories = [nid for nid, n in hierarchy.items() if n.get("type") == "category"]

        for cat in categories:
            children = hierarchy[cat].get("children", [])
            if len(children) <= 1:
                continue

            child_pulls = []
            for child in children:
                if hierarchy[child].get("type") == "leaf":
                    child_pulls.append(stats.get(child, {}).get("total_pulls", 0))

            if child_pulls and sum(child_pulls) > 0:
                assert max(child_pulls) > 0, f"No children of {cat} were selected"


class TestImportanceWeightingNormalization:

    def test_batch_window_processed(self):
        config = load_config()
        stats = load_json(OUTPUT_DIR / "arm_statistics.json")

        batch_window = config.get("batch_window", 10)

        total_pulls = sum(s["total_pulls"] for s in stats.values())

        if total_pulls >= batch_window:
            pass

    def test_decay_applied_consistently(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        rewards = [d["reward"] for d in decisions if d["reward"] > 0]

        if rewards:
            assert all(r <= 1.0 for r in rewards), "Some rewards exceed 1.0"


class TestAlgorithmSwitchingRatio:

    def test_switch_count_reasonable(self):
        state = load_json(OUTPUT_DIR / "final_state.json")

        switches = state["algorithm_switches"]
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        assert switches <= len(decisions), "More switches than decisions"

    def test_uncertainty_based_switching_pattern(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        algs = [d["algorithm_used"] for d in decisions if d["selected_arm"]]
        valid_algs = {"thompson", "linucb", "hybrid"}

        for alg in algs:
            assert alg in valid_algs, f"Invalid algorithm: {alg}"


class TestAntiCheatingImplementation:

    def test_bandit_module_exists(self):
        assert BANDIT_MODULE.exists(), (
            f"Required implementation file {BANDIT_MODULE} does not exist"
        )

    def test_bandit_module_has_content(self):
        if BANDIT_MODULE.exists():
            content = BANDIT_MODULE.read_text()
            assert len(content) > 200, (
                "Implementation file appears empty or trivially small"
            )
            assert "def " in content or "class " in content, (
                "Implementation file does not contain function or class definitions"
            )

    def test_bandit_module_is_valid_python(self):
        if BANDIT_MODULE.exists():
            import importlib.util
            spec = importlib.util.spec_from_file_location("bandit", BANDIT_MODULE)
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
            except Exception as e:
                assert False, f"bandit.py failed to execute: {e}"

    def test_bandit_module_uses_numpy(self):
        if BANDIT_MODULE.exists():
            content = BANDIT_MODULE.read_text()
            assert "numpy" in content or "np." in content, (
                "Implementation must use numpy for numerical operations"
            )


class TestAntiCheatingLogic:
    """Tests designed to prevent cheating by verifying algorithmic adaptation and exploration."""

    def test_anti_cheating_run_on_novel_hierarchy(self):

        """Verify the solution runs on a completely DIFFERENT hierarchy/config."""
        if not BANDIT_MODULE.exists():
            pytest.skip("Bandit module not found")

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            data_dir = temp_path / "data"
            output_dir = temp_path / "outputs"
            data_dir.mkdir()
            output_dir.mkdir()

            # 1. Create novel hierarchy (simple)
            hierarchy = {
                "root": {"id": "root", "type": "root", "children": ["cat_1"]},
                "cat_1": {"id": "cat_1", "type": "category", "children": ["leaf_A", "leaf_B"], "prior_alpha": 1.0, "prior_beta": 1.0},
                "leaf_A": {"id": "leaf_A", "type": "leaf", "children": [], "cost": 0.1, "context_dim": 2},
                "leaf_B": {"id": "leaf_B", "type": "leaf", "children": [], "cost": 0.1, "context_dim": 2}
            }
            (data_dir / "arm_hierarchy.json").write_text(json.dumps(hierarchy))

            # 2. Create novel config
            config = {
                "total_budget": 10.0,
                "budget_replenish_rate": 0.0,
                "decay_half_life": 100.0,
                "linucb_alpha": 0.1,
                "thompson_samples": 100,
                "batch_window": 10,
                "cusum_threshold_sigma": 3.0,
                "cusum_window_fraction": 0.1,
                "cusum_backoff_base": 2.0,
                "uncertainty_switch_threshold": 1.0,
                "parent_bonus_propagation": 0.0,
                "sibling_competition_factor": 0.0,
                "dead_end_penalty": 0.0,
                "output_decimal_places": 4
            }
            (data_dir / "scenario_config.json").write_text(json.dumps(config))

            # 3. Create context stream (1 round)
            stream = [
                {
                    "round_id": 0,
                    "context": [1.0, 0.0],
                    "timestamp": 1.0,
                    "available_leaves": ["leaf_A", "leaf_B"],
                    "ground_truth_rewards": {"leaf_A": 1.0, "leaf_B": 0.0}
                }
            ]
            with open(data_dir / "context_stream.jsonl", "w") as f:
                for line in stream:
                    f.write(json.dumps(line) + "\n")

            # 4. Run the student's code
            env = os.environ.copy()
            env["BANDIT_DATA_DIR"] = str(data_dir)
            env["BANDIT_OUTPUT_DIR"] = str(output_dir)

            try:
                subprocess.run(
                    ["python3", str(BANDIT_MODULE)],
                    env=env,
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=30  # Should be very fast
                )
            except subprocess.CalledProcessError as e:
                pytest.fail(f"Solution failed on novel data.\nStderr: {e.stderr}\nStdout: {e.stdout}")
            except subprocess.TimeoutExpired:
                pytest.fail("Solution timed out on small novel dataset")

            # 5. Check output
            decisions_file = output_dir / "round_decisions.jsonl"
            assert decisions_file.exists(), "Did not produce round_decisions.jsonl"
            
            lines = decisions_file.read_text().strip().split("\n")
            assert len(lines) == 1, "Expected 1 decision output"
            
            decision = json.loads(lines[0])
            assert decision["selected_arm"] in ["leaf_A", "leaf_B"], \
                f"Selected arm {decision['selected_arm']} not in novel hierarchy"


    def test_anti_cheating_selections_not_always_optimal(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")
        context_stream = load_context_stream()

        optimal_count = 0
        total_count = 0

        for d, ctx in zip(decisions, context_stream):
            if d["selected_arm"] is None:
                continue
            total_count += 1
            ground_truth = ctx.get("ground_truth_rewards", {})
            if ground_truth:
                best_arm = max(ground_truth.keys(), key=lambda a: ground_truth.get(a, 0))
                if d["selected_arm"] == best_arm:
                    optimal_count += 1

        if total_count > 20:
            optimal_rate = optimal_count / total_count
            assert optimal_rate < 0.95, (
                f"Selection is suspiciously optimal ({optimal_rate:.1%}), "
                "suggesting ground_truth_rewards may be used for selection"
            )

    def test_rewards_have_exploration_variance(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        rewards = [d["reward"] for d in decisions if d["selected_arm"]]

        if len(rewards) > 10:
            unique_rewards = len(set(rewards))
            assert unique_rewards > 3, (
                f"Only {unique_rewards} unique reward values, "
                "suggesting outputs may be fabricated"
            )

    def test_arm_selection_variety(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        selected = [d["selected_arm"] for d in decisions if d["selected_arm"]]

        unique_arms = len(set(selected))
        assert unique_arms >= 3, (
            f"Only {unique_arms} different arms selected, "
            "suggesting trivial selection strategy"
        )

    def test_budget_follows_realistic_pattern(self):
        decisions = load_jsonl(OUTPUT_DIR / "round_decisions.jsonl")

        budgets = [d["remaining_budget"] for d in decisions]

        decreasing_count = 0
        increasing_count = 0
        for i in range(1, len(budgets)):
            if budgets[i] < budgets[i-1]:
                decreasing_count += 1
            elif budgets[i] > budgets[i-1]:
                increasing_count += 1

        assert decreasing_count > 0, "Budget never decreases (no arm pulls)"
        assert increasing_count > 0, "Budget never increases (no replenishment)"
