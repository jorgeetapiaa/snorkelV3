from __future__ import annotations

from api.charges import create_account, fetch_account, submit_charge
from db.billing_store import BillingStore
from db.billing_validator import validate_billing_history
from billing.charge_notifier import ChargeNotifier
from state.billing_rebuilder import rebuild_account


class BillingProrationService:
    def __init__(self) -> None:
        self.store = BillingStore()
        self.broadcaster = ChargeNotifier()

    def create_account(self, account_id: str) -> dict:
        return create_account(self.store, account_id)

    def submit_charge(self, account_id: str, plan_id: str, amount: float, description: str, base_version: int) -> dict:
        record = submit_charge(self.store, account_id, plan_id, amount, description, base_version)
        self.broadcaster.broadcast(account_id, record)
        return record

    def fetch_account(self, account_id: str) -> dict:
        return fetch_account(self.store, account_id)

    def fetch_history(self, account_id: str) -> list[dict]:
        return self.store.history(account_id)

    def connect(self, plan_id: str, account_id: str) -> list[dict]:
        return self.broadcaster.backlog(account_id, 0)

    def reconnect(self, plan_id: str, account_id: str, since_seq: int | None = None) -> list[dict]:
        if since_seq is None:
            since_seq = 0
        return self.broadcaster.backlog(account_id, since_seq)

    def replay_account(self, account_id: str) -> dict:
        return rebuild_account(self.fetch_history(account_id))

    def history_valid(self, account_id: str) -> bool:
        return validate_billing_history(self.fetch_account(account_id))


def make_service() -> BillingProrationService:
    return BillingProrationService()
