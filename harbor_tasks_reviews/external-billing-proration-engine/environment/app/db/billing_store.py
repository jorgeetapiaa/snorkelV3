from __future__ import annotations

import copy
import threading


class BillingStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, dict] = {}

    def create_entity(self, account_id: str) -> None:
        with self._lock:
            self._data[account_id] = {
                "account_id": account_id,
                "balance": 0.0,
                "version": 0,
                "history": [],
                "next_seq": 1,
            }

    def snapshot(self, account_id: str) -> dict:
        with self._lock:
            return copy.deepcopy(self._data[account_id])

    def atomic_op(self, account_id, plan_id, amount, description, base_version):
        with self._lock:
            doc = self._data[account_id]
            seq = doc["next_seq"]
            committed = {
                "seq": seq,
                "plan_id": plan_id,
                "op": "charge",
                "amount": amount,
                "description": description,
                "base_version": base_version,
                "version": base_version + 1,
            }
            doc["next_seq"] += 1
            doc["balance"] = round(doc["balance"] + amount, 2)
            doc["history"].append(copy.deepcopy(committed))
            doc["version"] = base_version + 1
            return copy.deepcopy(committed)

    def history(self, account_id: str) -> list[dict]:
        with self._lock:
            return copy.deepcopy(self._data[account_id]["history"])
