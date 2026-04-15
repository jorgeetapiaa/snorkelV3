from __future__ import annotations

from api.validation import validate_edit
from sync.operation_manager import apply_insert


def create_campaign(store, campaign_id: str) -> dict:
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        raise ValueError("invalid campaign_id")
    store.create_campaign(campaign_id)
    return store.snapshot_campaign(campaign_id)


def submit_action(store, campaign_id: str, player_id: str, pos: int, text: str, base_version: int) -> dict:
    doc = store.snapshot_campaign(campaign_id)
    validate_edit(doc, pos, text, base_version)
    return apply_insert(store, campaign_id, player_id, pos, text, base_version)


def fetch_campaign(store, campaign_id: str) -> dict:
    doc = store.snapshot_campaign(campaign_id)
    return {"content": doc["content"], "version": doc["version"]}
