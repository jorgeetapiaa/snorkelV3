from __future__ import annotations

from migration.transform import transform_insert


def apply_insert(store, run_id, operator_id, batch_pos, text, base_version):
    return store.atomic_insert(
        run_id=run_id,
        operator_id=operator_id,
        batch_pos=batch_pos,
        text=text,
        base_version=base_version,
        transform_fn=transform_insert,
    )
