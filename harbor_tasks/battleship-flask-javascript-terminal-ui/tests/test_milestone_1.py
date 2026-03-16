"""Tests for milestone 1. Run alone with: pytest tests/test_milestone_1.py"""

import sys
from pathlib import Path


class TestMilestone1:
    """Milestone 1: Set up basic Battleship game engine (sessions, board, turns, hit/miss/sink)."""

    @staticmethod
    def _engine_path() -> Path:
        p1 = Path("/app/game_engine.py")
        p2 = Path("/app/src/game_engine.py")
        if p1.exists():
            return p1
        return p2

    def test_game_engine_file_exists(self) -> None:
        """Game engine file exists at required location."""
        assert self._engine_path().exists(), (
            "Expected /app/game_engine.py or /app/src/game_engine.py"
        )

    def test_game_engine_exports_and_smoke_flow(self) -> None:
        """Engine exports create_game/place_ships/fire_shot and runs a basic flow."""
        assert self._engine_path().exists(), "Game engine file not found"
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot

        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        assert game_id, "create_game returned no game id"

        p1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        p2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
        ]
        place_ships(game_id, "p1", p1)
        place_ships(game_id, "p2", p2)
        shot = fire_shot(game_id, 0, 0)
        assert shot is not None and isinstance(shot, dict), "fire_shot must return a dict"
        result = shot.get("result")
        assert result in ("hit", "miss", "sink"), f"Bad result: {shot}"
        assert "game_over" in shot, "Missing game_over in fire_shot response"
        assert "winner" in shot, "Missing winner in fire_shot response"
        assert isinstance(shot["game_over"], bool), "game_over must be boolean"
        assert shot["winner"] is None or isinstance(shot["winner"], str), (
            "winner must be None or string"
        )

    def test_engine_accepts_arbitrary_player_ids(self) -> None:
        """Engine accepts arbitrary string player IDs; first two place_ships callers are the two sides."""
        assert self._engine_path().exists(), "Game engine file not found"
        sys.path.insert(0, "/app")
        try:
            from game_engine import create_game, place_ships, fire_shot
        except ImportError:
            sys.path.insert(0, "/app/src")
            from game_engine import create_game, place_ships, fire_shot

        g = create_game()
        game_id = g.get("id") or g.get("gameId")
        assert game_id, "create_game returned no game id"

        fleet1 = [
            {"row": 0, "col": 0, "length": 5, "orientation": "horizontal"},
            {"row": 2, "col": 0, "length": 4, "orientation": "horizontal"},
            {"row": 4, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 6, "col": 0, "length": 3, "orientation": "horizontal"},
            {"row": 8, "col": 0, "length": 2, "orientation": "horizontal"},
        ]
        fleet2 = [
            {"row": 0, "col": 6, "length": 5, "orientation": "vertical"},
            {"row": 1, "col": 8, "length": 4, "orientation": "vertical"},
            {"row": 6, "col": 6, "length": 3, "orientation": "vertical"},
            {"row": 6, "col": 8, "length": 3, "orientation": "vertical"},
            {"row": 8, "col": 1, "length": 2, "orientation": "horizontal"},
        ]
        place_ships(game_id, "alice", fleet1)
        place_ships(game_id, "bob", fleet2)
        shot = fire_shot(game_id, 0, 0)
        assert shot is not None and isinstance(shot, dict), "fire_shot must return a dict"
        assert shot.get("result") in ("hit", "miss", "sink"), f"Bad result: {shot}"
