#!/bin/bash
# Oracle milestone 4 update script.
set -euo pipefail
AGENT_LOG_DIR="${ENV_AGENT_LOGS_PATH:-/logs/agent}"
mkdir -p "$AGENT_LOG_DIR" 2>/dev/null || true
if [ -d "$AGENT_LOG_DIR" ]; then
  echo "[solve4] Applying milestone 4 updates." | tee -a "$AGENT_LOG_DIR/oracle.txt"
else
  echo "[solve4] Applying milestone 4 updates."
fi

cat > /app/db/campaign_store.py <<'PY'
from __future__ import annotations

import copy
import threading

_ALLOWED_FIELDS = ("seq", "version", "base_version", "pos", "transformed_pos", "text")


def _public_record(record: dict) -> dict:
    return {key: copy.deepcopy(record[key]) for key in _ALLOWED_FIELDS}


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
            doc = self._data[campaign_id]
            return {
                "content": doc["content"],
                "version": doc["version"],
            }

    def history(self, campaign_id: str) -> list[dict]:
        with self._lock:
            return [_public_record(record) for record in self._data[campaign_id]["history"]]

    def atomic_insert(self, campaign_id, player_id, pos, text, base_version, transform_fn):
        with self._lock:
            doc = self._data[campaign_id]
            seq = doc["next_seq"]
            transformed_pos = transform_fn(
                {"pos": pos, "text": text, "base_version": base_version},
                copy.deepcopy(doc["history"]),
                seq,
            )
            transformed_pos = max(0, min(transformed_pos, len(doc["content"])))
            committed = {
                "seq": seq,
                "player_id": player_id,
                "op": "insert",
                "pos": pos,
                "transformed_pos": transformed_pos,
                "text": text,
                "base_version": base_version,
                "version": len(doc["history"]) + 1,
            }
            doc["next_seq"] += 1
            doc["content"] = (
                doc["content"][:transformed_pos]
                + text
                + doc["content"][transformed_pos:]
            )
            doc["history"].append(copy.deepcopy(committed))
            doc["version"] = len(doc["history"])
            return _public_record(committed)
PY

if [ -d "$AGENT_LOG_DIR" ]; then
  echo "[solve4] Done." | tee -a "$AGENT_LOG_DIR/oracle.txt"
else
  echo "[solve4] Done."
fi
