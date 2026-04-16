
from __future__ import annotations

import copy
import threading


class MigrationStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, dict] = {}

    def create_run(self, run_id: str) -> None:
        with self._lock:
            self._data[run_id] = {
                "run_id": run_id,
                "content": "",
                "version": 0,
                "history": [],
                "next_seq": 1,
            }

    def has(self, run_id: str) -> bool:
        with self._lock:
            return run_id in self._data

    def snapshot(self, run_id: str) -> dict:
        with self._lock:
            return copy.deepcopy(self._data[run_id])

    def reserve_seq(self, run_id: str) -> int:
        with self._lock:
            seq = self._data[run_id]["next_seq"]
            self._data[run_id]["next_seq"] += 1
            return seq

    def commit_operation(self, run_id: str, record: dict) -> dict:
        with self._lock:
            doc = self._data[run_id]
            doc["history"].append(copy.deepcopy(record))
            pos = record["transformed_pos"]
            text = record["text"]
            doc["content"] = doc["content"][:pos] + text + doc["content"][pos:]
            doc["version"] = record["version"]
            return copy.deepcopy(record)

    def history(self, run_id: str) -> list[dict]:
        with self._lock:
            return self._data[run_id]["history"]

    def atomic_insert(self, run_id, operator_id, batch_pos, text, base_version, transform_fn):
        with self._lock:
            doc = self._data[run_id]
            seq = doc["next_seq"]
            transformed_pos = transform_fn(
                {"pos": batch_pos, "text": text, "base_version": base_version},
                copy.deepcopy(doc["history"]),
                seq,
            )
            transformed_pos = max(0, min(transformed_pos, len(doc["content"])))
            committed = {
                "seq": seq,
                "operator_id": operator_id,
                "op": "insert",
                "pos": batch_pos,
                "transformed_pos": transformed_pos,
                "text": text,
                "base_version": base_version,
                "version": len(doc["history"]) + 1,
            }
            doc["next_seq"] += 1
            doc["history"].append(copy.deepcopy(committed))
            doc["content"] = doc["content"][:transformed_pos] + text + doc["content"][transformed_pos:]
            doc["version"] = committed["version"]
            return copy.deepcopy(committed)
