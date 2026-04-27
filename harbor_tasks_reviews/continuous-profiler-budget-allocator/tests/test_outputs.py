"""Tests for continuous-profiler-budget-allocator output validation."""

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, "/tests")
from model_for_tests import evaluate

INPUT_DIR   = "/app/task_file/input_data"
OUTPUT_DIR  = "/app/task_file/output_data"
SCRIPTS_DIR = "/app/task_file/scripts"

INPUT_HASHES = {
    "service_catalog.jsonl":       "9cf72ba336247fbc93a74a072f05058f6865a3d5625a75f81b0966c9f9942fb8",
    "flamegraph_benchmarks.jsonl": "f3df1e42372882c3d248aad7afc97e83cac9658c483e5ae134785e23d1198981",
    "profiler_config.json":        "a42f879ceaef461c7343395df2a93bec2a31687480b56158f06f22664530f817",
    "debugging_requirements.json": "f860800468f61b238fce28f617e4d929301fc3658ec18b0848fa4f3c84e49bb3",
    "deployment_cohorts.json":     "f493112f8c48a9e023d8abd7222cb0e287982bede797189d373eb194e4b25c83",
    "conflict_pairs.json":         "bb39cdebd0eba2d8db3447e4bc86c0af880f97a988c17840f16b15905e3e2511",
}
MODEL_HASH = "2f8cc0d5c7f0f95578665be0089885fc012f0eb846f101d33b594fa1b90fbadd"


def load_jsonl(path):
    items = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items


class TestInputIntegrity(unittest.TestCase):
    def test_input_files_unchanged(self):
        """Assert all six input files match their expected SHA-256 hashes."""
        for fname, expected in INPUT_HASHES.items():
            fpath = os.path.join(INPUT_DIR, fname)
            with open(fpath, "rb") as f:
                actual = hashlib.sha256(f.read()).hexdigest()
            self.assertEqual(actual, expected, f"Input file {fname} was modified")

    def test_model_script_unchanged(self):
        """Assert model.py has not been modified by the solution."""
        fpath = os.path.join(SCRIPTS_DIR, "model.py")
        with open(fpath, "rb") as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(actual, MODEL_HASH,
                         "model.py was modified — do not alter the scoring script")


class TestOutputExists(unittest.TestCase):
    def test_allocations_exists(self):
        """Assert service_allocations.jsonl exists in the output directory."""
        path = os.path.join(OUTPUT_DIR, "service_allocations.jsonl")
        self.assertTrue(os.path.exists(path), "service_allocations.jsonl not found")

    def test_summary_exists(self):
        """Assert allocation_summary.json exists in the output directory."""
        path = os.path.join(OUTPUT_DIR, "allocation_summary.json")
        self.assertTrue(os.path.exists(path), "allocation_summary.json not found")


class TestOutputSchema(unittest.TestCase):
    def setUp(self):
        self.configs = load_jsonl(os.path.join(OUTPUT_DIR, "service_allocations.jsonl"))
        self.services = load_jsonl(os.path.join(INPUT_DIR, "service_catalog.jsonl"))
        self.valid_ids = {s["service_id"] for s in self.services}

    def test_all_services_present(self):
        """Assert every service_id from service_catalog.jsonl appears exactly once in output."""
        ids = [c["service_id"] for c in self.configs]
        self.assertEqual(len(ids), len(set(ids)),
                         "Duplicate service_id entries found in output")
        self.assertEqual(set(ids), self.valid_ids,
                         "Not all services have allocations")

    def test_required_fields(self):
        """Assert each output entry contains all seven required fields."""
        required = {"service_id", "enabled", "cpu_profile_sampling_hz",
                    "stack_depth_resolution", "heap_profile_intensity",
                    "sequence_id", "profile_retention_tier"}
        for cfg in self.configs:
            self.assertTrue(required.issubset(cfg.keys()),
                            f"Missing fields in allocation for {cfg.get('service_id', '?')}")

    def test_enabled_is_boolean(self):
        """Assert the enabled field is a Python bool for every service entry."""
        for cfg in self.configs:
            self.assertIsInstance(cfg["enabled"], bool,
                                  f"enabled must be bool for {cfg['service_id']}")

    def test_cpu_profile_sampling_hz_range(self):
        """Assert cpu_profile_sampling_hz is within [0.0, 1.0] for every service."""
        for cfg in self.configs:
            hz = cfg["cpu_profile_sampling_hz"]
            self.assertTrue(0.0 <= hz <= 1.0,
                            f"cpu_profile_sampling_hz {hz} out of [0.0, 1.0] for {cfg['service_id']}")

    def test_stack_depth_resolution_range(self):
        """Assert stack_depth_resolution is within [0.5, 2.0] for every service."""
        for cfg in self.configs:
            tail = cfg["stack_depth_resolution"]
            self.assertTrue(0.5 <= tail <= 2.0,
                            f"stack_depth_resolution {tail} out of [0.5, 2.0] for {cfg['service_id']}")

    def test_heap_profile_intensity_range(self):
        """Assert heap_profile_intensity is within [0.0, 1.0] for every service."""
        for cfg in self.configs:
            heap = cfg["heap_profile_intensity"]
            self.assertTrue(0.0 <= heap <= 1.0,
                            f"heap_profile_intensity {heap} out of [0.0, 1.0] for {cfg['service_id']}")

    def test_sequence_id_range(self):
        """Assert sequence_id is an integer within [1, 500] for every service."""
        for cfg in self.configs:
            sid = cfg["sequence_id"]
            self.assertTrue(isinstance(sid, int) and not isinstance(sid, bool),
                            f"sequence_id must be int for {cfg['service_id']}")
            self.assertTrue(1 <= sid <= 500,
                            f"sequence_id out of [1, 500] for {cfg['service_id']}")

    def test_unique_sequence_ids_among_enabled(self):
        """Assert no two enabled services share the same sequence_id."""
        enabled_seq = [c["sequence_id"] for c in self.configs if c["enabled"]]
        self.assertEqual(len(enabled_seq), len(set(enabled_seq)),
                         "Enabled services must have unique sequence_ids")

    def test_valid_profile_retention_tier(self):
        """Assert profile_retention_tier is one of the three allowed values for every service."""
        for cfg in self.configs:
            self.assertIn(cfg["profile_retention_tier"], ("HOT_FLAME", "WARM_HISTORY", "COLD_ARCHIVE"),
                          f"Invalid profile_retention_tier for {cfg['service_id']}")

    def test_summary_valid_json(self):
        """Assert allocation_summary.json parses as a JSON object."""
        path = os.path.join(OUTPUT_DIR, "allocation_summary.json")
        with open(path) as f:
            summary = json.load(f)
        self.assertIsInstance(summary, dict)


class TestHardConstraints(unittest.TestCase):
    def setUp(self):
        self.configs = load_jsonl(os.path.join(OUTPUT_DIR, "service_allocations.jsonl"))
        self.services = load_jsonl(os.path.join(INPUT_DIR, "service_catalog.jsonl"))
        self.svc_map = {s["service_id"]: s for s in self.services}
        with open(os.path.join(INPUT_DIR, "profiler_config.json")) as f:
            self.profiler_cfg = json.load(f)
        with open(os.path.join(INPUT_DIR, "conflict_pairs.json")) as f:
            self.conflict_pairs = json.load(f)

    def test_agent_cpu_budget(self):
        """Assert total agent CPU overhead cost of enabled services does not exceed the budget."""
        total = sum(self.svc_map[c["service_id"]]["agent_cpu_cost"] * c["cpu_profile_sampling_hz"]
                    for c in self.configs if c["enabled"])
        budget = self.profiler_cfg["total_agent_cpu_overhead_budget"]
        self.assertLessEqual(total, budget,
                             f"Agent CPU overhead budget exceeded: {total:.1f} > {budget}")

    def test_storage_budget(self):
        """Assert total profile storage cost of enabled services does not exceed the budget."""
        total = sum(self.svc_map[c["service_id"]]["storage_cost"] * c["stack_depth_resolution"]
                    for c in self.configs if c["enabled"])
        budget = self.profiler_cfg["total_profile_storage_budget"]
        self.assertLessEqual(total, budget,
                             f"Profile storage budget exceeded: {total:.1f} > {budget}")

    def test_symbolication_budget(self):
        """Assert total symbolication backend cost of enabled services does not exceed the budget."""
        total = sum(self.svc_map[c["service_id"]]["symbolication_cost"] * c["heap_profile_intensity"]
                    for c in self.configs if c["enabled"])
        budget = self.profiler_cfg["total_symbolication_backend_budget"]
        self.assertLessEqual(total, budget,
                             f"Symbolication backend budget exceeded: {total:.1f} > {budget}")

    def test_minimum_enabled(self):
        """Assert the number of enabled services meets the profiler minimum."""
        n_enabled = sum(1 for c in self.configs if c["enabled"])
        min_required = self.profiler_cfg["min_enabled_services"]
        self.assertGreaterEqual(n_enabled, min_required,
                                f"Too few enabled services: {n_enabled} < {min_required}")

    def test_no_conflict_pairs(self):
        """Assert no conflict pair has both services enabled simultaneously."""
        enabled = {c["service_id"] for c in self.configs if c["enabled"]}
        for pair in self.conflict_pairs:
            a, b = pair["service_a"], pair["service_b"]
            self.assertFalse(a in enabled and b in enabled,
                             f"Conflict pair violated: {a} and {b} both enabled")


class TestScoreThresholds(unittest.TestCase):
    def setUp(self):
        self.result = evaluate(INPUT_DIR, OUTPUT_DIR)

    def test_no_error(self):
        """Assert the evaluate function returns without an error key."""
        self.assertNotIn("error", self.result, self.result.get("error", ""))

    def test_total_score_threshold(self):
        """Assert total_score meets the minimum threshold of 0.74."""
        self.assertGreaterEqual(self.result["total_score"], 0.74,
                                f"Total score {self.result['total_score']} < 0.74")

    def test_detection_score_threshold(self):
        """Assert detection_score meets the minimum threshold of 0.46."""
        self.assertGreaterEqual(self.result["detection_score"], 0.46,
                                f"Detection score {self.result['detection_score']} < 0.46")

    def test_compliance_score_threshold(self):
        """Assert compliance_score meets the minimum threshold of 0.46."""
        self.assertGreaterEqual(self.result["compliance_score"], 0.46,
                                f"Compliance score {self.result['compliance_score']} < 0.46")


class TestAntiShortcut(unittest.TestCase):
    def setUp(self):
        self.configs = load_jsonl(os.path.join(OUTPUT_DIR, "service_allocations.jsonl"))
        self.services = load_jsonl(os.path.join(INPUT_DIR, "service_catalog.jsonl"))

    def test_not_all_disabled(self):
        """Assert at least one service is enabled in the output allocation."""
        n_enabled = sum(1 for c in self.configs if c["enabled"])
        self.assertGreater(n_enabled, 0, "No services enabled")

    def test_stack_depth_resolution_variance(self):
        """Assert stack_depth_resolution values vary across enabled services."""
        enabled = [c for c in self.configs if c["enabled"]]
        self.assertGreater(len(enabled), 0, "No services enabled")
        tails = [c["stack_depth_resolution"] for c in enabled]
        mean_t = sum(tails) / len(tails)
        variance = sum((c - mean_t) ** 2 for c in tails) / len(tails)
        self.assertGreater(variance, 0.001,
                           "stack_depth_resolution values too uniform — tune per service")

    def test_multiple_tiers_used(self):
        """Assert enabled services are distributed across at least 2 distinct profile-retention tiers."""
        enabled = [c for c in self.configs if c["enabled"]]
        tiers = set(c["profile_retention_tier"] for c in enabled)
        self.assertGreaterEqual(len(tiers), 2,
                                "Must route services to at least 2 profile-retention tiers")

    def test_multiple_categories_covered(self):
        """Assert enabled services span at least 8 distinct workload categories."""
        svc_map = {s["service_id"]: s for s in self.services}
        enabled_cats = set()
        for c in self.configs:
            if c["enabled"]:
                enabled_cats.add(svc_map[c["service_id"]]["workload_category"])
        self.assertGreaterEqual(len(enabled_cats), 8,
                                f"Only {len(enabled_cats)} workload categories covered, need >= 8")


if __name__ == "__main__":
    unittest.main()
