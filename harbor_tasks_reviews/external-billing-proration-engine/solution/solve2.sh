#!/bin/bash
set -euo pipefail
cat > /app/db/billing_store.py <<'PY'
from __future__ import annotations

import copy
import threading


class BillingStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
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
            doc = self._data[account_id]
            return {
                "account_id": account_id,
                "balance": doc["balance"],
                "version": doc["version"],
                "history": copy.deepcopy(doc["history"]),
            }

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
                "version": len(doc["history"]) + 1,
            }
            doc["next_seq"] += 1
            doc["balance"] = round(doc["balance"] + amount, 2)
            doc["history"].append(copy.deepcopy(committed))
            doc["version"] = len(doc["history"])
            return copy.deepcopy(committed)

    def history(self, account_id: str) -> list[dict]:
        with self._lock:
            return copy.deepcopy(self._data[account_id]["history"])
PY

cat > /app/billing/charge_notifier.py <<'PY'
from __future__ import annotations

import copy


class ChargeNotifier:
    def __init__(self) -> None:
        self._events: dict[str, list[dict]] = {}

    def broadcast(self, account_id: str, record: dict) -> None:
        self._events.setdefault(account_id, []).append(copy.deepcopy(record))

    def backlog(self, account_id: str, since_seq: int) -> list[dict]:
        events = copy.deepcopy(self._events.get(account_id, []))
        return sorted([event for event in events if event["seq"] > since_seq], key=lambda event: event["seq"])
PY

cat > /app/state/billing_rebuilder.py <<'PY'
from __future__ import annotations


def rebuild_account(history: list[dict]) -> dict:
    balance = 0.0
    version = 0
    for item in sorted(history, key=lambda entry: entry["seq"]):
        balance = round(balance + item["amount"], 2)
        version += 1
    return {"balance": balance, "version": version}
PY
