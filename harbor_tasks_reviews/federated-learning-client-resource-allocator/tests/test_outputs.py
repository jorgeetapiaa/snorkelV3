"""Tests for federated-learning-client-resource-allocator output validation."""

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
    "fl_clients.jsonl":              "fb4dd9aa47f9438b9b4236a4d73b722c65ff8486cc091dc1ba77f14ed81c2bdc",
    "validation_benchmarks.jsonl":   "d17cc4720ea37cdbd4cf4bd44d659a7e1982979b10ab65a908fcc186f80bdc60",
    "coordinator_config.json":       "8cd0b2b9a302e36d2c640707f6cd89801a9f9bf9355f6cca38ab8dce2739bbbe",
    "convergence_requirements.json": "beee61cccbb4ce0260e1e44f19084a10d6d3fd6a4205e52d01f066fc383f4237",
    "client_cohorts.json":           "ea784640ba3f6b69e8b3f1c67bdff9b8d99ebb0e162eb81ef3e2ca2db37ccb23",
    "conflict_pairs.json":           "55696a18b8863a9ad33be09e61d363f79e05ca64b2d78aef4146aab8fb9ab4e7",
}
MODEL_HASH = "177b46b16d35789f8902e6e350f37aef141c4419e3b69468f2105bf3873f0c74"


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
        """Assert client_allocations.jsonl exists in the output directory."""
        path = os.path.join(OUTPUT_DIR, "client_allocations.jsonl")
        self.assertTrue(os.path.exists(path), "client_allocations.jsonl not found")

    def test_summary_exists(self):
        """Assert allocation_summary.json exists in the output directory."""
        path = os.path.join(OUTPUT_DIR, "allocation_summary.json")
        self.assertTrue(os.path.exists(path), "allocation_summary.json not found")


class TestOutputSchema(unittest.TestCase):
    def setUp(self):
        self.configs = load_jsonl(os.path.join(OUTPUT_DIR, "client_allocations.jsonl"))
        self.clients = load_jsonl(os.path.join(INPUT_DIR, "fl_clients.jsonl"))
        self.valid_ids = {c["client_id"] for c in self.clients}

    def test_all_clients_present(self):
        """Assert every client_id from fl_clients.jsonl appears exactly once in output."""
        ids = [c["client_id"] for c in self.configs]
        self.assertEqual(len(ids), len(set(ids)),
                         "Duplicate client_id entries found in output")
        self.assertEqual(set(ids), self.valid_ids,
                         "Not all clients have allocations")

    def test_required_fields(self):
        """Assert each output entry contains all seven required fields."""
        required = {"client_id", "enabled", "local_epochs_fraction",
                    "personalization_weight", "gradient_clipping_threshold",
                    "sequence_id", "round_tier"}
        for cfg in self.configs:
            self.assertTrue(required.issubset(cfg.keys()),
                            f"Missing fields in allocation for {cfg.get('client_id', '?')}")

    def test_enabled_is_boolean(self):
        """Assert the enabled field is a Python bool for every client entry."""
        for cfg in self.configs:
            self.assertIsInstance(cfg["enabled"], bool,
                                  f"enabled must be bool for {cfg['client_id']}")

    def test_personalization_weight_range(self):
        """Assert personalization_weight is within [0.5, 2.0] for every client."""
        for cfg in self.configs:
            pw = cfg["personalization_weight"]
            self.assertTrue(0.5 <= pw <= 2.0,
                            f"personalization_weight {pw} out of [0.5, 2.0] for {cfg['client_id']}")

    def test_local_epochs_fraction_range(self):
        """Assert local_epochs_fraction is within [0.0, 1.0] for every client."""
        for cfg in self.configs:
            epf = cfg["local_epochs_fraction"]
            self.assertTrue(0.0 <= epf <= 1.0,
                            f"local_epochs_fraction {epf} out of [0.0, 1.0] for {cfg['client_id']}")

    def test_gradient_clipping_threshold_range(self):
        """Assert gradient_clipping_threshold is within [0.0, 1.0] for every client."""
        for cfg in self.configs:
            gct = cfg["gradient_clipping_threshold"]
            self.assertTrue(0.0 <= gct <= 1.0,
                            f"gradient_clipping_threshold {gct} out of [0.0, 1.0] for {cfg['client_id']}")

    def test_sequence_id_range(self):
        """Assert sequence_id is an integer within [1, 500] for every client."""
        for cfg in self.configs:
            sid = cfg["sequence_id"]
            self.assertTrue(isinstance(sid, int) and not isinstance(sid, bool),
                            f"sequence_id must be int for {cfg['client_id']}")
            self.assertTrue(1 <= sid <= 500,
                            f"sequence_id out of [1, 500] for {cfg['client_id']}")

    def test_unique_sequence_ids_among_enabled(self):
        """Assert no two enabled clients share the same sequence_id."""
        enabled_seq = [c["sequence_id"] for c in self.configs if c["enabled"]]
        self.assertEqual(len(enabled_seq), len(set(enabled_seq)),
                         "Enabled clients must have unique sequence_ids")

    def test_valid_round_tier(self):
        """Assert round_tier is one of the three allowed values for every client."""
        for cfg in self.configs:
            self.assertIn(cfg["round_tier"], ("FAST_ROUND", "STANDARD_ROUND", "SLOW_ROUND"),
                          f"Invalid round_tier for {cfg['client_id']}")

    def test_summary_valid_json(self):
        """Assert allocation_summary.json parses as a JSON object."""
        path = os.path.join(OUTPUT_DIR, "allocation_summary.json")
        with open(path) as f:
            summary = json.load(f)
        self.assertIsInstance(summary, dict)


class TestHardConstraints(unittest.TestCase):
    def setUp(self):
        self.configs = load_jsonl(os.path.join(OUTPUT_DIR, "client_allocations.jsonl"))
        self.clients = load_jsonl(os.path.join(INPUT_DIR, "fl_clients.jsonl"))
        self.cl_map  = {c["client_id"]: c for c in self.clients}
        with open(os.path.join(INPUT_DIR, "coordinator_config.json")) as f:
            self.coord_cfg = json.load(f)
        with open(os.path.join(INPUT_DIR, "conflict_pairs.json")) as f:
            self.conflict_pairs = json.load(f)

    def test_compute_budget(self):
        """Assert total server compute cost of enabled clients does not exceed the budget."""
        total = sum(self.cl_map[c["client_id"]]["compute_cost"] * c["local_epochs_fraction"]
                    for c in self.configs if c["enabled"])
        budget = self.coord_cfg["total_server_compute_budget"]
        self.assertLessEqual(total, budget,
                             f"Server compute budget exceeded: {total:.1f} > {budget}")

    def test_bandwidth_budget(self):
        """Assert total communication bandwidth cost of enabled clients does not exceed the budget."""
        total = sum(self.cl_map[c["client_id"]]["bandwidth_cost"] * c["personalization_weight"]
                    for c in self.configs if c["enabled"])
        budget = self.coord_cfg["total_communication_bandwidth_budget"]
        self.assertLessEqual(total, budget,
                             f"Communication bandwidth budget exceeded: {total:.1f} > {budget}")

    def test_privacy_budget(self):
        """Assert total privacy epsilon cost of enabled clients does not exceed the budget."""
        total = sum(self.cl_map[c["client_id"]]["privacy_cost"] * c["gradient_clipping_threshold"]
                    for c in self.configs if c["enabled"])
        budget = self.coord_cfg["total_privacy_epsilon_budget"]
        self.assertLessEqual(total, budget,
                             f"Privacy epsilon budget exceeded: {total:.1f} > {budget}")

    def test_minimum_enabled(self):
        """Assert the number of enabled clients meets the coordinator minimum."""
        n_enabled = sum(1 for c in self.configs if c["enabled"])
        min_required = self.coord_cfg["min_enabled_clients"]
        self.assertGreaterEqual(n_enabled, min_required,
                                f"Too few enabled clients: {n_enabled} < {min_required}")

    def test_no_conflict_pairs(self):
        """Assert no conflict pair has both clients enabled simultaneously."""
        enabled = {c["client_id"] for c in self.configs if c["enabled"]}
        for pair in self.conflict_pairs:
            a, b = pair["client_a"], pair["client_b"]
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
        self.configs = load_jsonl(os.path.join(OUTPUT_DIR, "client_allocations.jsonl"))
        self.clients = load_jsonl(os.path.join(INPUT_DIR, "fl_clients.jsonl"))

    def test_not_all_disabled(self):
        """Assert at least one client is enabled in the output allocation."""
        n_enabled = sum(1 for c in self.configs if c["enabled"])
        self.assertGreater(n_enabled, 0, "No clients enabled")

    def test_personalization_weight_variance(self):
        """Assert personalization_weight values vary across enabled clients."""
        enabled = [c for c in self.configs if c["enabled"]]
        self.assertGreater(len(enabled), 0, "No clients enabled")
        pws = [c["personalization_weight"] for c in enabled]
        mean_pw = sum(pws) / len(pws)
        variance = sum((c - mean_pw) ** 2 for c in pws) / len(pws)
        self.assertGreater(variance, 0.001,
                           "personalization_weight values too uniform — tune per client")

    def test_multiple_tiers_used(self):
        """Assert enabled clients are distributed across at least 2 distinct round tiers."""
        enabled = [c for c in self.configs if c["enabled"]]
        tiers = set(c["round_tier"] for c in enabled)
        self.assertGreaterEqual(len(tiers), 2,
                                "Must route clients to at least 2 round tiers")

    def test_multiple_categories_covered(self):
        """Assert enabled clients span at least 8 distinct client categories."""
        cl_map = {c["client_id"]: c for c in self.clients}
        enabled_cats = set()
        for c in self.configs:
            if c["enabled"]:
                enabled_cats.add(cl_map[c["client_id"]]["client_category"])
        self.assertGreaterEqual(len(enabled_cats), 8,
                                f"Only {len(enabled_cats)} client categories covered, need >= 8")


if __name__ == "__main__":
    unittest.main()
