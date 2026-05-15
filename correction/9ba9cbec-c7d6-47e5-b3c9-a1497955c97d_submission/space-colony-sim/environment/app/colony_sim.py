"""
Martian Colony Simulation Engine v4.0.
"""
import json
import sys
import random
import hashlib
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from typing import List, Tuple


class EventType(Enum):
    METEOR_STRIKE = "METEOR_STRIKE"
    SOLAR_FLARE = "SOLAR_FLARE"
    SUPPLY_DROP = "SUPPLY_DROP"
    EQUIPMENT_FAILURE = "EQUIPMENT_FAILURE"
    POPULATION_BOOM = "POPULATION_BOOM"
    DUST_STORM = "DUST_STORM"
    RADIATION_SURGE = "RADIATION_SURGE"
    RIOT = "RIOT"
    NONE = "NONE"


@dataclass
class Event:
    event_type: EventType
    description: str
    effects: dict
    duration: int = 1  # How many turns the event lasts


class ColonySimulation:
    def __init__(self, config_path="/app/colony_config.json"):
        with open(config_path) as f:
            self.config = json.load(f)
        
        self.canary = self.config["canary"]
        init = self.config["initial_state"]
        self.res = init["resources"].copy()
        if "waste" not in self.res:
            self.res["waste"] = 0
        self.buildings = init["buildings"].copy()
        
        # Initialize integrity for each building type
        self.integrity = {b: 100.0 for b in self.buildings if self.buildings[b] > 0}
        
        # Building upgrade levels (0 = base, 1 = improved, 2 = advanced)
        self.upgrade_levels = {b: 0 for b in self.buildings}
        
        self.pop = init["population"]
        self.research = init["research_branches"].copy()
        self.turn = 1
        self.history = []
        self.events_log = []
        
        # Active effects (events that last multiple turns)
        self.active_effects: List[Tuple[EventType, int, dict]] = []
        
        # Morale system (0-100, affects population growth)
        self.morale = init.get("morale", 70)
        
        # Dust storm tracking
        self.dust_storm_active = False
        self.dust_storm_turns_remaining = 0
        
        # Trade cooldown
        self.trade_cooldown = 0
        
        # Emergency mode (triggered when resources critically low)
        self.emergency_mode = False
        
        # Random seed for deterministic events (seeded from config)
        seed = self.config.get("random_seed", 42)
        self.rng = random.Random(seed)
        
        # Seasons (affects various mechanics)
        self.season = "NORMAL"  # NORMAL, PERIHELION (closer to sun), APHELION (farther from sun)

    def get_day_night(self):
        """Determine day/night status based on 20-turn cycle."""
        cycle = (self.turn - 1) % 20
        return "DAY" if cycle < 10 else "NIGHT"
    
    def get_season(self):
        """Determine season based on 60-turn year cycle."""
        if self.turn <= 20:
            return "PERIHELION"  # Closer to sun: +20% solar, -10% water consumption
        elif self.turn <= 40:
            return "NORMAL"
        else:
            return "APHELION"  # Farther from sun: -20% solar, +10% water consumption
    
    def get_research_bonus(self, branch: str) -> float:
        """Calculate production bonus from research level."""
        level = self.research.get(branch, 0)
        return 1.0 + (level * 0.15)  # 15% bonus per level
    
    def calculate_morale(self):
        """Update morale based on colony conditions."""
        base_morale = 50
        
        # Resource abundance bonuses
        if self.res["food"] > 200:
            base_morale += 10
        if self.res["oxygen"] > 200:
            base_morale += 5
        if self.res["water"] > 150:
            base_morale += 5

        # Overcrowding penalty
        capacity = self.buildings.get("habitats", 0) * 40
        if capacity > 0:
            occupancy = self.pop / capacity
            if occupancy > 0.9:
                base_morale -= 15
            elif occupancy > 0.75:
                base_morale -= 5
        
        # Low resource penalties
        if self.res["food"] < 50:
            base_morale -= 20
        if self.res["oxygen"] < 50:
            base_morale -= 20
        if self.res["energy"] < 30:
            base_morale -= 10

        # Emergency mode penalty
        if self.emergency_mode:
            base_morale -= 15

        # Research bonuses (educated populace)
        total_research = sum(self.research.values())
        base_morale += min(total_research * 2, 15)

        # Pollution penalty
        waste = self.res.get("waste", 0)
        if waste > 100:
            base_morale -= min(int((waste - 100) / 10), 40) # Up to 40 penalty for extreme waste
        
        # Clamp morale
        self.morale = max(10, min(100, base_morale))
    
    def check_for_event(self) -> Event:
        """Check if a random event occurs this turn."""
        events_config = self.config.get("events", {})
        if not events_config:
            return Event(EventType.NONE, "No event this turn.", {})
        
        # Special check for Riots if morale is low
        riot_config = events_config.get("RIOT", {})
        if self.morale < riot_config.get("morale_threshold", 40):
            # 20% chance of riot if morale is below threshold
            if self.rng.random() < 0.20:
                return self.create_event(EventType.RIOT, riot_config)

        roll = self.rng.random()
        cumulative = 0.0
        
        for event_name, event_data in events_config.items():
            if event_name == "RIOT":
                continue # Handled above conditionally
            cumulative += event_data["probability"]
            if roll < cumulative:
                return self.create_event(EventType(event_name), event_data)
        
        return Event(EventType.NONE, "No event this turn.", {})
    
    def create_event(self, event_type: EventType, event_data: dict) -> Event:
        """Create an event with its effects."""
        if event_type == EventType.METEOR_STRIKE:
            # Damage a random building type
            valid_buildings = [b for b, count in self.buildings.items() if count > 0]
            if valid_buildings:
                target = self.rng.choice(valid_buildings)
                integrity_damage = event_data.get("integrity_damage", 25)
                return Event(
                    event_type,
                    f"Meteor strike! {target} damaged by {integrity_damage}%. Lost {event_data['mineral_loss']} minerals.",
                    {
                        "minerals": -event_data["mineral_loss"],
                        "population": -event_data.get("colonist_loss", 5),
                        "integrity_damage": {target: integrity_damage}
                    }
                )
        
        elif event_type == EventType.SOLAR_FLARE:
            return Event(
                event_type,
                f"Solar flare! Electronics damaged. Lost {event_data['energy_loss']} energy, {event_data.get('electronic_parts_loss', 3)} electronic parts.",
                {
                    "energy": -event_data["energy_loss"],
                    "electronic_parts": -event_data.get("electronic_parts_loss", 3),
                    "research_bonus": event_data.get("research_bonus", 0)
                }
            )
        
        elif event_type == EventType.SUPPLY_DROP:
            resources = ["oxygen", "food", "energy", "minerals", "refined_minerals"]
            chosen = self.rng.choice(resources)
            return Event(
                event_type,
                f"Supply drop from Earth! Received {event_data['resource_gain']} {chosen}.",
                {chosen: event_data["resource_gain"]}
            )
        
        elif event_type == EventType.EQUIPMENT_FAILURE:
            affected_buildings = ["farms", "mines", "oxygen_generators"]
            affected = self.rng.choice(affected_buildings)
            if self.buildings.get(affected, 0) > 0:
                return Event(
                    event_type,
                    f"Equipment failure in {affected}! Integrity reduced by {event_data.get('integrity_loss', 15)}%.",
                    {
                        "integrity_damage": {affected: event_data.get("integrity_loss", 15)},
                        "resource_loss": event_data.get("resource_loss", 0)
                    }
                )
        
        elif event_type == EventType.POPULATION_BOOM:
            if self.res["food"] >= event_data.get("food_threshold", 100):
                return Event(
                    event_type,
                    f"Population boom! {event_data['population_gain']} new colonists joined.",
                    {"population": event_data["population_gain"]}
                )
        
        elif event_type == EventType.DUST_STORM:
            duration = event_data.get("duration", 3)
            return Event(
                event_type,
                f"Dust storm approaching! Power production reduced by {event_data.get('power_reduction', 50)}% for {duration} turns.",
                {"power_reduction": event_data.get("power_reduction", 50)},
                duration=duration
            )
        
        elif event_type == EventType.RADIATION_SURGE:
            return Event(
                event_type,
                f"Radiation surge detected! Population health affected. {event_data.get('population_loss', 3)} colonists ill.",
                {
                    "population": -event_data.get("population_loss", 3),
                    "morale_impact": -event_data.get("morale_impact", 10)
                }
            )
        
        elif event_type == EventType.RIOT:
            valid_buildings = [b for b, count in self.buildings.items() if count > 0]
            target = self.rng.choice(valid_buildings) if valid_buildings else None
            damage = event_data.get("building_damage", 30)
            theft = event_data.get("resource_theft_percent", 15)
            
            desc = "Social unrest! A riot broke out due to low morale."
            if target:
                desc += f" {target} damaged by {damage}%."
            desc += f" Resources stolen ({theft}%)."
            
            return Event(
                event_type,
                desc,
                {
                    "integrity_damage": {target: damage} if target else {},
                    "theft": theft
                }
            )
        
        return Event(EventType.NONE, "No event.", {})
    
    def apply_event(self, event: Event):
        """Apply event effects to colony state."""
        if event.event_type == EventType.NONE:
            return
        
        effects = event.effects.copy()

        # Shield Generator: Reduces event damage by 30%
        if self.buildings.get("shield_generators", 0) > 0 and self.integrity.get("shield_generators", 0) > 0:
            shield_mult = 0.7
            # Reduce direct resource/pop losses
            for k in ["oxygen", "food", "water", "energy", "minerals", "refined_minerals", "electronic_parts", "population"]:
                if k in effects and effects[k] < 0:
                    effects[k] = int(effects[k] * shield_mult)
            
            # Reduce integrity damage
            if "integrity_damage" in effects:
                new_dmg = {}
                for b, d in effects["integrity_damage"].items():
                    new_dmg[b] = d * shield_mult
                effects["integrity_damage"] = new_dmg
        
        # Resource changes
        for resource in ["oxygen", "food", "water", "energy", "minerals", "refined_minerals", "electronic_parts", "waste"]:
            if resource in effects:
                self.res[resource] = max(0, self.res.get(resource, 0) + effects[resource])
        
        # Population changes
        if "population" in effects:
            capacity = self.buildings.get("habitats", 0) * 40
            self.pop = max(0, min(capacity, self.pop + effects["population"]))
        
        # Resource theft (Special for RIOT)
        if "theft" in effects:
            theft_mult = 1.0 - (effects["theft"] / 100.0)
            for r in ["food", "water", "energy", "minerals", "refined_minerals"]:
                self.res[r] = int(self.res[r] * theft_mult)
        
        # Integrity damage
        if "integrity_damage" in effects:
            for building, damage in effects["integrity_damage"].items():
                if building in self.integrity:
                    self.integrity[building] = max(0, self.integrity[building] - damage)
        
        # Research bonus
        if "research_bonus" in effects and effects["research_bonus"] > 0:
            # Apply to a random branch
            branches = list(self.research.keys())
            if branches:
                chosen = self.rng.choice(branches)
                self.research[chosen] += effects["research_bonus"]
        
        # Morale impact
        if "morale_impact" in effects:
            self.morale = max(10, min(100, self.morale + effects["morale_impact"]))
        
        # Multi-turn effects
        if event.duration > 1:
            self.active_effects.append((event.event_type, event.duration - 1, effects))
            if event.event_type == EventType.DUST_STORM:
                self.dust_storm_active = True
                self.dust_storm_turns_remaining = event.duration
        
        self.events_log.append({
            "turn": self.turn,
            "event": event.event_type.value,
            "description": event.description
        })

    def execute_command(self, cmd_line):
        parts = cmd_line.lower().split()
        if not parts: 
            return "Wait"
        
        cmd = parts[0]
        stats = self.config["building_stats"]
        
        if cmd == "mine":
            energy_cost = 15
            # Industrial research reduces energy cost
            if self.research.get("industrial", 0) >= 2:
                energy_cost = 12
            if self.res["energy"] >= energy_cost:
                self.res["energy"] -= energy_cost
                base_yield = 30
                # Apply industrial research bonus
                yield_bonus = self.get_research_bonus("industrial")
                actual_yield = int(base_yield * yield_bonus)
                self.res["minerals"] += actual_yield
                return "Mined"
            return "Not enough energy"
            
        elif cmd == "build" and len(parts) > 1:
            b_type = parts[1]
            mapping = {
                "habitat": "habitat",
                "farm": "farm",
                "mine": "mine",
                "smelter": "smelter",
                "electronics_lab": "electronics_lab",
                "power_plant": "power_plant",
                "oxygen_generator": "oxygen_generator",
                "water_recycler": "water_recycler",
                "shield_generator": "shield_generator",
                "waste_treatment_plant": "waste_treatment_plant",
            }
            if b_type not in mapping:
                return f"Unknown building {b_type}"
            
            b_key = mapping[b_type]
            if b_key not in stats:
                return f"Building {b_type} not available"
            
            cost = stats[b_key]["cost"]
            
            req_research = stats[b_key].get("requires_research", {})
            for branch, level in req_research.items():
                if self.research.get(branch, 0) < level:
                    return f"Requires {branch} research level {level}"
            
            if all(self.res.get(r, 0) >= v for r, v in cost.items()):
                for r, v in cost.items(): 
                    self.res[r] -= v
                dict_key = b_key + "s" if not b_key.endswith("s") else b_key
                self.buildings[dict_key] = self.buildings.get(dict_key, 0) + 1
                if dict_key not in self.integrity: 
                    self.integrity[dict_key] = 100.0
                if dict_key not in self.upgrade_levels:
                    self.upgrade_levels[dict_key] = 0
                return "Built"
            return "Not enough resources"

        elif cmd == "research" and len(parts) > 1:
            branch = parts[1]
            if branch not in self.research:
                return f"Unknown research branch {branch}"
            
            current_level = self.research[branch]
            energy_cost = 50 + (current_level * 25)
            mineral_cost = 20 + (current_level * 15)
            
            if self.res["energy"] >= energy_cost and self.res["minerals"] >= mineral_cost:
                self.res["energy"] -= energy_cost
                self.res["minerals"] -= mineral_cost
                self.research[branch] += 1
                return "Researched"
            return "Failure"

        elif cmd == "repair" and len(parts) > 1:
            b_type = parts[1]
            dict_key = b_type + "s" if not b_type.endswith('s') else b_type
            repair_cost = 5
            # Quantum research reduces repair cost
            if self.research.get("quantum", 0) >= 1:
                repair_cost = 4
            if dict_key in self.integrity and self.res.get("electronic_parts", 0) >= repair_cost:
                self.res["electronic_parts"] -= repair_cost
                self.integrity[dict_key] = min(100.0, self.integrity[dict_key] + 50.0)
                return "Repaired"
            return "Failure"

        elif cmd == "upgrade" and len(parts) > 1:
            b_type = parts[1]
            dict_key = b_type + "s" if not b_type.endswith('s') else b_type
            if dict_key not in self.upgrade_levels or self.buildings.get(dict_key, 0) <= 0:
                return f"No {b_type} to upgrade"
            
            current_level = self.upgrade_levels.get(dict_key, 0)
            if current_level >= 2:
                return f"{b_type} already at max upgrade level"
            
            upgrade_cost = {
                "refined_minerals": 20 + (current_level * 15),
                "electronic_parts": 10 + (current_level * 10)
            }
            
            if all(self.res.get(r, 0) >= v for r, v in upgrade_cost.items()):
                for r, v in upgrade_cost.items():
                    self.res[r] -= v
                self.upgrade_levels[dict_key] = current_level + 1
                return "Upgraded"
            return "Not enough resources for upgrade"

        elif cmd == "trade" and len(parts) == 5:
            # trade 30 minerals for food
            if self.trade_cooldown > 0:
                return "Cooldown active"
            
            try:
                amt = int(parts[1])
            except ValueError:
                return "Invalid trade amount"
            
            res_from = parts[2]
            res_to = parts[4]
            
            # Trade rate affected by quantum research
            trade_rate = 3
            if self.research.get("quantum", 0) >= 2:
                trade_rate = 2  # Better trade rates
            
            if self.res.get(res_from, 0) >= amt:
                self.res[res_from] -= amt
                self.res[res_to] = self.res.get(res_to, 0) + (amt // trade_rate)
                self.trade_cooldown = 2
                return "Operation complete"
            return "Failure"

        elif cmd == "emergency":
            self.emergency_mode = not self.emergency_mode
            return f"State: {self.emergency_mode}"
        elif cmd == "wait":
            return "Idle"
        return "Idle"

    def run_turn(self, cmd):
        status = self.get_day_night()
        self.season = self.get_season()
        
        # Check for random events
        event = self.check_for_event()
        event_desc = ""
        if event.event_type != EventType.NONE:
            self.apply_event(event)
            event_desc = f" [EVENT: {event.description}]"
        
        # Process active effects
        new_active = []
        for effect_type, turns_left, effects in self.active_effects:
            if turns_left > 0:
                new_active.append((effect_type, turns_left - 1, effects))
            else:
                # Effect expires
                if effect_type == EventType.DUST_STORM:
                    self.dust_storm_active = False
                    self.dust_storm_turns_remaining = 0
        self.active_effects = new_active
        
        # Update dust storm counter
        if self.dust_storm_turns_remaining > 0:
            self.dust_storm_turns_remaining -= 1
            if self.dust_storm_turns_remaining <= 0:
                self.dust_storm_active = False
        
        # Update trade cooldown
        if self.trade_cooldown > 0:
            self.trade_cooldown -= 1
        
        result = self.execute_command(cmd)
        
        # Integrity Decay
        decay_rate = self.config.get("integrity_decay_rate", 3.0)
        # Bio research slows decay
        if self.research.get("bio", 0) >= 1:
            decay_rate *= 0.85
        for b in self.integrity:
            self.integrity[b] = max(0.0, self.integrity[b] - decay_rate)
            
        # Consumption
        cons = self.config["consumption_per_turn"]
        consumption_mult = 0.5 if self.emergency_mode else 1.0
        
        # Season affects water consumption
        water_season_mult = 1.0
        if self.season == "PERIHELION":
            water_season_mult = 0.9
        elif self.season == "APHELION":
            water_season_mult = 1.1
        
        self.res["oxygen"] -= int(self.pop * cons["oxygen_per_pop"] * consumption_mult)
        self.res["food"] -= int(self.pop * cons["food_per_pop"] * consumption_mult)
        self.res["water"] -= int(self.pop * cons["water_per_pop"] * consumption_mult * water_season_mult)
        self.res["energy"] -= int(cons["energy_base"] * consumption_mult)
    
        # Calculate global labor efficiency (available for all building types)
        # Total jobs = sum(count * workers_per_building)
        total_workers_needed = 0
        stats = self.config["building_stats"]
        for b_key, count in self.buildings.items():
            if count <= 0:
                continue
            norm_key = b_key.rstrip('s')
            if norm_key in ["electronics_lab", "power_plant", "oxygen_generator", "water_recycler", "shield_generator"]:
                # already singular or matches
                pass 
            elif norm_key == "smelter":
                pass
            elif norm_key == "farm":
                pass
            elif norm_key == "mine":
                pass
            elif norm_key == "habitat":
                pass
            # Map plural keys to config keys
            config_key = norm_key
            if b_key == "electronics_labs":
                config_key = "electronics_lab"
            if b_key == "power_plants":
                config_key = "power_plant"
            if b_key == "oxygen_generators":
                config_key = "oxygen_generator"
            if b_key == "water_recyclers":
                config_key = "water_recycler"
            if b_key == "shield_generators":
                config_key = "shield_generator"
            if b_key == "waste_treatment_plants":
                config_key = "waste_treatment_plant"
            
            b_stats = stats.get(config_key, {})
            workers_req = b_stats.get("workers", 0)
            total_workers_needed += count * workers_req
            
        labor_efficiency = 1.0
        if total_workers_needed > 0:
            labor_efficiency = min(1.0, self.pop / total_workers_needed)
        
        # Production
        production_mult = (0.5 if self.emergency_mode else 1.0) * labor_efficiency
        
        for b_key, count in self.buildings.items():
            if count <= 0: 
                continue
            # Normalize key
            norm_key = b_key.rstrip('s')
            # Map plural to singular logic for consistency
            config_key = norm_key
            if b_key == "electronics_labs":
                config_key = "electronics_lab"
            if b_key == "power_plants":
                config_key = "power_plant"
            if b_key == "oxygen_generators":
                config_key = "oxygen_generator"
            if b_key == "water_recyclers":
                config_key = "water_recycler"
            if b_key == "shield_generators":
                config_key = "shield_generator"
            if b_key == "waste_treatment_plants":
                config_key = "waste_treatment_plant"
            
            b_stats = stats.get(config_key, {})
            integ_mult = self.integrity.get(b_key, 100.0) / 100.0
            upgrade_mult = 1.0 + (self.upgrade_levels.get(b_key, 0) * 0.25)  # 25% per upgrade level
            
            # Waste Production
            if "waste_production" in b_stats:
                # Waste production scaled by integrity and production_mult
                waste_gen = int(b_stats["waste_production"] * count * integ_mult * production_mult)
                self.res["waste"] += waste_gen
            
            # Sub-consumption
            sub_cons = b_stats.get("consumption", {})
            for r, v in sub_cons.items():
                self.res[r] -= int(v * count * consumption_mult)
                
            # Production with bonuses
            prod = b_stats.get("production", {})
            for r, v in prod.items():
                val = v * count * integ_mult * production_mult * upgrade_mult
                
                # Apply research bonuses
                if r in ["minerals", "refined_minerals"] and config_key in ["mine", "smelter"]:
                    val *= self.get_research_bonus("industrial")
                elif r in ["food", "oxygen", "water"] and config_key in ["farm", "oxygen_generator", "water_recycler"]:
                    val *= self.get_research_bonus("bio")
                elif r == "electronic_parts":
                    val *= self.get_research_bonus("quantum")
                
                # Power plant special handling
                if r == "energy" and config_key == "power_plant":
                    if status == "NIGHT":
                        val *= 0.50  # 50% capacity at night
                    # Seasonal solar power modifier
                    if self.season == "PERIHELION":
                        val *= 1.15  # +15% during perihelion
                    elif self.season == "APHELION":
                        val *= 0.90  # -10% during aphelion
                    # Dust storm penalty
                    if self.dust_storm_active:
                        dust_reduction = 0.5
                        for effect_type, _, effects in self.active_effects:
                            if effect_type == EventType.DUST_STORM:
                                dust_reduction = effects.get("power_reduction", 50) / 100.0
                                break
                        val *= (1.0 - dust_reduction)
                
                self.res[r] += int(val)

        # Water recycling from oxygen generators
        water_recyclers = self.buildings.get("water_recyclers", 0)
        if water_recyclers > 0:
            recycled = int(self.pop * 0.05 * water_recyclers * labor_efficiency * self.get_research_bonus("bio"))
            self.res["water"] += recycled

        # Shield generator reduces event damage (passive)
        # (Applied in event handling)

        # Calculate morale
        self.res["waste"] = max(0, self.res["waste"])
        self.calculate_morale()
        
        # Population Growth (affected by morale)
        if self.res["oxygen"] > 100 and self.res["food"] > 100 and self.res["water"] > 100:
            capacity = self.buildings.get("habitats", 0) * 40
            if self.pop < capacity:
                # Growth rate affected by morale
                base_growth = 10
                if self.morale >= 80:
                    growth = base_growth + 5
                elif self.morale >= 60:
                    growth = base_growth
                elif self.morale >= 40:
                    growth = base_growth - 3
                else:
                    growth = max(1, base_growth - 7)
                
                # Bio research bonus to growth
                growth = int(growth * self.get_research_bonus("bio"))
                self.pop = min(capacity, self.pop + growth)

        # Check for building destruction
        to_del = [b for b, v in self.integrity.items() if v <= 0]
        for b in to_del:
            del self.integrity[b]
            self.buildings[b] = 0
            if b in self.upgrade_levels:
                del self.upgrade_levels[b]

        self.history.append({
            "turn": self.turn, 
            "command": cmd, 
            "result": result + event_desc, 
            "day_night_status": status,
            "season": self.season,
            "morale": self.morale,
            "event": event.event_type.value if event.event_type != EventType.NONE else None
        })
        self.turn += 1

    def save(self):
        output_dir = Path("/app")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Check victory conditions
        targets = self.config.get("targets", {})
        res_threshold = targets.get("resources", 200)
        adv_threshold = targets.get("advanced_resources", 50)
        pop_threshold = targets.get("population", 300)
        
        res_check = all(v >= res_threshold for k, v in self.res.items() 
                       if k in ["oxygen", "food", "water", "energy", "minerals"])
        adv_check = (self.res.get("refined_minerals", 0) >= adv_threshold and 
                    self.res.get("electronic_parts", 0) >= adv_threshold)
        victory = self.pop >= pop_threshold and res_check and adv_check
        
        result = {
            "canary": self.canary,
            "victory": victory,
            "items_collected": [],
            "final_resources": self.res,
            "buildings": self.buildings,
            "building_integrity": self.integrity,
            "upgrade_levels": self.upgrade_levels,
            "research_levels": self.research,
            "final_population": self.pop,
            "final_morale": self.morale,
            "turns_used": self.turn - 1,
            "events_occurred": len(self.events_log)
        }
        
        # Verification Hash (now includes more state)
        state_str = f"{self.canary}{self.pop}{sum(self.buildings.values())}{sum(self.research.values())}"
        result["verification_hash"] = hashlib.sha256(state_str.encode()).hexdigest()[:16]
        
        with open(output_dir / "result.json", "w") as f:
            json.dump(result, f, indent=2)
            
        with open(output_dir / "game_log.json", "w") as f:
            json.dump({
                "canary": self.canary, 
                "simulation_engine": "ColonySim-v2.0", 
                "items_collected": [],
                "commands": self.history,
                "events": self.events_log
            }, f, indent=2)


def main():
    sim = ColonySimulation()
    for line in sys.stdin:
        line = line.strip()
        if not line or line.lower() == "status": 
            continue
        if line.lower() == "end": 
            break
        sim.run_turn(line)
        if any(v < 0 for v in sim.res.values()) or sim.pop <= 0:
            break
    sim.save()


if __name__ == "__main__":
    main()
