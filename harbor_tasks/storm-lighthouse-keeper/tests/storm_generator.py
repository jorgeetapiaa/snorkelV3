"""Procedural hidden-voyage generator for the storm lighthouse verifier.

Every verifier run deals fresh, randomized storms with opaque voyage ids so a
controller cannot memorize a fixed set of fixtures or branch on a voyage name.
Bounds are chosen so a competent online keeper can survive; the caller still
proves each candidate is winnable with the reference controller before using it.
"""

from __future__ import annotations

import random
from typing import Any

SECTOR_POOL = [
    "north",
    "south",
    "east",
    "west",
    "reef",
    "cliff",
    "harbor",
    "shoal",
    "open",
    "cove",
    "point",
    "sound",
    "channel",
    "bar",
]

SHIP_POOL = [
    "ALDER",
    "BRIAR",
    "CANDLE",
    "DOVE",
    "EMBER",
    "FABLE",
    "GARNET",
    "HALO",
    "IVORY",
    "JETTY",
    "KELP",
    "LARK",
    "MARLIN",
    "NOVA",
    "ORCA",
    "PEARL",
    "QUAY",
    "RIVET",
    "SABLE",
    "TIDE",
    "URCHIN",
    "VELA",
    "WREN",
    "YAWL",
]


def _weather(rng: random.Random, turn: int, turns: int) -> dict[str, int]:
    late = turn >= turns - 2
    fog = rng.choice([0, 0, 1, 1, 2])
    wind = rng.randint(1, 3) if late else rng.randint(1, 5)
    lightning = 0 if late else rng.choice([0, 0, 1, 2])
    current_shift = rng.choice([-1, 0, 0, 1])
    return {
        "fog": fog,
        "wind": wind,
        "lightning": lightning,
        "current_shift": current_shift,
    }


def _resources(rng: random.Random) -> dict[str, int]:
    fuel_capacity = rng.randint(12, 15)
    lens_max = rng.randint(12, 15)
    tower_max = rng.randint(14, 17)
    horn_capacity = rng.randint(3, 4)
    return {
        "fuel": fuel_capacity,
        "fuel_capacity": fuel_capacity,
        "reserve_fuel": rng.randint(26, 34),
        "heat": 0,
        "heat_limit": rng.randint(11, 14),
        "lens_integrity": lens_max,
        "lens_max": lens_max,
        "tower_integrity": tower_max,
        "tower_max": tower_max,
        "horn_charges": rng.randint(2, 3),
        "horn_capacity": horn_capacity,
    }


def generate_voyage(rng: random.Random) -> dict[str, Any]:
    """Build one structurally valid randomized voyage with an opaque id."""
    sectors = rng.sample(SECTOR_POOL, rng.randint(3, 5))
    turns = rng.randint(12, 16)
    num_ships = rng.randint(5, 6)
    ship_ids = rng.sample(SHIP_POOL, num_ships)

    events: list[dict[str, Any]] = [
        {"weather": _weather(rng, turn, turns), "arrivals": []} for turn in range(turns)
    ]
    latest_arrival = max(1, turns - 5)
    for ship_id in ship_ids:
        distance = rng.randint(2, 4)
        max_turn = min(latest_arrival, turns - 1 - distance)
        arrival_turn = rng.randint(0, max(0, max_turn))
        guidance_cap = min(13, distance * 4 + 3)
        events[arrival_turn]["arrivals"].append(
            {
                "id": ship_id,
                "sector": rng.choice(sectors),
                "distance": distance,
                "required_guidance": rng.randint(7, max(7, guidance_cap)),
                "priority": rng.randint(2, 5),
            }
        )

    return {
        "voyage_id": "voyage-" + format(rng.getrandbits(48), "012x"),
        "sectors": sectors,
        "turns": turns,
        "required_saves": num_ships,
        "minimum_score": 0,
        "resources": _resources(rng),
        "events": events,
    }
