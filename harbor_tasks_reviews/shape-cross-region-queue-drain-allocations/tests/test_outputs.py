import hashlib
import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path


BASE_DIR = Path("/app/task_file")
if not BASE_DIR.exists():
    BASE_DIR = Path(__file__).resolve().parents[1] / "environment" / "task_file"
if not BASE_DIR.exists():
    BASE_DIR = Path("/task_file")
INPUT_DIR = BASE_DIR / "input_data"
OUTPUT_DIR = BASE_DIR / "output_data"
PLAN_PATH = OUTPUT_DIR / "drain_plan.json"
MODEL_PATH = BASE_DIR / "scripts" / "model.py"
TEST_MODEL_PATH = Path("/tests/model_for_tests.py")
if not TEST_MODEL_PATH.exists():
    TEST_MODEL_PATH = Path(__file__).resolve().parent / "model_for_tests.py"

EXPECTED_HASHES = {
    "queue_shards.json": "9a7d22f6e231fde38d3454a71f83aa89d1728d4902741aafbd060829af6cc997",
    "incident_replays.json": "df09484b0c0b824725cdad5d0a1894fa413092cfb47737547a391cfc34e2d7b2",
    "drain_limits.json": "7e11f366559557119b8c6cac9f6209868e9dea01566bc838924a5cab73b3497b",
    "model.py": "db5b2b2149087fb195381d66ec1021e2a64886eaff94e79fc88975f5467c01d6",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


spec = importlib.util.spec_from_file_location("base_model", MODEL_PATH)
base_model = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(base_model)

test_spec = importlib.util.spec_from_file_location("test_model", TEST_MODEL_PATH)
test_model = importlib.util.module_from_spec(test_spec)
assert test_spec.loader is not None
test_spec.loader.exec_module(test_model)

items, scenarios, limits = base_model.load_inputs(INPUT_DIR)
item_idx = {item["item_id"]: item for item in items}


def load_plan():
    return load_json(PLAN_PATH)


class TestInputIntegrity:
    def test_hashes_match(self):
        """Verify the protected inputs and public scorer were not modified."""
        for filename, expected in EXPECTED_HASHES.items():
            path = MODEL_PATH if filename == "model.py" else INPUT_DIR / filename
            assert path.exists(), f"Missing protected file {filename}"
            assert sha256(path) == expected, f"Checksum mismatch for {filename}"


class TestOutputExists:
    def test_output_file_present(self):
        """Verify the expected output file exists."""
        assert PLAN_PATH.exists(), "drain_plan.json is missing"

    def test_output_root_shape(self):
        """Verify the output root contains the required top-level keys."""
        plan = load_plan()
        assert isinstance(plan, dict), "Output root must be an object"
        assert "items" in plan and "summary" in plan, "Output must contain items and summary"


class TestOutputSchema:
    def test_item_entries_have_required_fields(self):
        """Verify every output entry uses the documented schema."""
        plan = load_plan()
        assert isinstance(plan["items"], list) and plan["items"], "items must be a non-empty list"
        for entry in plan["items"]:
            assert set(entry) == {"item_id", "allocation_fraction", "priority_tier", "replication_factor", "enabled"}
            assert isinstance(entry["item_id"], str) and entry["item_id"] in item_idx
            assert isinstance(entry["allocation_fraction"], (int, float))
            assert isinstance(entry["priority_tier"], int) and entry["priority_tier"] >= 0
            assert isinstance(entry["replication_factor"], int) and entry["replication_factor"] >= 0
            assert isinstance(entry["enabled"], bool)

    def test_every_candidate_appears_once(self):
        """Verify the output preserves every queue shard exactly once."""
        plan = load_plan()
        ids = [entry["item_id"] for entry in plan["items"]]
        assert len(ids) == len(items), "Incorrect number of item entries"
        assert len(ids) == len(set(ids)), "Duplicate item ids found"

    def test_summary_matches_plan(self):
        """Verify the summary values are consistent with the chosen enabled queue shards."""
        plan = load_plan()
        enabled = [entry for entry in plan["items"] if entry["enabled"]]
        assert plan["summary"]["enabled_count"] == len(enabled)
        alloc_used = sum(float(entry["allocation_fraction"]) * item_idx[entry["item_id"]]["allocation_cost"] for entry in enabled)
        repl_used = sum(entry["replication_factor"] * item_idx[entry["item_id"]]["replication_cost"] for entry in enabled)
        ctrl_used = sum(entry["priority_tier"] * item_idx[entry["item_id"]]["control_cost"] for entry in enabled)
        assert abs(plan["summary"]["allocation_budget_used"] - alloc_used) < 1e-3
        assert abs(plan["summary"]["replication_budget_used"] - repl_used) < 1e-3
        assert abs(plan["summary"]["control_budget_used"] - ctrl_used) < 1e-3
        assert isinstance(plan["summary"]["projected_total_score"], (int, float))


class TestHardConstraints:
    def test_base_model_accepts_plan(self):
        """Verify the public evaluator accepts the submitted plan."""
        result = base_model.evaluate(INPUT_DIR, OUTPUT_DIR)
        assert not result.get("error"), result.get("error")
        assert not result.get("penalty"), result.get("penalty")

    def test_validator_confirms_constraints(self):
        """Verify direct constraint validation succeeds and the plan stays within the enabled bounds."""
        plan = load_plan()
        violations, usage = base_model.validate_constraints(items, limits, plan["items"])
        assert not violations, f"Constraint violations: {violations[:5]}"
        assert usage["enabled_count"] >= limits["enabled_bounds"]["min"]
        assert usage["enabled_count"] <= limits["enabled_bounds"]["max"]


class TestScoreThresholds:
    def test_total_threshold(self):
        """Verify the stricter hidden scorer clears the overall target."""
        result = test_model.evaluate(INPUT_DIR, OUTPUT_DIR)
        assert result["total_score"] >= 0.72, f"Total score too low: {result['total_score']}"

    def test_primary_subscores(self):
        """Verify the public scorer clears both primary optimization subscores."""
        result = base_model.evaluate(INPUT_DIR, OUTPUT_DIR)
        assert result["resilience_score"] >= 0.40, f"Resilience score too low: {result['resilience_score']}"
        assert result["latency_score"] >= 0.40, f"Latency score too low: {result['latency_score']}"


class TestAntiShortcut:
    def test_parameter_diversity(self):
        """Verify the plan uses tuned allocation, priority, and replication values instead of a flat default."""
        plan = load_plan()
        enabled = [entry for entry in plan["items"] if entry["enabled"]]
        allocations = {round(float(entry["allocation_fraction"]), 2) for entry in enabled}
        priorities = {entry["priority_tier"] for entry in enabled}
        replications = {entry["replication_factor"] for entry in enabled}
        assert len(enabled) >= 96, "Plan enables too few queue shards"
        assert len(allocations) >= 5, "Allocation choices are too uniform"
        assert len(priorities) >= 4, "Priority tiers are too uniform"
        assert len(replications) >= 3, "Replication factors are too uniform"

    def test_region_family_distribution(self):
        """Verify the plan is spread across regions and queue families instead of concentrating in one slice."""
        plan = load_plan()
        enabled = [entry for entry in plan["items"] if entry["enabled"]]
        region_counts = Counter(item_idx[entry["item_id"]]["region"] for entry in enabled)
        family_counts = Counter(item_idx[entry["item_id"]]["queue_family"] for entry in enabled)
        assert len([region for region, count in region_counts.items() if count >= 8]) >= 8, "Plan under-covers regions"
        assert len([family for family, count in family_counts.items() if count >= 7]) >= 10, "Plan under-covers queue families"

    def test_nontrivial_drain_shape(self):
        """Verify the enabled plan shows real balancing instead of a constant high-allocation shortcut."""
        plan = load_plan()
        enabled = [entry for entry in plan["items"] if entry["enabled"]]
        bridge_band = sum(
            1
            for entry in enabled
            if item_idx[entry["item_id"]]["region_role"] == "bridge"
            and 0.41 <= float(entry["allocation_fraction"]) <= 0.63
            and entry["priority_tier"] >= 4
            and entry["replication_factor"] >= 2
        )
        family_priority = defaultdict(int)
        for entry in enabled:
            if entry["priority_tier"] >= 3:
                family_priority[item_idx[entry["item_id"]]["queue_family"]] += 1
        region_allocation = defaultdict(float)
        for entry in enabled:
            region_allocation[item_idx[entry["item_id"]]["region"]] += float(entry["allocation_fraction"])
        spread = max(region_allocation.values()) - min(region_allocation.values())
        assert bridge_band >= 3, "Too few bridge shards received elevated coordinated drain settings"
        assert min(family_priority.values(), default=0) >= 2, "High-priority coverage is too concentrated"
        assert spread <= 8.0, "Allocation is too concentrated into a small region set"
