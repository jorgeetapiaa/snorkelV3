"""Verifier for the online genome culture controller."""

from __future__ import annotations

import pytest

from culture_stream import (
    APP_ROOT,
    assert_reference_material_unchanged,
    load_culture_programs,
    run_online_culture,
)

PROGRAMS = load_culture_programs()
SCORE_FLOOR = 560


class TestAdaptiveCultureStream:
    """Behavioral checks for one persistent JSONL controller process per program."""

    def test_controller_entrypoint_exists(self) -> None:
        """The Node.js controller must exist at the documented absolute path."""
        controller = APP_ROOT / "lab-controller.mjs"
        assert controller.is_file(), f"missing controller entrypoint: {controller}"

    def test_public_reference_bundle_is_unchanged(self) -> None:
        """Public schemas, dynamics, transcript, and package must remain unchanged."""
        file_count = assert_reference_material_unchanged()
        assert file_count == 6

    @pytest.mark.parametrize("program", PROGRAMS, ids=lambda item: item["label"])
    def test_online_policy_completes_hidden_program(
        self,
        program: dict[str, object],
    ) -> None:
        """Each hidden program must finish after one legal action per assay."""
        outcome = run_online_culture(program)
        assert outcome["status"] == "complete", (
            f"{outcome['label']} collapsed after "
            f"{outcome['generations_completed']}/18 generations: {outcome['culture']}"
        )
        assert outcome["generations_completed"] == 18
        assert outcome["score"] >= SCORE_FLOOR, (
            f"{outcome['label']} scored {outcome['score']}, "
            f"below the broad floor of {SCORE_FLOOR}"
        )
        print(
            f"culture_program={outcome['label']} score={outcome['score']} "
            f"culture={outcome['culture']} adaptations={outcome['adaptations']}"
        )
