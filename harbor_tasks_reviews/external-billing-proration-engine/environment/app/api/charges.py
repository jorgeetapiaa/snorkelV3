from __future__ import annotations

from api.validation import validate_charge


def create_account(store, account_id: str) -> dict:
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("invalid account_id")
    store.create_entity(account_id)
    return store.snapshot(account_id)


def submit_charge(store, account_id: str, plan_id: str, amount: float, description: str, base_version: int) -> dict:
    doc = store.snapshot(account_id)
    validate_charge(doc, amount, description, base_version)
    return store.atomic_op(account_id, plan_id, amount, description, base_version)


def fetch_account(store, account_id: str) -> dict:
    return store.snapshot(account_id)
