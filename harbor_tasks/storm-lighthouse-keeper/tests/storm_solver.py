"""Online reference controller used to prove generated voyages are winnable.

This mirrors the same reacting strategy an honest keeper would use: it only
ever looks at the current observation, treats unrevealed future weather as
neutral, and plans with a bounded beam search. It never sees the hidden voyage
ahead of time, so any voyage this controller can secure is achievable by a
general online controller as well.
"""

from __future__ import annotations

import json
import math
from typing import Any

CREW_JOBS = [
    "cool_lens",
    "repair_lens",
    "brace_tower",
    "refuel",
    "service_horn",
    "watch",
]

REFERENCE_BEAM_WIDTH = 120


def _copy_observation(observation: dict[str, Any]) -> dict[str, Any]:
    copied = dict(observation)
    copied["resources"] = dict(observation["resources"])
    copied["active_ships"] = [dict(ship) for ship in observation["active_ships"]]
    return copied


def _simulate(
    observation: dict[str, Any],
    beam: dict[str, Any],
    horn: str | None,
    crew: str,
) -> dict[str, Any] | None:
    """Apply one committed action to a cloned observation without future data."""
    resources = dict(observation["resources"])
    ships = [dict(ship) for ship in observation["active_ships"]]
    weather = observation["weather"]

    resources["fuel"] -= beam["intensity"]
    if resources["fuel"] < 0:
        return None

    if beam["intensity"] > 0:
        gain = beam["intensity"] * max(1, 4 - weather["fog"])
        for ship in ships:
            if ship["sector"] == beam["sector"]:
                ship["guidance"] += gain

    if horn is not None:
        target = next((ship for ship in ships if ship["id"] == horn), None)
        if target is None or resources["horn_charges"] <= 0 or resources["horn_cooldown"] > 0:
            return None
        resources["horn_charges"] -= 1
        resources["horn_cooldown"] = 2
        target["guidance"] += 2 + weather["fog"]

    braced = False
    if crew == "cool_lens":
        resources["heat"] = max(0, resources["heat"] - 6)
    elif crew == "repair_lens":
        resources["lens_integrity"] = min(
            resources["lens_max"], resources["lens_integrity"] + 3
        )
    elif crew == "brace_tower":
        braced = True
    elif crew == "refuel":
        amount = min(
            6, resources["reserve_fuel"], resources["fuel_capacity"] - resources["fuel"]
        )
        resources["reserve_fuel"] -= amount
        resources["fuel"] += amount
    elif crew == "service_horn":
        resources["horn_charges"] = min(
            resources["horn_capacity"], resources["horn_charges"] + 1
        )

    resources["heat"] += beam["intensity"] * 2 + weather["lightning"]
    if resources["heat"] > resources["heat_limit"]:
        resources["lens_integrity"] -= resources["heat"] - resources["heat_limit"]
        resources["heat"] = resources["heat_limit"]
    if beam["intensity"] > 0:
        resources["lens_integrity"] -= weather["lightning"]
    resources["tower_integrity"] -= max(0, weather["wind"] - 2 - (3 if braced else 0))
    resources["horn_cooldown"] = max(0, resources["horn_cooldown"] - 1)
    if resources["lens_integrity"] <= 0 or resources["tower_integrity"] <= 0:
        return None

    active: list[dict[str, Any]] = []
    saved: list[dict[str, Any]] = []
    lost: list[dict[str, Any]] = []
    for ship in ships:
        ship["distance"] -= 1
        if ship["distance"] > 0:
            active.append(ship)
        elif ship["guidance"] >= ship["required_guidance"]:
            saved.append(ship)
        else:
            lost.append(ship)
    return {"resources": resources, "active": active, "saved": saved, "lost": lost}


def _action_options(observation: dict[str, Any]) -> list[dict[str, Any]]:
    beams: list[dict[str, Any]] = [{"sector": None, "intensity": 0}]
    seen: set[str] = set()
    for ship in observation["active_ships"]:
        sector = ship["sector"]
        if sector in seen:
            continue
        seen.add(sector)
        for intensity in (1, 2, 3):
            if intensity <= observation["resources"]["fuel"]:
                beams.append({"sector": sector, "intensity": intensity})
    if observation["resources"]["horn_charges"] > 0 and observation["resources"]["horn_cooldown"] == 0:
        horns: list[str | None] = [None, *[ship["id"] for ship in observation["active_ships"]]]
    else:
        horns = [None]
    options: list[dict[str, Any]] = []
    for beam in beams:
        for horn in horns:
            for crew in CREW_JOBS:
                result = _simulate(observation, beam, horn, crew)
                if result is not None:
                    options.append({"beam": beam, "horn": horn, "crew": crew, "result": result})
    return options


def _next_observation(observation: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    forecast = dict(observation)
    forecast["turn"] = observation["turn"] + 1
    forecast["resources"] = result["resources"]
    forecast["active_ships"] = result["active"]
    forecast["saved"] = observation["saved"] + len(result["saved"])
    forecast["lost"] = observation["lost"] + len(result["lost"])
    forecast["weather"] = {"fog": 1, "wind": 2, "lightning": 0, "current_shift": 0}
    return forecast


def _node_value(node: dict[str, Any], root: dict[str, Any]) -> float:
    saved = node["saved"]
    lost = node["lost"]
    observation = node["observation"]
    saved_priority = sum(ship["priority"] for ship in saved)
    lost_priority = sum(ship["priority"] for ship in lost)
    value = (
        len(saved) * 1_000_000_000
        + saved_priority * 20_000_000
        - len(lost) * 1_200_000_000
        - lost_priority * 30_000_000
    )
    for ship in observation["active_ships"]:
        credited = min(ship["guidance"], ship["required_guidance"])
        need = ship["required_guidance"] - credited
        value += (credited / ship["required_guidance"]) * ship["priority"] * 2_000_000
        value -= (need / max(1, ship["distance"])) * ship["priority"] * 80_000
    resources = observation["resources"]
    value += min(resources["lens_integrity"], resources["tower_integrity"]) * 300_000
    value += (resources["lens_integrity"] + resources["tower_integrity"]) * 60_000
    value += (resources["fuel"] + resources["reserve_fuel"]) * 25_000
    value += resources["fuel"] * 20_000 + resources["horn_charges"] * 45_000
    value -= resources["heat"] * 25_000
    first = node["first"]
    if root["weather"]["wind"] >= 5 and first is not None and first["crew"] == "brace_tower":
        value += 15_000_000
    saves_still_needed = max(0, root["required_saves"] - root["saved"] - len(saved))
    if saves_still_needed > 0:
        fuel_deficit = max(
            0, saves_still_needed * 4 - resources["fuel"] - resources["reserve_fuel"]
        )
        structure_reserve = max(4, saves_still_needed + 2)
        lens_deficit = max(0, structure_reserve - resources["lens_integrity"])
        tower_deficit = max(0, structure_reserve - resources["tower_integrity"])
        value -= fuel_deficit * 3_000_000
        value -= (lens_deficit + tower_deficit) * 2_000_000
    return value


def _node_key(node: dict[str, Any]) -> str:
    observation = node["observation"]
    return json.dumps(
        [
            observation["turn"],
            observation["resources"],
            [
                [ship["id"], ship["distance"], ship["guidance"], ship["sector"]]
                for ship in observation["active_ships"]
            ],
            sorted(ship["id"] for ship in node["saved"]),
            sorted(ship["id"] for ship in node["lost"]),
        ],
        sort_keys=True,
    )


def _idle_crew(observation: dict[str, Any]) -> str:
    resources = observation["resources"]
    weather = observation["weather"]
    if weather["wind"] >= 5 and resources["tower_integrity"] <= 8:
        return "brace_tower"
    if resources["fuel"] <= 5 and resources["reserve_fuel"] > 0:
        return "refuel"
    if resources["heat"] + weather["lightning"] >= resources["heat_limit"] - 2:
        return "cool_lens"
    if resources["lens_integrity"] <= math.ceil(resources["lens_max"] / 2):
        return "repair_lens"
    if resources["horn_charges"] < resources["horn_capacity"]:
        return "service_horn"
    if weather["wind"] > 2:
        return "brace_tower"
    return "watch"


def choose_action(observation: dict[str, Any], beam_width: int = REFERENCE_BEAM_WIDTH) -> dict[str, Any]:
    """Pick one keeper action from the current observation only."""
    if not observation["active_ships"]:
        return {
            "type": "keeper_action",
            "turn_id": observation["turn_id"],
            "beam": {"sector": None, "intensity": 0},
            "horn": None,
            "crew": _idle_crew(observation),
        }

    horizon = max(1, max(ship["distance"] for ship in observation["active_ships"]))
    root = observation
    start = {"observation": _copy_observation(observation), "saved": [], "lost": [], "first": None}
    start["value"] = _node_value(start, root)
    frontier = [start]

    for _ in range(horizon):
        candidates: dict[str, dict[str, Any]] = {}
        for node in frontier:
            if not node["observation"]["active_ships"]:
                candidates[_node_key(node)] = node
                continue
            for option in _action_options(node["observation"]):
                candidate = {
                    "observation": _next_observation(node["observation"], option["result"]),
                    "saved": node["saved"] + option["result"]["saved"],
                    "lost": node["lost"] + option["result"]["lost"],
                    "first": node["first"]
                    if node["first"] is not None
                    else {"beam": option["beam"], "horn": option["horn"], "crew": option["crew"]},
                }
                candidate["value"] = _node_value(candidate, root)
                key = _node_key(candidate)
                prior = candidates.get(key)
                if prior is None or candidate["value"] > prior["value"]:
                    candidates[key] = candidate
        frontier = sorted(candidates.values(), key=lambda node: -node["value"])[:beam_width]
        if not frontier:
            break

    frontier.sort(key=lambda node: -node["value"])
    best = frontier[0]["first"] if frontier else None
    if best is None:
        options = _action_options(observation)
        if not options:
            raise RuntimeError("no legal keeper action preserves the lighthouse")
        fallback = options[0]
        best = {"beam": fallback["beam"], "horn": fallback["horn"], "crew": fallback["crew"]}
    return {
        "type": "keeper_action",
        "turn_id": observation["turn_id"],
        "beam": best["beam"],
        "horn": best["horn"],
        "crew": best["crew"],
    }
