from __future__ import annotations

import copy


class WSServer:
    def __init__(self) -> None:
        self._events: dict[str, list[dict]] = {}

    def broadcast(self, campaign_id: str, record: dict) -> None:
        self._events.setdefault(campaign_id, []).append(copy.deepcopy(record))

    def backlog(self, campaign_id: str, since_seq: int) -> list[dict]:
        events = self._events.get(campaign_id, [])
        return [copy.deepcopy(e) for e in events if e["seq"] > since_seq]
