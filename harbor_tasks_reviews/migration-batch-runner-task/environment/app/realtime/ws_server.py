from __future__ import annotations

import copy


class WSServer:
    def __init__(self) -> None:
        self._events: dict[str, list[dict]] = {}

    def broadcast(self, run_id: str, record: dict) -> None:
        self._events.setdefault(run_id, []).append(copy.deepcopy(record))

    def backlog(self, run_id: str, since_seq: int) -> list[dict]:
        events = self._events.get(run_id, [])
        return sorted([e for e in events if e["seq"] >= since_seq], key=lambda e: e["seq"], reverse=True)
