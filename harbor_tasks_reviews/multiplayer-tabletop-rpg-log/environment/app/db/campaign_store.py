from __future__ import annotations

import copy
import threading
from typing import Callable


PUBLIC_FIELDS = ("seq", "version", "base_version", "pos", "transformed_pos", "text")


def _public_record(record: dict) -> dict:
    return {field: record[field] for field in PUBLIC_FIELDS}


class CampaignStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._data: dict[str, dict] = {}

    def create_campaign(self, campaign_id: str) -> None:
        with self._lock:
            self._data[campaign_id] = {
                "campaign_id": campaign_id,
                "content": "",
                "version": 0,
                "history": [],
                "next_seq": 1,
            }

    def has_campaign(self, campaign_id: str) -> bool:
        with self._lock:
            return campaign_id in self._data

    def snapshot_campaign(self, campaign_id: str) -> dict:
        with self._lock:
            return copy.deepcopy(self._data[campaign_id])

    def history(self, campaign_id: str) -> list[dict]:
        with self._lock:
            return [_public_record(copy.deepcopy(item)) for item in self._data[campaign_id]["history"]]

    def atomic_insert(self, campaign_id: str, player_id: str, pos: int, text: str, base_version: int, transform_fn: Callable) -> dict:
        with self._lock:
            doc = self._data[campaign_id]
            seq = doc["next_seq"]
            transformed_pos = transform_fn(
                {"pos": pos, "text": text, "base_version": base_version},
                doc["history"],
                seq,
            )
            committed = {
                "seq": seq,
                "player_id": player_id,
                "op": "insert",
                "pos": pos,
                "transformed_pos": transformed_pos,
                "text": text,
                "base_version": base_version,
                "version": doc["version"] + 1,
            }
            doc["next_seq"] += 1
            doc["content"] = (
                doc["content"][:transformed_pos]
                + text
                + doc["content"][transformed_pos:]
            )
            doc["history"].append(committed)
            doc["version"] += 1
            return _public_record(copy.deepcopy(committed))
