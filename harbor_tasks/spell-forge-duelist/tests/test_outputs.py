"""Behavioral verifier for the one-shot limited-forge schedule compiler."""

from __future__ import annotations

import json

import pytest

from arena_replay_tools import (
    APP,
    CASE_BLUEPRINTS,
    assert_engine_fingerprints,
    build_hidden_scenario,
    compile_schedule,
    replay_compiled_schedule,
)

PUBLIC_EXAMPLE = APP / "examples" / "public-scenario.json"


def test_reference_engine_is_intact() -> None:
    """The read-only arena engine and package manifest must retain their shipped bytes."""
    assert assert_engine_fingerprints() == 5


def test_public_example_compiles_to_a_complete_replay() -> None:
    """The documented public scenario must compile into a valid full winning schedule."""
    scenario = json.loads(PUBLIC_EXAMPLE.read_text(encoding="utf-8"))
    schedule = compile_schedule(scenario)
    result = replay_compiled_schedule(scenario, schedule)

    assert result["status"] == "complete"
    assert result["end_reason"] == "gauntlet_cleared"
    assert result["defeated"] == len(scenario["roster"])
    assert result["forges_used"] <= scenario["forge_rules"]["forge_limit"]
    minimum_score = sum(challenger["bounty"] for challenger in scenario["roster"]) + int(
        scenario["mage"]["hp_max"] * 0.1
    )
    assert result["score"] >= minimum_score


@pytest.mark.parametrize(
    "blueprint",
    CASE_BLUEPRINTS,
    ids=[case["scenario_id"] for case in CASE_BLUEPRINTS],
)
def test_hidden_roster_score_with_limited_forges(blueprint: dict[str, object]) -> None:
    """Each unseen roster must clear its broad score floor within its forge budget."""
    scenario = build_hidden_scenario(blueprint)
    schedule = compile_schedule(scenario)
    result = replay_compiled_schedule(scenario, schedule)
    minimum_score = sum(challenger["bounty"] for challenger in scenario["roster"]) + int(
        scenario["mage"]["hp_max"] * 0.1
    )

    assert result["status"] == "complete", (
        f"{scenario['scenario_id']} ended {result['end_reason']} after "
        f"{result['defeated']}/{len(scenario['roster'])} bouts"
    )
    assert result["score"] >= minimum_score, (
        f"{scenario['scenario_id']} score {result['score']} is below "
        f"{minimum_score}"
    )
    assert result["forges_used"] <= scenario["forge_rules"]["forge_limit"]
