from __future__ import annotations

import copy


class SessionManager:
    def __init__(self) -> None:
        self._seen: dict[tuple[str, str], int] = {}

    def connect(self, player_id: str, campaign_id: str) -> None:
        self._seen[(player_id, campaign_id)] = 0

    def mark_seen(self, player_id: str, campaign_id: str, seq: int) -> None:
        self._seen[(player_id, campaign_id)] = max(self._seen.get((player_id, campaign_id), 0), seq)

    def since_seq(self, player_id: str, campaign_id: str) -> int:
        return self._seen.get((player_id, campaign_id), 0)

    def snapshot(self):
        return copy.deepcopy(self._seen)
