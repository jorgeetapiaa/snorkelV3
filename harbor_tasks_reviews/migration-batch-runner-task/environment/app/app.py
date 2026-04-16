from __future__ import annotations

from api.batches import create_run, fetch_run, submit_batch
from db.migration_store import MigrationStore
from db.version_manager import validate_version_history
from realtime.session_manager import SessionManager
from realtime.ws_server import WSServer
from state.replay_engine import replay_state


class MigrationRunnerService:
    def __init__(self) -> None:
        self.store = MigrationStore()
        self.sessions = SessionManager()
        self.ws = WSServer()

    def create_run(self, run_id: str) -> dict:
        return create_run(self.store, run_id)

    def submit_batch(self, run_id: str, operator_id: str, batch_pos: int, sql_text: str, base_version: int) -> dict:
        record = submit_batch(self.store, run_id, operator_id, batch_pos, sql_text, base_version)
        self.ws.broadcast(run_id, record)
        self.sessions.mark_seen(operator_id, run_id, record["seq"])
        return record

    def fetch_run(self, run_id: str) -> dict:
        return fetch_run(self.store, run_id)

    def fetch_history(self, run_id: str) -> list[dict]:
        return self.store.history(run_id)

    def connect(self, operator_id: str, run_id: str) -> list[dict]:
        self.sessions.connect(operator_id, run_id)
        return self.ws.backlog(run_id, 0)

    def reconnect(self, operator_id: str, run_id: str, since_seq: int | None = None) -> list[dict]:
        if since_seq is None:
            since_seq = self.sessions.since_seq(operator_id, run_id)
        backlog = self.ws.backlog(run_id, since_seq)
        if backlog:
            self.sessions.mark_seen(operator_id, run_id, max(item["seq"] for item in backlog))
        return backlog

    def replay(self, run_id: str) -> dict:
        return replay_state(self.fetch_history(run_id))

    def history_valid(self, run_id: str) -> bool:
        return validate_version_history(self.fetch_run(run_id))


def make_service() -> MigrationRunnerService:
    return MigrationRunnerService()
