import importlib.util
from collections import Counter, defaultdict
from pathlib import Path


BASE_DIR = Path("/app/task_file")
if not BASE_DIR.exists():
    BASE_DIR = Path(__file__).resolve().parents[1] / "environment" / "task_file"
if not BASE_DIR.exists():
    BASE_DIR = Path("/task_file")
INPUT_DIR = BASE_DIR / "input_data"
OUTPUT_DIR = BASE_DIR / "output_data"
MODEL_PATH = BASE_DIR / "scripts" / "model.py"

spec = importlib.util.spec_from_file_location("base_model", MODEL_PATH)
base_model = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(base_model)


def evaluate(input_dir, output_dir):
    result = base_model.evaluate(input_dir, output_dir)
    if result.get("error") or result.get("penalty"):
        return result

    items, scenarios, limits = base_model.load_inputs(input_dir)
    plan, error = base_model.load_plan(output_dir)
    if error:
        return error

    item_idx = {item["item_id"]: item for item in items}
    enabled = [entry for entry in plan["items"] if entry["enabled"]]

    bridge_band = sum(
        1
        for entry in enabled
        if item_idx[entry["item_id"]]["region_role"] == "bridge"
        and 0.41 <= float(entry["allocation_fraction"]) <= 0.63
        and entry["priority_tier"] >= 4
        and entry["replication_factor"] >= 2
    )
    if bridge_band < 3:
        return {"total_score": 0.0, "penalty": "insufficient bridge-band coverage"}

    family_priority = defaultdict(int)
    for entry in enabled:
        if entry["priority_tier"] >= 3:
            family_priority[item_idx[entry["item_id"]]["queue_family"]] += 1
    if min(family_priority.values(), default=0) < 2:
        return {"total_score": 0.0, "penalty": "insufficient family priority spread"}

    ring_counts = Counter(item_idx[entry["item_id"]]["ownership_ring"] for entry in enabled)
    if max(ring_counts.values(), default=0) > max(limits["ring_caps"].values()):
        return {"total_score": 0.0, "penalty": "ownership ring concentration too high"}

    if result["allocation_budget_used"] > limits["budgets"]["allocation_budget"] * 0.9:
        result["total_score"] = round(max(0.0, result["total_score"] * 0.97), 4)

    if result["total_score"] > 0:
        adj = result["total_score"] * 0.94
        result["total_score"] = round(max(0.0, min(1.0, adj)), 4)
    return result
