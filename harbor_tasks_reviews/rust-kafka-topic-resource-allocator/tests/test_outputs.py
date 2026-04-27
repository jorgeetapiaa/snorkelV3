"""Test suite for rust-kafka-topic-resource-allocator."""
import hashlib
import json
import os
import sys
import unittest

INPUT_DIR = "/app/task_file/input_data"
OUTPUT_DIR = "/app/task_file/output_data"

sys.path.insert(0, "/tests")
sys.path.insert(0, "/app/task_file/scripts")

MODEL_PY_HASH = "5e021f1e2f22dc9b782fb33bf3f6a63f2245d4f70b5dfaa426df30fc116ee232"

# Hardcoded hash of input files — computed at task creation time; prevents agents
# from bypassing integrity checks by modifying both inputs and input_hash.sha256.
INPUT_FILES_HASH = "3b116d8574e67b9c81ed62d6e86f87963c4cb3a773f657ad6bf744632a79b794"

SORTED_INPUT_FILES = [
    "broker_config.json",
    "compliance.json",
    "consumer_groups.json",
    "topics.jsonl",
]


def load_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def load_json(path):
    with open(path) as f:
        return json.load(f)


class TestInputIntegrity(unittest.TestCase):
    def test_input_files_unchanged(self):
        """Input files must not be modified — compared against hardcoded expected hash."""
        h = hashlib.sha256()
        for fname in SORTED_INPUT_FILES:
            with open(os.path.join(INPUT_DIR, fname), "rb") as fh:
                h.update(fh.read())
        self.assertEqual(h.hexdigest(), INPUT_FILES_HASH,
                         "Input files have been modified — do not alter input data.")

    def test_scoring_model_not_modified(self):
        """model.py must not be modified."""
        model_path = "/app/task_file/scripts/model.py"
        with open(model_path, "rb") as f:
            actual = hashlib.sha256(f.read()).hexdigest()
        self.assertEqual(actual, MODEL_PY_HASH,
                         "model.py was modified — do not alter the scoring model")


class TestOutputExists(unittest.TestCase):
    def test_configurations_exist(self):
        """topic_configurations.jsonl must exist."""
        self.assertTrue(
            os.path.exists(os.path.join(OUTPUT_DIR, "topic_configurations.jsonl"))
        )

    def test_summary_exists(self):
        """allocation_summary.json must exist."""
        self.assertTrue(
            os.path.exists(os.path.join(OUTPUT_DIR, "allocation_summary.json"))
        )


class TestOutputSchema(unittest.TestCase):
    def setUp(self):
        self.cfgs = load_jsonl(os.path.join(OUTPUT_DIR, "topic_configurations.jsonl"))
        self.topics = load_jsonl(os.path.join(INPUT_DIR, "topics.jsonl"))
        self.summary = load_json(os.path.join(OUTPUT_DIR, "allocation_summary.json"))

    def test_all_topics_present(self):
        """All 300 topics must have a configuration entry."""
        self.assertEqual(len(self.cfgs), 300,
                         f"Expected 300 configurations, got {len(self.cfgs)}")

    def test_no_duplicate_topic_ids(self):
        """No duplicate topic_id entries."""
        ids = [c["topic_id"] for c in self.cfgs]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate topic_ids found")

    def test_required_fields(self):
        """Every entry must have required fields."""
        required = {"topic_id", "partition_count", "replication_factor",
                    "retention_bytes_gb", "compression_type", "priority_tier"}
        for cfg in self.cfgs:
            missing = required - cfg.keys()
            self.assertFalse(missing, f"Missing fields {missing} for {cfg.get('topic_id')}")

    def test_partition_count_range(self):
        """partition_count must be integer in [1, 64]."""
        for cfg in self.cfgs:
            pc = cfg["partition_count"]
            self.assertIsInstance(pc, int)
            self.assertGreaterEqual(pc, 1)
            self.assertLessEqual(pc, 64)

    def test_replication_factor_range(self):
        """replication_factor must be integer in [1, 5]."""
        for cfg in self.cfgs:
            rf = cfg["replication_factor"]
            self.assertIsInstance(rf, int)
            self.assertGreaterEqual(rf, 1)
            self.assertLessEqual(rf, 5)

    def test_valid_compression_type(self):
        """compression_type must be one of NONE/SNAPPY/LZ4/ZSTD."""
        valid = {"NONE", "SNAPPY", "LZ4", "ZSTD"}
        for cfg in self.cfgs:
            self.assertIn(cfg["compression_type"], valid,
                          f"Invalid compression_type for {cfg['topic_id']}")

    def test_valid_priority_tier(self):
        """priority_tier must be one of CRITICAL/HIGH/MEDIUM/LOW."""
        valid = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
        for cfg in self.cfgs:
            self.assertIn(cfg["priority_tier"], valid,
                          f"Invalid priority_tier for {cfg['topic_id']}")

    def test_retention_bytes_gb_range(self):
        """retention_bytes_gb must be float in [0.1, 500.0]."""
        for cfg in self.cfgs:
            r = cfg["retention_bytes_gb"]
            self.assertGreaterEqual(r, 0.1)
            self.assertLessEqual(r, 500.0)

    def test_summary_required_fields(self):
        """allocation_summary.json must have required fields."""
        for field in ("total_topics", "total_partitions", "total_disk_gb", "critical_topics_count"):
            self.assertIn(field, self.summary, f"Missing {field} in allocation_summary.json")

    def test_summary_values_match_configurations(self):
        """Summary aggregates must match topic_configurations.jsonl."""
        self.assertEqual(self.summary["total_topics"], 300,
                         f"total_topics={self.summary['total_topics']} != 300")
        expected_partitions = sum(c["partition_count"] for c in self.cfgs)
        self.assertEqual(self.summary["total_partitions"], expected_partitions,
                         f"total_partitions={self.summary['total_partitions']} != {expected_partitions}")
        expected_critical = sum(1 for t in self.topics if t.get("consumer_group_tier") == "CRITICAL")
        self.assertEqual(self.summary["critical_topics_count"], expected_critical,
                         f"critical_topics_count={self.summary['critical_topics_count']} != {expected_critical}")
        expected_disk = round(
            sum(c["retention_bytes_gb"] * c["replication_factor"] for c in self.cfgs), 1
        )
        self.assertAlmostEqual(
            self.summary["total_disk_gb"], expected_disk, places=0,
            msg=f"total_disk_gb={self.summary['total_disk_gb']} != {expected_disk}"
        )


class TestHardConstraints(unittest.TestCase):
    def setUp(self):
        self.cfgs = load_jsonl(os.path.join(OUTPUT_DIR, "topic_configurations.jsonl"))
        self.topics = load_jsonl(os.path.join(INPUT_DIR, "topics.jsonl"))
        self.topic_map = {t["topic_id"]: t for t in self.topics}
        self.broker_cfg = load_json(os.path.join(INPUT_DIR, "broker_config.json"))

    def test_total_partitions_within_limit(self):
        """Total partitions must not exceed broker_count × max_partitions_per_broker."""
        limit = self.broker_cfg["broker_count"] * self.broker_cfg["max_partitions_per_broker"]
        total = sum(c["partition_count"] for c in self.cfgs)
        self.assertLessEqual(total, limit,
                             f"Total partitions {total} exceeds broker capacity {limit}")

    def test_disk_budget_not_exceeded(self):
        """Total disk usage must not exceed 110% of total_disk_budget_gb."""
        budget = self.broker_cfg["total_disk_budget_gb"]
        total = sum(c["retention_bytes_gb"] * c["replication_factor"] for c in self.cfgs)
        self.assertLessEqual(total, budget * 1.10,
                             f"Disk {total:.1f} GB exceeds budget {budget * 1.10:.1f} GB")

    def test_critical_replication_factor(self):
        """CRITICAL consumer group topics must have replication_factor >= 2."""
        for cfg in self.cfgs:
            topic = self.topic_map.get(cfg["topic_id"], {})
            if topic.get("consumer_group_tier") == "CRITICAL":
                self.assertGreaterEqual(cfg["replication_factor"], 2,
                                        f"CRITICAL topic {cfg['topic_id']} has rf < 2")

    def test_replication_factor_le_broker_count(self):
        """replication_factor must not exceed broker_count."""
        broker_count = self.broker_cfg["broker_count"]
        for cfg in self.cfgs:
            self.assertLessEqual(cfg["replication_factor"], broker_count,
                                 f"{cfg['topic_id']} rf={cfg['replication_factor']} > {broker_count} brokers")


class TestScoreThresholds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, "/tests")
        from model_for_tests import evaluate
        cls.result = evaluate(INPUT_DIR, OUTPUT_DIR)

    def test_no_error(self):
        """Evaluation must not return an error or penalty."""
        self.assertNotIn("error", self.result, self.result.get("error", ""))
        self.assertNotIn("penalty", self.result, self.result.get("penalty", ""))

    def test_total_score(self):
        """total_score must be >= 0.78."""
        self.assertGreaterEqual(
            self.result["total_score"], 0.78,
            f"total_score {self.result['total_score']:.4f} < 0.78"
        )

    def test_throughput_score(self):
        """throughput_score must be >= 0.40."""
        self.assertGreaterEqual(
            self.result["throughput_score"], 0.40,
            f"throughput_score {self.result['throughput_score']:.4f} < 0.40"
        )

    def test_lag_compliance_score(self):
        """lag_compliance_score must be >= 0.40."""
        self.assertGreaterEqual(
            self.result["lag_compliance_score"], 0.40,
            f"lag_compliance_score {self.result['lag_compliance_score']:.4f} < 0.40"
        )


class TestAntiShortcut(unittest.TestCase):
    def setUp(self):
        self.cfgs = load_jsonl(os.path.join(OUTPUT_DIR, "topic_configurations.jsonl"))
        self.topics = load_jsonl(os.path.join(INPUT_DIR, "topics.jsonl"))

    def test_multiple_compression_types(self):
        """At least 3 distinct compression types must be used."""
        types = {c["compression_type"] for c in self.cfgs}
        self.assertGreaterEqual(len(types), 3,
                                f"Only {len(types)} compression types used: {types}")

    def test_multiple_replication_factors(self):
        """At least 2 distinct replication factors must be used."""
        rfs = {c["replication_factor"] for c in self.cfgs}
        self.assertGreaterEqual(len(rfs), 2,
                                f"Only {len(rfs)} replication factors: {rfs}")

    def test_multiple_priority_tiers(self):
        """All four priority tiers must be used."""
        tiers = {c["priority_tier"] for c in self.cfgs}
        self.assertGreaterEqual(len(tiers), 4,
                                f"Only {len(tiers)} priority tiers used: {tiers}")

    def test_partition_count_varies(self):
        """partition_count must not be uniform across all topics."""
        pcs = {c["partition_count"] for c in self.cfgs}
        self.assertGreater(len(pcs), 1,
                           "All topics have the same partition_count — tune per topic")
