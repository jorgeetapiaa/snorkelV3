#!/usr/bin/env python3
"""Behavioral verifier tests for NetHack rock and tight-passage rules."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

NETHACK_ROOT = Path("/app/nethack")
HARNESS_SOURCE = Path("/tests/tight_passage_behavior.c")
HARNESS_BINARY = Path("/tmp/tight_passage_behavior")


def run(command: list[str], *, timeout: int = 600) -> subprocess.CompletedProcess[str]:
    """Run a verifier command in the NetHack source tree."""
    return subprocess.run(
        command,
        cwd=NETHACK_ROOT,
        text=True,
        capture_output=True,
        timeout=timeout,
        check=False,
    )


@pytest.fixture(scope="session", autouse=True)
def build_behavior_harness() -> None:
    """NetHack and the production-code passage harness should compile."""
    build = run(["make", "all"])
    assert build.returncode == 0, build.stdout + build.stderr

    unixmain = Path("/tmp/unixmain-passage-verifier.o")
    copied = run(["cp", "src/unixmain.o", str(unixmain)])
    assert copied.returncode == 0, copied.stdout + copied.stderr
    renamed_main = run(
        ["objcopy", "--redefine-sym", "main=nethack_unused_main", str(unixmain)]
    )
    assert renamed_main.returncode == 0, renamed_main.stdout + renamed_main.stderr

    objects = sorted(
        str(path)
        for path in (NETHACK_ROOT / "src").glob("*.o")
        if path.name not in {"hacklib.o", "unixmain.o"}
    )
    linked = run(
        [
            "cc",
            "-Iinclude",
            "-O0",
            "-o",
            str(HARNESS_BINARY),
            str(HARNESS_SOURCE),
            str(unixmain),
            *objects,
            "src/hacklib.a",
            "lib/lua/liblua-5.4.8.a",
            "-Wl,--wrap=sobj_at",
            "-lncursesw",
            "-ltinfo",
            "-lm",
            "-ldl",
        ]
    )
    assert linked.returncode == 0, linked.stdout + linked.stderr


def assert_scenario(name: str) -> None:
    """Run one production-code rock or passage scenario."""
    result = run([str(HARNESS_BINARY), name], timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr


def test_undiggable_flag_blocks_stone_and_trees() -> None:
    """Ordinary stone and trees should become solid when marked undiggable."""
    assert_scenario("digging-flags")


def test_nonpassable_and_undiggable_wall_flags_remain_distinct() -> None:
    """Only the non-passable flag should prevent phasing through stone."""
    assert_scenario("passwall-flags")


def test_terrain_flags_cover_shaped_stone_walls() -> None:
    """Digging and phasing flags should apply across the stone-wall family."""
    assert_scenario("wall-family-flags")


def test_sokoban_boulders_block_open_terrain() -> None:
    """A Sokoban boulder should block its square without blocking empty floor."""
    assert_scenario("sokoban-boulder")


def test_sokoban_boulders_block_tunnelers_and_wall_phasers() -> None:
    """Special movement forms should not bypass Sokoban's boulder obstruction."""
    assert_scenario("sokoban-special-movers")


def test_tunneling_respects_tools_and_undiggable_rock() -> None:
    """Natural tunneling should differ from ordinary movement and pick use."""
    assert_scenario("tunneling")


def test_wall_phasing_respects_nonpassable_walls() -> None:
    """Phasing should cross ordinary stone but not special sealed walls."""
    assert_scenario("wall-phasing")


def test_monster_route_planning_respects_wall_flags() -> None:
    """Monster route choices should apply ordinary and sealed-wall rules."""
    assert_scenario("monster-wall-routing")


def test_monster_routes_keep_digging_and_phasing_restrictions_independent() -> None:
    """A route may use either valid ability but must respect both sealed flags."""
    assert_scenario("independent-route-restrictions")


def test_monster_route_planning_matches_tools_to_terrain() -> None:
    """Picks should route through stone and axes should route through trees."""
    assert_scenario("monster-tool-routing")


def test_two_handed_digging_tools_conflict_with_shields() -> None:
    """A shield should prevent route planning with mattocks and battle-axes."""
    assert_scenario("two-handed-tool-routing")


def test_wall_phasers_fit_through_tight_diagonals() -> None:
    """A wall-phasing monster should bypass ordinary squeeze restrictions."""
    assert_scenario("phaser-squeeze")


def test_hero_diagonal_is_tight_only_with_two_blocked_flanks() -> None:
    """One blocked flank should stay passable while two form a hero squeeze."""
    assert_scenario("hero-diagonal-flanks")


def test_monster_diagonal_is_tight_only_with_two_blocked_flanks() -> None:
    """Monster route planning should require both flanks to form a squeeze."""
    assert_scenario("monster-diagonal-flanks")


def test_large_flexible_forms_can_squeeze() -> None:
    """Flexible and insubstantial bodies should differ from large rigid bodies."""
    assert_scenario("flexible-forms")


def test_exact_squeeze_load_boundary_is_allowed() -> None:
    """Exactly 600 weight should fit while any greater load should not."""
    assert_scenario("load-boundary")


def test_hero_and_multi_object_loads_share_the_squeeze_boundary() -> None:
    """Hero and monster inventory totals should use the same 600 boundary."""
    assert_scenario("hero-multi-load")


def test_rock_throwers_ignore_carried_boulders_for_squeeze_load() -> None:
    """A rock-throwing form's carried boulders should not count as load."""
    assert_scenario("rock-thrower-load")


def test_squeeze_failure_reasons_follow_contract_priority() -> None:
    """Body, load, and Sokoban failures should retain their documented order."""
    assert_scenario("squeeze-precedence")


def test_sokoban_squeeze_restriction_is_hero_only() -> None:
    """Sokoban should reject the hero's tight diagonal but not a monster's."""
    assert_scenario("sokoban-squeeze")
