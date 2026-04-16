from __future__ import annotations

import copy


class SessionManager:
    def __init__(self) -> None:
        self._seen: dict[tuple[str, str], int] = {}

    def connect(self, operator_id: str, run_id: str) -> None:
        self._seen[(operator_id, run_id)] = 0

    def mark_seen(self, operator_id: str, run_id: str, seq: int) -> None:
        self._seen[(operator_id, run_id)] = max(self._seen.get((operator_id, run_id), 0), seq)

    def since_seq(self, operator_id: str, run_id: str) -> int:
        return self._seen.get((operator_id, run_id), 0)

    def snapshot(self):
        return copy.deepcopy(self._seen)
