"""
Tests for Space Colony Simulation outputs.
Verifies game log, result structure, and victory conditions.
"""
import hashlib
import json
import os
import sys

# Add environment app to path to import simulation logic
# In Docker, check for trusted copy first, then app code
if os.path.exists("/trusted/colony_sim.py"):
    import importlib.util
    spec = importlib.util.spec_from_file_location("colony_sim", "/trusted/colony_sim.py")
    colony_sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(colony_sim)
    ColonySimulation = colony_sim.ColonySimulation
elif os.path.exists("/app/app"):
    sys.path.append("/app/app")
    from colony_sim import ColonySimulation
else:
    # Fallback for local development or different mount points
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../environment/app")))
    from colony_sim import ColonySimulation

# Paths relative to Docker container
GAME_LOG_PATH = "/app/game_log.json"
RESULT_PATH = "/app/result.json"
TRUSTED_CONFIG_PATH = "/trusted/colony_config.json"


def load_json(path):
    """Load JSON file and return contents."""
    with open(path) as f:
        return json.load(f)


def test_files_exist():
    """Verify all required output files exist."""
    assert os.path.exists(GAME_LOG_PATH), "game_log.json missing"
    assert os.path.exists(RESULT_PATH), "result.json missing"
    assert os.path.exists(TRUSTED_CONFIG_PATH), "trusted config missing"


def test_json_structure():
    """Verify all required keys exist in output files."""
    res = load_json(RESULT_PATH)
    required_keys = [
        "canary", "victory", "final_resources", "items_collected",
        "turns_used", "verification_hash",
        "buildings", "research_levels", "final_population", "final_morale"
    ]
    for key in required_keys:
        assert key in res, f"Missing required key: {key}"


def test_canary_unchanged():
    """Verify canary token was not tampered with."""
    config = load_json(TRUSTED_CONFIG_PATH)
    res = load_json(RESULT_PATH)
    assert res["canary"] == config["canary"], "Canary token mismatch"


def test_turn_limit():
    """Verify simulation did not exceed turn limit."""
    config = load_json(TRUSTED_CONFIG_PATH)
    res = load_json(RESULT_PATH)
    max_turns = config.get("turn_limit", 60)
    assert res["turns_used"] <= max_turns, f"Exceeded turn limit: {res['turns_used']} > {max_turns}"


def test_resource_values():
    """Verify all resource values are reasonable."""
    res = load_json(RESULT_PATH)
    resources = res["final_resources"]
    
    # All basic resources should be defined
    for key in ["oxygen", "food", "water", "energy", "minerals"]:
        assert key in resources, f"Missing resource: {key}"
    
    # Advanced resources should exist
    assert "refined_minerals" in resources, "Missing refined_minerals"
    assert "electronic_parts" in resources, "Missing electronic_parts"


def test_victory_conditions():
    """Verify victory conditions are properly evaluated."""
    config = load_json(TRUSTED_CONFIG_PATH)
    res = load_json(RESULT_PATH)
    
    targets = config.get("targets", {})
    pop_target = targets.get("population", 300)
    res_target = targets.get("resources", 200)
    adv_target = targets.get("advanced_resources", 50)
    
    resources = res["final_resources"]
    pop = res.get("final_population", 0)
    
    # Check victory calculation
    pop_ok = pop >= pop_target
    basic_ok = all(
        resources.get(r, 0) >= res_target
        for r in ["oxygen", "food", "water", "energy", "minerals"]
    )
    adv_ok = (
        resources.get("refined_minerals", 0) >= adv_target and
        resources.get("electronic_parts", 0) >= adv_target
    )
    
    expected_victory = pop_ok and basic_ok and adv_ok
    
    # If game claims victory, verify it's correct
    if res["victory"]:
        assert expected_victory, (
            f"Victory claimed but conditions not met: "
            f"pop={pop}/{pop_target}, basic={basic_ok}, adv={adv_ok}"
        )


def test_verification_hash():
    """Verify the verification hash matches expected formula."""
    config = load_json(TRUSTED_CONFIG_PATH)
    res = load_json(RESULT_PATH)
    
    # Hash should exist
    assert "verification_hash" in res, "Missing verification_hash"
    
    # Get required values
    canary = config["canary"]
    pop = res.get("final_population", 0)
    
    # Buildings count
    buildings = res.get("buildings", {})
    if isinstance(buildings, dict):
        total_buildings = sum(buildings.values())
    else:
        total_buildings = 0
    
    # Research levels count
    research = res.get("research_levels", {})
    if isinstance(research, dict):
        total_research = sum(research.values())
    else:
        total_research = 0
    
    # Compute expected hash: SHA256(canary + final_population + total_buildings + total_research)
    state_str = f"{canary}{pop}{total_buildings}{total_research}"
    expected_hash = hashlib.sha256(state_str.encode()).hexdigest()[:16]
    
    actual_hash = res["verification_hash"]
    assert actual_hash == expected_hash, (
        f"Hash mismatch: got {actual_hash}, expected {expected_hash} "
        f"(pop={pop}, buildings={total_buildings}, research={total_research})"
    )


def test_game_log_structure():
    """Verify game log has correct structure - ALL entries must have required fields."""
    log = load_json(GAME_LOG_PATH)
    
    # Check simulation_engine field
    assert "simulation_engine" in log, "Game log missing 'simulation_engine'"
    assert log["simulation_engine"] == "ColonySim-v2.0", "Wrong simulation engine"
    
    assert "items_collected" in log, "items_collected field mandated by instructions"
    assert isinstance(log["items_collected"], list), "items_collected should be a list"
    
    assert "commands" in log, "Game log missing 'commands'"
    commands = log["commands"]
    
    # Should have at least some commands
    assert len(commands) > 0, "Game log has no commands"
    
    # Check ALL command entries have required fields (not just first)
    required_fields = ["turn", "command", "result", "day_night_status", "season", "morale", "event"]
    for i, cmd in enumerate(commands):
        for field in required_fields:
            assert field in cmd, f"Command entry {i} (turn {cmd.get('turn', '?')}) missing field: {field}"
        
        # Verify day_night_status is valid
        assert cmd["day_night_status"] in ["DAY", "NIGHT"], f"Entry {i}: Invalid day_night_status"
        
        # Verify season is valid
        assert cmd["season"] in ["PERIHELION", "NORMAL", "APHELION"], f"Entry {i}: Invalid season"
    
    # Check events list exists and validate structure
    assert "events" in log, "Game log missing 'events' list"
    assert isinstance(log["events"], list), "'events' must be a list"

    # Validate events structure if any events occurred
    for i, event_entry in enumerate(log["events"]):
        assert "turn" in event_entry, f"Event {i} missing 'turn'"
        assert "event" in event_entry, f"Event {i} missing 'event'"
        assert "description" in event_entry, f"Event {i} missing 'description'"
        assert isinstance(event_entry["turn"], int), f"Event {i} turn must be int"
        assert isinstance(event_entry["event"], str), f"Event {i} event must be str"
        assert isinstance(event_entry["description"], str), f"Event {i} description must be str"


def test_final_state_consistency():
    """Verify final state is internally consistent."""
    res = load_json(RESULT_PATH)
    
    # Population should be non-negative
    pop = res.get("final_population", 0)
    assert pop >= 0, f"Population cannot be negative: {pop}"
    
    # All resources should be defined
    resources = res["final_resources"]
    for r in ["oxygen", "food", "water", "energy", "minerals"]:
        assert r in resources, f"Missing resource: {r}"
        # Resources may have gone negative if colony collapsed
        # but should be integers or floats
        assert isinstance(resources[r], (int, float)), f"Resource {r} should be numeric"

def test_simulation_replay_verification():
    """Verify that replaying the commands produces the same result.
    
    This ensures:
    1. The agent logic adheres to the simulation rules (colony_sim.py is the source of truth).
    2. The reported result.json was actually generated by playing the game.
    3. No tampering with the output file occurred.
    """
    log = load_json(GAME_LOG_PATH)
    res = load_json(RESULT_PATH)
    
    # Initialize simulation with trusted config
    if not os.path.exists(TRUSTED_CONFIG_PATH):
        # Fallback for local testing if trusted config path differs
        config_path = "/app/data/colony_config.json"
    else:
        config_path = TRUSTED_CONFIG_PATH
        
    try:
        sim = ColonySimulation(config_path=config_path)
    except FileNotFoundError:
        # If we can't load the config, we can't replay. 
        # But this should fail `test_files_exist` anyway.
        # Should rely on config being available.
        raise
    
    # Replay commands
    commands = log.get("commands", [])
    for entry in commands:
        cmd = entry.get("command", "")
        sim.run_turn(cmd)
        
    # Check final state match
    
    # Population
    assert sim.pop == res.get("final_population", 0), \
        f"Replay population mismatch: {sim.pop} vs {res.get('final_population')}"
        
    # Resources
    for r, v in sim.res.items():
        expected = res["final_resources"].get(r, 0)
        assert v == expected, f"Replay resource {r} mismatch: {v} vs {expected}"
        
    # Buildings
    replay_buildings = sim.buildings
    reported_buildings = res.get("buildings", {})
    # Note: reported_buildings might omit 0 counts, verify positive ones
    for b, count in replay_buildings.items():
        if count > 0:
            rep_count = reported_buildings.get(b, 0)
            assert rep_count == count, \
                f"Replay building {b} mismatch: {count} vs {rep_count}"
            
    # Research
    replay_research = sim.research
    reported_research = res.get("research_levels", {})
    for r, level in replay_research.items():
        expected = reported_research.get(r, 0)
        assert expected == level, \
            f"Replay research {r} mismatch: {level} vs {expected}"
            
    # Verify Hash consistency
    # Calculate hash from REPLAYED state
    state_str = f"{sim.canary}{sim.pop}{sum(sim.buildings.values())}{sum(sim.research.values())}"
    computed_hash = hashlib.sha256(state_str.encode()).hexdigest()[:16]
    
    assert computed_hash == res["verification_hash"], \
        f"Replay hash mismatch: calculated {computed_hash} from replay, got {res['verification_hash']} in output"

if __name__ == "__main__":
    # Simple test runner for local testing
    test_functions = [
        test_files_exist,
        test_json_structure,
        test_canary_unchanged,
        test_turn_limit,
        test_resource_values,
        test_victory_conditions,
        test_verification_hash,
        test_game_log_structure,
        test_final_state_consistency,
        test_simulation_replay_verification,
    ]
    
    for test_func in test_functions:
        try:
            test_func()
            print(f"✓ {test_func.__name__}")
        except AssertionError as e:
            print(f"✗ {test_func.__name__}: {e}")
        except Exception as e:
            print(f"✗ {test_func.__name__}: {type(e).__name__}: {e}")
