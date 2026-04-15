from __future__ import annotations

from api.campaigns import create_campaign, fetch_campaign, submit_action
from db.campaign_store import CampaignStore
from db.version_manager import validate_version_history
from realtime.session_manager import SessionManager
from realtime.ws_server import WSServer
from state.replay_engine import replay_campaign


class RPGLogService:
    def __init__(self) -> None:
        self.store = CampaignStore()
        self.sessions = SessionManager()
        self.ws = WSServer()

    def create_campaign(self, campaign_id: str) -> dict:
        return create_campaign(self.store, campaign_id)

    def submit_action(self, campaign_id: str, player_id: str, pos: int, text: str, base_version: int) -> dict:
        record = submit_action(self.store, campaign_id, player_id, pos, text, base_version)
        self.ws.broadcast(campaign_id, record)
        self.sessions.mark_seen(player_id, campaign_id, record["seq"])
        return record

    def fetch_campaign(self, campaign_id: str) -> dict:
        return fetch_campaign(self.store, campaign_id)

    def fetch_history(self, campaign_id: str) -> list[dict]:
        return self.store.history(campaign_id)

    def connect(self, player_id: str, campaign_id: str) -> list[dict]:
        self.sessions.connect(player_id, campaign_id)
        return self.ws.backlog(campaign_id, 0)

    def reconnect(self, player_id: str, campaign_id: str, since_seq: int | None = None) -> list[dict]:
        if since_seq is None:
            since_seq = self.sessions.since_seq(player_id, campaign_id)
        backlog = self.ws.backlog(campaign_id, since_seq)
        if backlog:
            self.sessions.mark_seen(player_id, campaign_id, max(item["seq"] for item in backlog))
        return backlog

    def replay_campaign(self, campaign_id: str) -> dict:
        return replay_campaign(self.fetch_history(campaign_id))

    def history_valid(self, campaign_id: str) -> bool:
        return validate_version_history(self.fetch_campaign(campaign_id))


def make_service() -> RPGLogService:
    return RPGLogService()
