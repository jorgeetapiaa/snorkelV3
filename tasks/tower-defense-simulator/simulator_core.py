#!/usr/bin/env python3

import random
import json
from typing import Dict, List, Any
import os

def env_int(key: str, default: int) -> int:
    return int(os.environ.get(key, default))

def env_float(key: str, default: float) -> float:
    return float(os.environ.get(key, default))

def env_bool(key: str, default: bool) -> bool:
    val = os.environ.get(key, str(default))
    return val.lower() in ("1", "true", "yes") if val is not None else default

# ----------------------
# Config
# ----------------------
RNG_SEED = 1234
NUM_WAVES = env_int("NUM_WAVES", 20)
WAVE_SIZE = env_int("WAVE_SIZE", 8)
PROBE_WAVES = env_int("PROBE_WAVES", 3)
MAX_ITERATIONS = env_int("MAX_ITERATIONS", 200)
TICK_DT = env_float("TICK_DT", 0.2)
PATH_LENGTH = env_float("PATH_LENGTH", 100.0)
VERBOSE = env_bool("VERBOSE", True)
BASE_MAX_HP = env_float("BASE_MAX_HP", 1000.0)

# ----------------------
# Tower & Enemy Definitions
# ----------------------
TOWER_DEFS = [
    {"id": "arrow", "damage_types": ["physical"], "base_dps": 10.0, "base_range": 30.0},
    {"id": "fire",  "damage_types": ["fire"],     "base_dps": 8.0, "base_range": 35.0},
    {"id": "magic", "damage_types": ["arcane"],   "base_dps": 12.0, "base_range": 40.0},
]

ENEMY_ARCHETYPES = ["grunt", "shielded", "fire_elemental", "fast"]

ARCHETYPE_STATS = {
    "grunt": {"hp": env_float("HP_GRUNT", 50.0), "speed": 6.0},
    "shielded": {"hp": env_float("HP_SHIELDED", 80.0), "speed": 4.0},
    "fire_elemental": {"hp": env_float("HP_FIRE_ELEMENTAL", 60.0), "speed": 5.0},
    "fast": {"hp": env_float("HP_FAST", 40.0), "speed": 9.0},
}

# ----------------------
# Utilities
# ----------------------
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))

def pretty(obj: Any) -> str:
    return json.dumps(obj, indent=2, default=str)

# ----------------------
# Simulator (Game Engine)
# ----------------------
class Enemy:
    def __init__(self, archetype: str, hp: float, resistances: Dict[str,float], pos: float, speed: float):
        self.archetype = archetype
        self.max_hp = hp
        self.hp = hp
        self.resistances = dict(resistances)
        self.pos = pos
        self.speed = speed
        self.id = f"{archetype}_{random.randrange(1000000)}"

    def is_dead(self) -> bool:
        return self.hp <= 0.0

    def reached_base(self) -> bool:
        return self.pos <= 0.0 and not self.is_dead()

    def take_damage(self, dmg: float, damage_type: str) -> float:
        r = self.resistances.get(damage_type, 0.0)
        effective = dmg * (1.0 - r)
        self.hp -= effective
        return max(0.0, effective)

class Tower:
    def __init__(self, tdef: Dict[str,Any], level: int = 1):
        self.id = tdef["id"]
        self.damage_types = list(tdef["damage_types"])
        self.base_dps = float(tdef["base_dps"])
        self.level = level
        self.base_range = float(tdef.get("base_range", 30.0))

    def dps(self) -> float:
        return self.base_dps * (1.0 + 0.5 * (self.level - 1))

    def range(self) -> float:
        return self.base_range * (1.0 + 0.1 * (self.level - 1))

class Wave:
    def __init__(self, enemies: List[Enemy], index: int):
        self.enemies = enemies
        self.index = index

class Simulator:
    def __init__(self, seed: int = None):
        self.rng = random.Random(seed)
        damage_types = {dt for t in TOWER_DEFS for dt in t["damage_types"]}
        self.archetype_state: Dict[str, Dict[str,float]] = {}
        for arch in ENEMY_ARCHETYPES:
            base = {}
            for dt in damage_types:
                bias = 0.0
                if arch == "fire_elemental" and dt == "fire":
                    bias = 0.3
                if arch == "shielded" and dt == "physical":
                    bias = 0.25
                base[dt] = clamp01(self.rng.uniform(0.0, 0.45) + bias)
            self.archetype_state[arch] = base

    def make_wave(self, wave_index: int) -> Wave:
        enemies = []
        for i in range(WAVE_SIZE):
            archetype = self.rng.choice(ENEMY_ARCHETYPES)
            stats = ARCHETYPE_STATS.get(archetype, {"hp":50.0, "speed":5.0})
            hp = stats["hp"] * self.rng.uniform(0.9, 1.15) * (1.0 + wave_index * 0.01)
            speed = stats["speed"] * self.rng.uniform(0.9, 1.1)
            resist = dict(self.archetype_state[archetype])
            pos = PATH_LENGTH + self.rng.uniform(0.0, 10.0)
            enemies.append(Enemy(archetype=archetype, hp=hp, resistances=resist, pos=pos, speed=speed))
        return Wave(enemies, index=wave_index)

    def run_wave(self, wave: Wave, towers: List[Tower], max_time: float = 90.0) -> Dict[str,Any]:
        time = 0.0
        events = []
        enemies = list(wave.enemies)
        while time < max_time and any(not e.is_dead() and not e.reached_base() for e in enemies):
            for e in enemies:
                if not e.is_dead() and not e.reached_base():
                    e.pos = max(0.0, e.pos - e.speed * TICK_DT)
            for tw in towers:
                total_dps = tw.dps()
                per_type_dps = {dt: total_dps / len(tw.damage_types) for dt in tw.damage_types}
                in_range = [e for e in enemies if not e.is_dead() and e.pos <= tw.range()]
                if not in_range:
                    continue
                target = min(in_range, key=lambda x: x.pos)
                total_effective = 0.0
                for dt_name, dps_val in per_type_dps.items():
                    dmg_amount = dps_val * TICK_DT
                    eff = target.take_damage(dmg_amount, dt_name)
                    total_effective += eff
                    events.append({
                        "time": round(time, 3),
                        "tower": tw.id,
                        "tower_level": tw.level,
                        "damage_type": dt_name,
                        "target_id": target.id,
                        "target_arch": target.archetype,
                        "damage_applied": round(eff, 4),
                        "target_hp": round(max(0.0, target.hp), 4),
                        "target_pos": round(target.pos, 2)
                    })
            time += TICK_DT

        killed = sum(1 for e in enemies if e.is_dead())
        survived = sum(1 for e in enemies if not e.is_dead() and e.reached_base())
        remaining_alive_but_not_at_base = sum(1 for e in enemies if not e.is_dead() and not e.reached_base())
        summary = {
            "wave_index": wave.index,
            "killed": killed,
            "survived_to_base": survived,
            "alive_remaining": remaining_alive_but_not_at_base,
            "duration": round(time, 3),
            "composition": {arch: sum(1 for e in enemies if e.archetype == arch) for arch in ENEMY_ARCHETYPES},
            "events_count": len(events)
        }
        log = {"events": events, "wave_summary": summary}
        self._adapt_after_wave(enemies, towers)
        return log

    def _adapt_after_wave(self, enemies: List[Enemy], towers: List[Tower]):
        type_power = {}
        for t in towers:
            for dt in t.damage_types:
                type_power[dt] = type_power.get(dt, 0.0) + t.base_dps * (1.0 + 0.5 * (t.level - 1))
        total_power = sum(type_power.values()) if type_power else 1.0
        for arch in self.archetype_state.keys():
            for dt, p in type_power.items():
                influence = p / total_power
                change_dir = 1 if self.rng.random() < 0.7 else -1
                change = 0.02 * influence * change_dir
                newr = clamp01(self.archetype_state[arch].get(dt, 0.0) + change)
                jitter = self.rng.uniform(-0.005, 0.01)
                self.archetype_state[arch][dt] = clamp01(newr + jitter)

    def debug_state(self) -> Dict[str,Dict[str,float]]:
        return {arch: dict(self.archetype_state[arch]) for arch in self.archetype_state}

# ----------------------
# File Save Helpers
# ----------------------
def save_json(obj: Any, path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
    if VERBOSE:
        print(f"[save] JSON saved -> {path}")

def save_text(text: str, path: str):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    if VERBOSE:
        print(f"[save] Text saved -> {path}")
