
from __future__ import annotations

from api.validation import validate_edit

try:
    from migration.operation_manager import apply_insert
except ModuleNotFoundError:
    def _transform_insert(op: dict, history: list[dict], seq: int) -> int:
        pos = op["pos"]
        for prior in sorted(history, key=lambda item: item["seq"]):
            if prior["version"] > op["base_version"]:
                if prior["transformed_pos"] < pos:
                    pos += len(prior["text"])
                elif prior["transformed_pos"] == pos and prior["seq"] < seq:
                    pos += len(prior["text"])
        return pos

    def apply_insert(store, run_id, operator_id, batch_pos, text, base_version):
        return store.atomic_insert(
            run_id=run_id,
            operator_id=operator_id,
            batch_pos=batch_pos,
            text=text,
            base_version=base_version,
            transform_fn=_transform_insert,
        )


def create_run(store, run_id: str) -> dict:
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("invalid run_id")
    store.create_run(run_id)
    return store.snapshot(run_id)


def submit_batch(store, run_id: str, operator_id: str, batch_pos: int, sql_text: str, base_version: int) -> dict:
    doc = store.snapshot(run_id)
    validate_edit(doc, batch_pos, sql_text, base_version)
    return apply_insert(store, run_id, operator_id, batch_pos, sql_text, base_version)


def fetch_run(store, run_id: str) -> dict:
    return store.snapshot(run_id)
