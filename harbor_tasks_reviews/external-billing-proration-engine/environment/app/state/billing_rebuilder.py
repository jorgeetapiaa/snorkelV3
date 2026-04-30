from __future__ import annotations


def rebuild_account(history: list[dict]) -> dict:
    balance = 0.0
    version = 0
    for item in sorted(history, key=lambda e: e["seq"], reverse=True):
        balance = round(balance + item["amount"], 2)
        version += 1
    return {"balance": balance, "version": version}
