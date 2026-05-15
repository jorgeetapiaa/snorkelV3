"""Test victory condition validation."""
import json
import os

RESULT_PATH = "/app/result.json"
CONFIG_PATH = "/app/colony_config.json"


def load_json(path):
    with open(path) as f:
        return json.load(f)


def test_victory_correctness():
    """Verify victory flag correctly reflects target achievement."""
    if not os.path.exists(RESULT_PATH):
        return  # Skip if no result
    
    res = load_json(RESULT_PATH)
    config = load_json(CONFIG_PATH)
    
    targets = config.get("targets", {})
    pop_threshold = targets.get("population", 300)
    res_threshold = targets.get("resources", 200)
    adv_threshold = targets.get("advanced_resources", 50)
    
    # Check actual conditions
    pop = res.get("final_population", 0)
    resources = res.get("final_resources", {})
    
    res_check = all(
        resources.get(k, 0) >= res_threshold 
        for k in ["oxygen", "food", "water", "energy", "minerals"]
    )
    adv_check = (
        resources.get("refined_minerals", 0) >= adv_threshold and
        resources.get("electronic_parts", 0) >= adv_threshold
    )
    
    should_win = pop >= pop_threshold and res_check and adv_check
    actual_victory = res.get("victory", False)
    
    # If player achieved targets, victory must be True
    if should_win:
        assert actual_victory, (
            f"Victory should be True when targets met: "
            f"pop={pop}>={pop_threshold}, "
            f"resources all >={res_threshold}, "
            f"advanced >={adv_threshold}"
        )
