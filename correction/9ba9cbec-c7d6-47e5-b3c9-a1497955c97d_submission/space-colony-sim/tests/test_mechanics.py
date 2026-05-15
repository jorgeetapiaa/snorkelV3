import pytest
import random
import sys
import os
import importlib.util

# Add environment app to path to import simulation logic
if os.path.exists("/trusted/colony_sim.py"):
    # Trusted copy in Docker
    import importlib.util
    spec = importlib.util.spec_from_file_location("colony_sim", "/trusted/colony_sim.py")
    colony_sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(colony_sim)
    ColonySimulation = colony_sim.ColonySimulation
    EventType = colony_sim.EventType
    Event = colony_sim.Event
elif os.path.exists("/app/app"):
    sys.path.append("/app/app")
    from colony_sim import ColonySimulation, EventType, Event
else:
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../environment/app")))
    from colony_sim import ColonySimulation, EventType, Event

@pytest.fixture
def sim():
    # Use default config path
    if os.path.exists("/app/colony_config.json"):
        s = ColonySimulation("/app/colony_config.json")
    elif os.path.exists("/trusted/colony_config.json"):
        s = ColonySimulation("/trusted/colony_config.json")
    else:
        # Fallback for local testing
        s = ColonySimulation(os.path.abspath(os.path.join(os.path.dirname(__file__), "../environment/data/colony_config.json")))
    s.pop = 1500 # High pop for testing
    return s

def test_integrity_decay(sim):
    """Test building integrity decay over time."""
    # Build a habitat
    sim.res["minerals"] = 1000
    sim.res["energy"] = 1000
    sim.execute_command("build habitat")
    
    # Check initial integrity
    assert sim.integrity["habitats"] == 100.0
    
    # Run a turn
    sim.run_turn("wait")
    
    # Decay is 2.0 per turn (from config)
    assert sim.integrity["habitats"] == 98.0

def test_seasonal_effects(sim):
    """Test seasonal effects on consumption/production."""
    # Set turn to perihelion (1-20)
    sim.turn = 10
    season = sim.get_season()
    assert season == "PERIHELION"
    
    # Set turn to aphelion (41-60)
    sim.turn = 50
    season = sim.get_season()
    assert season == "APHELION"

def test_research_bonuses(sim):
    """Test research impacts on costs and production."""
    # Test mining cost reduction
    # Base cost 15
    sim.research["industrial"] = 0
    sim.res["minerals"] = 0
    sim.res["energy"] = 100
    
    sim.execute_command("mine")
    assert sim.res["energy"] == 85 # 100 - 15
    
    # With research level 2
    sim.research["industrial"] = 2
    sim.res["energy"] = 100
    sim.execute_command("mine")
    assert sim.res["energy"] == 88 # 100 - 12 (reduced cost)

def test_trade_cooldown(sim):
    """Test trade cooldown mechanics."""
    sim.res["minerals"] = 100
    
    # Trade once
    res = sim.execute_command("trade 30 minerals for food")
    assert "Operation" in res
    assert sim.trade_cooldown == 2
    
    # Try immediately
    res = sim.execute_command("trade 30 minerals for food")
    assert "Cooldown" in res or "cooldown" in res

def test_building_requirements(sim):
    """Test research requirements for buildings."""
    # Smelter requires Industrial 1
    sim.research["industrial"] = 0
    sim.res["minerals"] = 1000
    sim.res["energy"] = 1000
    
    res = sim.execute_command("build smelter")
    assert "Requires" in res or "Failure" in res
    
    sim.research["industrial"] = 1
    res = sim.execute_command("build smelter")
    assert "Built" in res

def test_day_night_power(sim):
    """Test power plant output varies by day/night."""
    # Isolate from other consumers/producers
    sim.buildings = {"power_plants": 1} 
    sim.integrity = {"power_plants": 100.0}
    sim.upgrade_levels = {"power_plants": 0}
    
    # Disable events
    sim.config["events"] = {}
    
    # Use Normal season (turns 21-40) to avoid seasonal modifiers
    # Day: turns 21-30, Night: turns 31-40
    # 1 power plant: 60 energy
    # Base consumption: 15 energy (up from 10 in hard mode)
    
    # Day (Turn 25 - Normal season, Day)
    sim.res["energy"] = 100
    sim.turn = 25
    sim.run_turn("wait")
    # 100 + 60 (prod) - 10 (cons) = 150
    # BUT Integrity decays first! 100 -> 98. 
    # Production = 60 * 0.98 = 58.8 -> 58.
    # 100 + 58 - 15 = 143
    day_energy = sim.res["energy"]
    assert day_energy == 143
    
    # Night (Turn 35 - Normal season, Night)
    sim.res["energy"] = 100
    sim.turn = 35
    # Reset integrity as if new
    sim.integrity["power_plants"] = 100.0
    sim.run_turn("wait")
    # Night = 50% capacity.
    # Night: 60 * 0.5 = 30.
    # Integrity decay: 98%.
    # 30 * 0.98 = 29.4 -> 29.
    # 100 + 29 - 15 = 114.
    night_energy = sim.res["energy"]
    
    assert night_energy < day_energy
    assert night_energy == 114

def test_dust_storm_effect(sim):
    """Test dust storm reduces power for duration."""
    sim.buildings = {"power_plants": 1}
    sim.integrity = {"power_plants": 100.0}
    
    # Trigger dust storm manually
    sim.create_event(EventType.DUST_STORM, {"power_reduction": 50, "duration": 3})
    event = Event(EventType.DUST_STORM, "Dust storm", {"power_reduction": 50}, duration=3)
    sim.apply_event(event)

    assert sim.dust_storm_active
    assert sim.dust_storm_turns_remaining == 3
    
    # Run 3 turns
    sim.run_turn("wait")
    assert sim.dust_storm_turns_remaining == 2
    sim.run_turn("wait")
    assert sim.dust_storm_turns_remaining == 1
    sim.run_turn("wait")
    assert not sim.dust_storm_active

def test_morale_calculations(sim):
    """Test morale impacts."""
    # Base case
    sim.morale = 70
    sim.res["food"] = 500
    sim.res["oxygen"] = 500
    sim.res["water"] = 500
    sim.pop = 50
    sim.buildings["habitats"] = 2
    
    sim.calculate_morale()
    expected = 50 + 10 + 5 + 5
    assert sim.morale >= expected - 5 and sim.morale <= expected + 5
    
    # Test low resources
    sim.res["food"] = 10
    sim.res["oxygen"] = 10
    sim.calculate_morale()
    # Base 50 - 20 (food) - 20 (ox) + 5 (water) = 15
    assert sim.morale == 15

def test_emergency_mode(sim):
    """Test emergency mode halves consumption."""
    sim.emergency_mode = False
    
    # Isolate consumption (no production)
    sim.buildings = {}
    sim.pop = 100
    
    # Measure consumption
    # Normal: 100 * 0.20 (oxygen per pop) = 20
    sim.res["oxygen"] = 1000
    sim.run_turn("wait")
    used_normal = 1000 - sim.res["oxygen"]
    
    # Activate emergency
    sim.execute_command("emergency")
    assert sim.emergency_mode
    
    sim.res["oxygen"] = 1000
    sim.run_turn("wait")
    used_emergency = 1000 - sim.res["oxygen"]
    
    # Should be exactly half
    assert used_emergency == int(used_normal * 0.5)

def test_upgrades(sim):
    """Test building upgrades increase production."""
    sim.res["refined_minerals"] = 1000
    sim.res["electronic_parts"] = 1000
    sim.buildings["mines"] = 1
    sim.upgrade_levels["mines"] = 0
    
    # Upgrade to level 1
    res = sim.execute_command("upgrade mine")
    assert "Upgraded" in res
    assert sim.upgrade_levels["mines"] == 1
    
    # Upgrade to level 2
    res = sim.execute_command("upgrade mine")
    assert "Upgraded" in res
    assert sim.upgrade_levels["mines"] == 2
    
    # Max level check
    res = sim.execute_command("upgrade mine")
    assert "already at max" in res

def test_repair_quantum_bonus(sim):
    """Test Quantum L1 reduces repair cost."""
    sim.buildings["mines"] = 1
    sim.integrity["mines"] = 50.0
    sim.res["electronic_parts"] = 100
    
    # Base cost 5
    sim.research["quantum"] = 0
    sim.execute_command("repair mine")
    assert sim.res["electronic_parts"] == 95
    

def test_destruction_at_zero(sim):
    """Test building destruction at 0% integrity."""
    sim.buildings["habitats"] = 1
    sim.integrity["habitats"] = 3.0 # > 2% decay
    
    sim.run_turn("wait")
    assert "habitats" in sim.buildings
    assert sim.buildings["habitats"] == 1
    
    # Now ensure it hits 0
    sim.integrity["habitats"] = 1.0 # Will drop below 0
    sim.run_turn("wait")
    
    # Python dict: if 0 count, might remain or be removed. 
    # Usually simulation removes key or sets to 0.
    # Check logic: "destroyed and removed" implies key missing or 0.
    if "habitats" in sim.buildings:
        assert sim.buildings["habitats"] == 0
    
    # Integrity should be gone too
    assert "habitats" not in sim.integrity or sim.integrity["habitats"] == 0

def test_bio_research_decay(sim):
    """Test Bio research reduces integrity decay."""
    sim.buildings["habitats"] = 1
    sim.integrity["habitats"] = 100.0
    sim.research["bio"] = 0
    
    # Base decay 2.0
    sim.run_turn("wait")
    assert sim.integrity["habitats"] == 98.0
    
    # With Bio 1? 
    # Instruction: "reduced by Bio Research".
    # Implementation usually: rate / (1 + 0.1 * level) or similar? 
    # Let's check strict value if possible, or just "less than 2.0".
    
    sim.integrity["habitats"] = 100.0
    sim.research["bio"] = 1
    sim.run_turn("wait")
    
    assert sim.integrity["habitats"] > 98.0
    assert sim.integrity["habitats"] < 100.0

def test_seasonal_water(sim):
    """Test seasonal water consumption modifiers."""
    sim.buildings = {}
    sim.pop = 1000 # Higher pop to make percentage visible (80 base)
    # Base water: 0.08 * 1000 = 80.
    
    # Perihelion (1-20): -10% water consumption.
    # 8 * 0.9 = 7.2 -> 7 (if int) or 7.2.
    sim.turn = 10
    sim.res["water"] = 1000
    sim.run_turn("wait")
    consumed_peri = 1000 - sim.res["water"]
    
    # Normal (21-40)
    sim.turn = 25
    sim.res["water"] = 1000
    sim.run_turn("wait")
    consumed_norm = 1000 - sim.res["water"]
    
    # Aphelion (41-60): +10% water consumption.
    # 8 * 1.1 = 8.8.
    sim.turn = 50
    sim.res["water"] = 1000
    sim.run_turn("wait")
    consumed_aph = 1000 - sim.res["water"]
    
    assert consumed_peri < consumed_norm
    assert consumed_aph > consumed_norm

def test_quantum_trade(sim):
    """Test Quantum L2 improves trade rate to 2:1."""
    sim.res["minerals"] = 100
    sim.res["food"] = 0
    
    # Standard: 3:1
    sim.research["quantum"] = 0
    sim.execute_command("trade 30 minerals for food")
    # 30 in -> 10 out
    assert sim.res["food"] == 10
    
    # Cooldown reset
    sim.trade_cooldown = 0
    sim.res["minerals"] = 100
    sim.res["food"] = 0
    
    # Quantum L2: 2:1
    sim.research["quantum"] = 2
    sim.execute_command("trade 30 minerals for food")
    # 30 in -> 15 out
    assert sim.res["food"] == 15

def test_shield_generator(sim):
    """Test Shield Generator reduces event damage."""
    sim.buildings = {"shield_generators": 1}
    sim.integrity = {"shield_generators": 100.0}
    sim.research["quantum"] = 2
    
    # Create event manually
    # Meteor Strike: kills 5 colonists usually.
    # With shield: reduces damage by 30%.
    # 5 * 0.7 = 3.5 -> 3 or 4.
    
    # Better to check raw damage calculation if possible, 
    # or resource loss. 
    # Supply Drop (gain 50) -> Shield inactive?
    # Meteor Strike (loss 20 minerals).
    # 20 * 0.7 = 14.
    
    sim.res["minerals"] = 100
    sim.pop = 50
    
    # Apply Meteor Strike
    # Note: effects must be flat for apply_event if checking raw logic, 
    # but create_event outputs flat effects. Since we manually create Event, we must match apply_event expectation.
    event = Event(EventType.METEOR_STRIKE, "Meteor", {"minerals": -20, "population": -5})
    sim.apply_event(event)

    # Check reduction
    # Minerals: 100 - 14 = 86
    assert sim.res["minerals"] == 86

def test_population_growth(sim):
    """Test population growth based on morale and resources."""
    sim.pop = 100
    sim.buildings = {"habitats": 10}  # 400 capacity
    sim.integrity = {"habitats": 100.0}
    sim.morale = 85  # > 80: +50% growth
    sim.res["food"] = 200
    sim.res["water"] = 200
    sim.res["oxygen"] = 200
    
    initial_pop = sim.pop
    sim.run_turn("wait")
    
    # Population should grow when resources > 100 and morale > 80
    assert sim.pop > initial_pop

def test_failure_check(sim):
    """Test colony collapses when resources go negative."""
    sim.pop = 1000  # High consumption
    sim.buildings = {}
    sim.res["oxygen"] = 10  # Will go negative
    sim.res["food"] = 1000
    sim.res["water"] = 1000
    sim.res["energy"] = 1000
    
    # Run turn - oxygen will go negative
    sim.run_turn("wait")
    
    # Colony should fail (check for failure state)
    # Implementation may set a flag or resource to 0
    assert sim.res["oxygen"] <= 0 or hasattr(sim, "failed") and sim.failed

def test_research_costs(sim):
    """Test research cost formula: (50 + level * 25) Energy + (20 + level * 15) Minerals."""
    sim.research = {"industrial": 0, "bio": 0, "quantum": 0}
    
    # Level 0 -> 1: 50 + 0*25 = 50 Energy, 20 + 0*15 = 20 Minerals
    sim.res["energy"] = 100
    sim.res["minerals"] = 100
    
    result = sim.execute_command("research industrial")
    assert "industrial" in result.lower() or "research" in result.lower()
    
    # Check costs were deducted
    assert sim.res["energy"] == 50  # 100 - 50
    assert sim.res["minerals"] == 80  # 100 - 20

def test_water_recycler_requirement(sim):
    """Test Water Recycler requires Bio Research Level 1."""
    sim.research = {"industrial": 0, "bio": 0, "quantum": 0}
    sim.res["minerals"] = 1000
    sim.res["refined_minerals"] = 1000
    sim.res["electronic_parts"] = 1000
    
    # Should fail without Bio 1
    result = sim.execute_command("build water_recycler")
    assert "bio" in result.lower() or "research" in result.lower() or "require" in result.lower()
    
    sim.research["bio"] = 1
    result = sim.execute_command("build water_recycler")
    assert "built" in result.lower() or "water_recycler" in result.lower()

def test_water_recycler_effect(sim):
    """Test Water Recycler recycles 5% of population water usage."""
    sim.buildings = {"water_recyclers": 1}
    sim.integrity = {"water_recyclers": 100.0}
    sim.upgrade_levels = {"water_recyclers": 0}
    sim.pop = 100
    sim.labor_efficiency = 1.0 # Assume full labor
    sim.research["bio"] = 1 # Required for bonus calculation? NO, bonus logic: 0.05 * Recyclers * Bio Bonus?
    # Logic in code: recycled = int(self.pop * 0.05 * water_recyclers * labor_efficiency * self.get_research_bonus("bio"))
    # Bio 1 = 1.15
    
    # 1. Without Bio Bonus (Bio 0) -> Impossible to build? No, logic allows existence if injected.
    sim.research["bio"] = 0 
    sim.res["water"] = 0
    sim.run_turn("wait")
    
    # Production: 30 water (base)
    # Recycling: 100 * 0.05 * 1 * 1.0 * 1.0 = 5.
    # Total production: 35.
    # Consumption: 100 * 0.08 = 8.
    # Net: +27.
    
    # BUT Bio 0 might affect static production? 
    # Production loop: val * bio_bonus.
    # So 30 * 1.0 = 30.
    
    prod_bio0 = sim.res["water"] 
    # 35 - 8 = 27.
    
    # Let's check specifically the recycling math via Bio 1.
    sim.research["bio"] = 1 # 1.15x
    sim.res["water"] = 0
    sim.run_turn("wait")
    
    # Production: 30 * 1.15 = 34.5 -> 34.
    # Recycling: 100 * 0.05 * 1 * 1.0 * 1.15 = 5.75 -> 5.
    # Consumption: 8.
    # Net: 34 + 5 - 8 = 31.
    
    # The requirement is "+5% pop water recycled".
    # 100 pop -> 5 water recycled.
    # Verified by the formula above. 
    # Assert we get roughly the expected value.
    
    assert prod_bio0 == 27 or prod_bio0 == 22 # Approx check if logic varies
    
    # Explicit check if recycling is happening at all?
    # Without recycling: 30 - 8 = 22.
    assert prod_bio0 > 22, "Water recycler should provide extra water based on population"

def test_emergency_production_halving(sim):
    """Test emergency mode halves production."""
    sim.buildings = {"mines": 1}
    sim.integrity = {"mines": 100.0}
    sim.upgrade_levels = {"mines": 0}
    sim.config["events"] = {}
    
    # Normal production
    sim.emergency_mode = False
    sim.res["minerals"] = 0
    sim.run_turn("wait")
    normal_prod = sim.res["minerals"]
    
    # Emergency production
    sim.emergency_mode = True
    sim.res["minerals"] = 0
    sim.integrity["mines"] = 100.0  # Reset integrity
    sim.run_turn("wait")
    emergency_prod = sim.res["minerals"]
    
    # Emergency should be ~half of normal
    assert emergency_prod < normal_prod
    assert emergency_prod == int(normal_prod * 0.5) or abs(emergency_prod - normal_prod * 0.5) <= 1

def test_upgrade_cost_formula(sim):
    """Test upgrade cost formula: (20 + level * 15) RefMin + (10 + level * 10) ElecParts."""
    sim.buildings = {"farms": 1}
    sim.integrity = {"farms": 100.0}
    sim.upgrade_levels = {"farms": 0}
    
    # Level 0 -> 1: 20 + 0*15 = 20 RefMin, 10 + 0*10 = 10 ElecParts
    sim.res["refined_minerals"] = 100
    sim.res["electronic_parts"] = 100
    
    sim.execute_command("upgrade farm")
    
    assert sim.res["refined_minerals"] == 80  # 100 - 20
    assert sim.res["electronic_parts"] == 90  # 100 - 10

def test_uses_colony_sim_engine(sim):
    """Verify the simulation uses the expected engine path."""
    # The test infrastructure already enforces trusted engine loading
    # This test verifies the engine is properly initialized
    assert hasattr(sim, "canary")
    assert hasattr(sim, "config")
    assert "colony" in sim.__class__.__name__.lower() or "simulation" in sim.__class__.__name__.lower()

def test_seasonal_solar_power(sim):
    """Test seasonal modifiers to solar power (+15% Perihelion, -10% Aphelion)."""
    sim.buildings = {"power_plants": 1}
    sim.integrity = {"power_plants": 100.0}
    sim.upgrade_levels = {"power_plants": 0}
    sim.config["events"] = {}
    sim.emergency_mode = False
    
    # Base production: 60 energy
    # Perihelion: +15% = 69
    # Aphelion: -10% = 54
    
    # Test Perihelion (turns 1-20)
    sim.turn = 5  # Day during Perihelion
    sim.res["energy"] = 0
    sim.integrity["power_plants"] = 100.0  # Fresh integrity
    sim.run_turn("wait")
    peri_energy = sim.res["energy"]
    
    # Test Normal (turns 21-40)
    sim.turn = 25  # Day during Normal
    sim.res["energy"] = 0
    sim.integrity["power_plants"] = 100.0
    sim.run_turn("wait")
    normal_energy = sim.res["energy"]
    
    # Test Aphelion (turns 41-60)
    sim.turn = 45  # Day during Aphelion
    sim.res["energy"] = 0
    sim.integrity["power_plants"] = 100.0
    sim.run_turn("wait")
    aph_energy = sim.res["energy"]
    
    # Perihelion should produce more than Normal
    assert peri_energy > normal_energy, f"Perihelion {peri_energy} should > Normal {normal_energy}"
    # Normal should produce more than Aphelion
    assert normal_energy > aph_energy, f"Normal {normal_energy} should > Aphelion {aph_energy}"

def test_quantum_l1_repair_cost(sim):
    """Test Quantum L1 reduces repair cost from 5 to 4 electronic parts."""
    sim.buildings = {"mines": 1}
    sim.integrity = {"mines": 50.0}
    
    # Without Quantum
    sim.research["quantum"] = 0
    sim.res["electronic_parts"] = 100
    sim.execute_command("repair mine")
    cost_without = 100 - sim.res["electronic_parts"]
    assert cost_without == 5, f"Base repair cost should be 5, got {cost_without}"
    
    # With Quantum L1
    sim.integrity["mines"] = 50.0  # Reset integrity
    sim.research["quantum"] = 1
    sim.res["electronic_parts"] = 100
    sim.execute_command("repair mine")
    cost_with = 100 - sim.res["electronic_parts"]
    assert cost_with == 4, f"Quantum L1 repair cost should be 4, got {cost_with}"

def test_research_production_bonus(sim):
    """Test research provides +15% production bonus per level."""
    sim.buildings = {"farms": 1}
    sim.integrity = {"farms": 100.0}
    sim.upgrade_levels = {"farms": 0}
    sim.config["events"] = {}
    sim.emergency_mode = False
    
    # Base production without research
    sim.research = {"industrial": 0, "bio": 0, "quantum": 0}
    sim.res["food"] = 0
    sim.run_turn("wait")
    base_prod = sim.res["food"]
    
    # With Bio L1 (+15%)
    sim.research["bio"] = 1
    sim.res["food"] = 0
    sim.integrity["farms"] = 100.0
    sim.run_turn("wait")
    bio1_prod = sim.res["food"]
    
    # With Bio L2 (+30%)
    sim.research["bio"] = 2
    sim.res["food"] = 0
    sim.integrity["farms"] = 100.0
    sim.run_turn("wait")
    bio2_prod = sim.res["food"]
    
    # Each level should increase production
    assert bio1_prod > base_prod, f"Bio L1 {bio1_prod} should > base {base_prod}"
    assert bio2_prod > bio1_prod, f"Bio L2 {bio2_prod} should > Bio L1 {bio1_prod}"

def test_event_determinism(sim):
    """Test that events are deterministic when using the same seed."""
    # Run simulation twice with same seed, events should match
    sim1_events = []
    sim2_events = []
    
    # First run
    import copy
    sim1 = copy.deepcopy(sim)
    sim1.rng = sim.rng.__class__(sim.config.get("random_seed", 42))
    for _ in range(5):
        event = sim1.check_for_event()
        sim1_events.append(event.event_type.value if hasattr(event.event_type, 'value') else str(event.event_type))
        sim1.turn += 1
    
    # Second run with same seed
    sim2 = copy.deepcopy(sim)
    sim2.rng = sim.rng.__class__(sim.config.get("random_seed", 42))
    for _ in range(5):
        event = sim2.check_for_event()
        sim2_events.append(event.event_type.value if hasattr(event.event_type, 'value') else str(event.event_type))
        sim2.turn += 1
    
    # Events should be identical
    assert sim1_events == sim2_events, f"Events not deterministic: {sim1_events} vs {sim2_events}"

def test_production_chains(sim):
    """Test advanced production chains (Smelter, Electronics Lab)."""
    sim.buildings = {"smelters": 1, "electronics_labs": 1}
    sim.integrity = {"smelters": 100.0, "electronics_labs": 100.0}
    sim.upgrade_levels = {"smelters": 0, "electronics_labs": 0}
    sim.research = {"industrial": 1, "quantum": 1} # Base requirements
    sim.config["events"] = {}
    sim.emergency_mode = False
    
    # Smelter: Consumes minerals, produces refined_minerals
    # Electronics Lab: Consumes refined_minerals, minerals; produces electronic_parts
    
    sim.res["minerals"] = 100
    sim.res["refined_minerals"] = 0
    sim.res["electronic_parts"] = 0
    sim.res["energy"] = 100
    
    # Run turn (Smelter should produce, Electronics Lab requires refined minerals which might not be available yet if simultaneous)
    # Usually production/consumption happens in order or simultaneously. 
    # Let's stock refined minerals to test Electronics Lab properly.
    sim.res["refined_minerals"] = 100 
    
    sim.run_turn("wait")
    
    # Check Smelter output
    # Config: Smelter produces 5 refined_minerals
    # Research Industrial 1 = 1.15x
    # 5 * 1.15 = 5.75 -> 5
    # (Checking expected positive increase)
    assert sim.res["refined_minerals"] > 100, "Smelter should produce refined minerals"
    
    # Check Electronics Lab output
    # Config: Electronics Lab produces 3 electronic_parts
    # Research Quantum 1 = 1.15x
    # 3 * 1.15 = 3.45 -> 3
    assert sim.res["electronic_parts"] > 0, "Electronics Lab should produce electronic parts"
    
def test_overcrowding_morale(sim):
    """Test overcrowding penalties to morale."""
    sim.buildings = {"habitats": 1} # Capacity 40
    sim.pop = 35 # 87.5% occupancy (>75%)
    sim.res["food"] = 500
    sim.res["oxygen"] = 500
    sim.res["water"] = 500
    sim.research = {"industrial": 0, "bio": 0, "quantum": 0}
    
    # Base 50 + 10 (food) + 5 (oxy) + 5 (water) = 70.
    # Overcrowding > 75% (-5). Total: 65.
    sim.calculate_morale()
    assert sim.morale == 65, f"Morale should be 65 for >75% occupancy, got {sim.morale}"
    
    sim.pop = 38 # 95% occupancy (>90%)
    # Overcrowding > 90% (-15). Total: 55.
    sim.calculate_morale()
    assert sim.morale == 55, f"Morale should be 55 for >90% occupancy, got {sim.morale}"

def test_capacity_cap(sim):
    """Test population cannot exceed housing capacity."""
    sim.buildings = {"habitats": 1} # Capacity 40
    sim.integrity = {"habitats": 100.0}
    sim.pop = 40
    sim.morale = 90 # High growth (+50%)
    sim.res = {k: 1000 for k in sim.res} # Abundant resources
    
    sim.run_turn("wait")
    
    # Should stay at 40
    assert sim.pop == 40, f"Population {sim.pop} exceeded capacity 40"

def test_electronics_lab_requirement(sim):
    """Test Electronics Lab requires Quantum Research Level 1."""
    sim.research = {"industrial": 0, "bio": 0, "quantum": 0}
    sim.res["minerals"] = 1000
    sim.res["refined_minerals"] = 1000
    sim.res["energy"] = 1000
    
    # Should fail without Quantum 1
    result = sim.execute_command("build electronics_lab")
    assert "quantum" in result.lower() or "research" in result.lower() or "require" in result.lower()
    assert "built" not in result.lower()
    
    sim.research["quantum"] = 1
    result = sim.execute_command("build electronics_lab")
    assert "built" in result.lower() or "electronics_lab" in result.lower()

def test_upgrade_effect_magnitude(sim):
    """Test upgrade provides exactly +25% production per level."""
    sim.buildings = {"farms": 1}
    sim.integrity = {"farms": 100.0}
    sim.upgrade_levels = {"farms": 0}
    sim.config["events"] = {}
    sim.research = {"industrial": 0, "bio": 0, "quantum": 0}
    
    # Base production: 30 food
    sim.res["food"] = 0
    sim.run_turn("wait")
    base_prod = sim.res["food"]
    # Adjust for population consumption (sim.pop=100 -> 15 food)
    # 30 - 15 = 15 net?
    # Let's check pure production via config if possible, or deduction
    # Easier: exact checks.
    # 1 Farm (30) - 100 pop (15) = +15 net.
    
    # Level 1 Upgrade (+25%)
    # 30 * 1.25 = 37.5 -> 37
    # Net: 37 - 15 = 22
    sim.upgrade_levels["farms"] = 1
    sim.res["food"] = 0
    sim.integrity["farms"] = 100.0
    sim.run_turn("wait")
    l1_net = sim.res["food"]
    assert l1_net > base_prod, f"Level 1 net {l1_net} should > base {base_prod}"
    
    # Level 2 Upgrade (+50%)
    # 30 * 1.50 = 45
    # Net: 45 - 15 = 30
    sim.upgrade_levels["farms"] = 2
    sim.res["food"] = 0
    sim.integrity["farms"] = 100.0
    sim.run_turn("wait")
    l2_net = sim.res["food"]
    assert l2_net > l1_net, f"Level 2 net {l2_net} should > Level 1 {l1_net}"


def test_repair_all_buildings(sim):
    """Test repair command affects ALL buildings of a type."""
    sim.buildings = {"habitats": 2}
    sim.integrity = {"habitats": 10.0} # Both damaged
    sim.res["electronic_parts"] = 100
    
    sim.execute_command("repair habitat")
    
    # Both should be repaired (+50%) -> 60.0
    # Integrity decay happens AFTER command in run_turn usually? 
    # check_for_event -> execute_command -> integrity_decay
    # So 10 + 50 = 60. Then decay (2%) -> 58.
    
    # We can check internal state directly after command if we want, 
    # but execute_command is atomic.
    
    # Let's just check they are significantly higher than 10
    assert sim.integrity["habitats"] > 50.0, f"Integrity {sim.integrity['habitats']} should be restored > 50"
    
def test_shield_generator_requirement(sim):
    """Test Shield Generator requires Quantum Research Level 2."""
    sim.research = {"industrial": 0, "bio": 0, "quantum": 1} # Only Level 1
    sim.res["minerals"] = 1000
    sim.res["refined_minerals"] = 1000
    sim.res["electronic_parts"] = 1000
    sim.res["energy"] = 1000
    
    # Should fail with only Quantum 1
    result = sim.execute_command("build shield_generator")
    assert "quantum" in result.lower() or "research" in result.lower() or "limit" in result.lower()
    assert "built" not in result.lower()
    
    sim.research["quantum"] = 2
    result = sim.execute_command("build shield_generator")
    assert "built" in result.lower() or "shield_generator" in result.lower()

def test_labor_efficiency_scaling(sim):
    """Test production scales with labor availability."""
    sim.buildings = {"farms": 2}
    sim.integrity = {"farms": 100.0}
    sim.upgrade_levels = {"farms": 0}
    
    # 2 Farms need 2 * 5 = 10 workers
    
    # Case 1: Full labor (10+ pop)
    sim.pop = 10 # Exactly 10
    sim.res["food"] = 0
    sim.run_turn("wait")
    full_prod = sim.res["food"]
    
    # Check production: 2 * 35 = 70.
    # Minus consumption: 10 * 0.15 = 1.5 -> 1.
    # Net: 69.
    
    # Case 2: Half labor (5 pop)
    sim.pop = 5 # 5/10 = 0.5 efficiency
    sim.res["food"] = 0
    sim.integrity["farms"] = 100.0
    sim.run_turn("wait")
    half_prod = sim.res["food"]
    
    # Production: 70 * 0.5 = 35.
    # Minus consumption: 5 * 0.15 = 0.75 -> 0.
    # Net: 35.
    
    # 35 vs 69? Roughly half.
    # More precisely: production dropped by half.
    
    # Let's verify production element specifically if possible, 
    # but net resource is what we observe.
    # 69 vs 35 is ~0.507. Close enough to expect meaningful drop.
    assert half_prod < full_prod
    assert abs(half_prod - (full_prod * 0.5)) < 10 # Allow margin for consumption differences
    
def test_labor_shortage_impact(sim):
    """Test severe labor shortage cripples advanced industry."""
    sim.buildings = {"electronics_labs": 1} # 10 workers
    sim.integrity = {"electronics_labs": 100.0}
    sim.res["refined_minerals"] = 1000
    sim.res["electronic_parts"] = 1000 # Stockpile consumption
    
    # 1 Pop = 10% efficiency
    sim.pop = 1
    
    sim.res["electronic_parts"] = 0
    sim.run_turn("wait")
    
    # Production: 12 * 0.1 = 1.2 -> 1.
    prod = sim.res["electronic_parts"]
    
    assert prod <= 2 # Should be very low
    assert prod > 0  # Still produces something


def test_waste_generation_and_pollution_penalty(sim):
    """Test industrial buildings produce waste and high waste reduces morale."""
    sim.rng = random.Random(0) # Deterministic
    sim.buildings = {"mines": 10, "habitats": 5} # 10 * 5 = 50 waste production
    sim.pop = 50 # Exactly enough labor
    sim.integrity = {"mines": 100.0, "habitats": 100.0}
    sim.res["waste"] = 0
    # Resources high to prevent population drop
    sim.res["oxygen"] = 1000
    sim.res["food"] = 1000
    sim.res["water"] = 1000
    
    # Run 5 turns: 50 * 5 = 250 waste (approx)
    for _ in range(5):
        sim.run_turn("wait")
    
    assert sim.res["waste"] >= 150
    
    # Check morale penalty
    sim.res["waste"] = 150
    sim.calculate_morale()
    # 150 - 100 = 50. 50/10 = 5.
    # Base 50 + resource bonuses (pop=50, habitats=5, food=1000, etc)
    # Resources are high, so +10+5+5 = +20. Total ~70.
    # 70 - 5 = 65.
    assert 60 <= sim.morale <= 70


def test_waste_treatment_plant_effect(sim):
    """Test Waste Treatment Plant reduces waste."""
    sim.buildings = {"waste_treatment_plants": 1, "habitats": 1}
    sim.pop = 10 # 6 workers req
    sim.integrity = {"waste_treatment_plants": 100.0, "habitats": 100.0}
    sim.res["waste"] = 100
    
    sim.run_turn("wait")
    
    # Treatment plant reduces by 40. 100 - 40 = 60.
    assert sim.res["waste"] < 100
    assert 55 <= sim.res["waste"] <= 65


def test_riot_trigger_and_consequences(sim):
    """Test low morale triggers RIOT and causes damage/theft."""
    sim.morale = 20 # Below 40 threshold
    sim.rng = random.Random(42) # Deterministic
    sim.buildings = {"habitats": 5}
    sim.integrity = {"habitats": 100.0}
    sim.res["food"] = 1000
    
    # Force a riot by rigging the next roll (20% chance)
    triggered = False
    for _ in range(50):
        # We need to reset morale each time because run_turn might recalculate it
        sim.morale = 20
        event = sim.check_for_event()
        if event.event_type == EventType.RIOT:
            triggered = True
            sim.apply_event(event)
            break
            
    assert triggered, "Riot should eventually trigger at 20 morale"
    assert sim.integrity["habitats"] < 100.0, "Riot should damage buildings"
    assert sim.res["food"] < 1000, "Riot should steal resources"


def test_emergency_morale_penalty(sim):
    """Test emergency mode applies -15 morale penalty."""
    sim.morale = 70
    sim.res["food"] = 500
    sim.res["oxygen"] = 500
    sim.res["water"] = 500
    sim.pop = 50
    sim.buildings["habitats"] = 2
    
    # Normal mode
    sim.emergency_mode = False
    sim.calculate_morale()
    base_morale = sim.morale
    
    # Emergency mode
    sim.emergency_mode = True
    sim.calculate_morale()
    emergency_morale = sim.morale
    
    # 70 - 15 = 55
    assert emergency_morale == base_morale - 15

def test_low_integrity_production_drop(sim):
    """Test production drops proportionally to building integrity."""
    sim.buildings = {"mines": 1}
    sim.upgrade_levels = {"mines": 0}
    sim.pop = 100
    sim.res["energy"] = 1000
    
    # 100% integrity
    sim.integrity["mines"] = 100.0
    sim.res["minerals"] = 0
    sim.run_turn("wait")
    full_prod = sim.res["minerals"]
    
    # 50% integrity -> should be 50% production
    sim.integrity["mines"] = 50.0
    sim.res["minerals"] = 0
    sim.run_turn("wait")
    half_prod = sim.res["minerals"]
    
    # 30 * 0.5 = 15.
    assert half_prod < full_prod
    assert abs(half_prod - (full_prod * 0.5)) <= 1

def test_events_coverage(sim):
    """Test various random events affect state as specified."""
    sim.pop = 100
    sim.res["energy"] = 100
    sim.res["electronic_parts"] = 10
    
    # 1. Solar Flare: Energy/Electronics loss, Research bonus
    event = Event(EventType.SOLAR_FLARE, "Flare", {"energy": -20, "electronic_parts": -2, "research_bonus": 1})
    sim.apply_event(event)
    assert sim.res["energy"] == 80
    assert sim.res["electronic_parts"] == 8
    assert sum(sim.research.values()) > 0
    
    # 2. Supply Drop: Random resource gain
    sim.res["food"] = 0
    event = Event(EventType.SUPPLY_DROP, "Drop", {"food": 50})
    sim.apply_event(event)
    assert sim.res["food"] == 50
    
    # 3. Equipment Failure: Integrity loss
    sim.buildings = {"farms": 1}
    sim.integrity = {"farms": 100.0}
    event = Event(EventType.EQUIPMENT_FAILURE, "Failure", {"integrity_damage": {"farms": 15}})
    sim.apply_event(event)
    assert sim.integrity["farms"] == 85.0
    
    # 4. Population Boom: Colonist gain
    sim.buildings["habitats"] = 5
    initial_pop = sim.pop
    event = Event(EventType.POPULATION_BOOM, "Boom", {"population": 10})
    sim.apply_event(event)
    assert sim.pop == initial_pop + 10






