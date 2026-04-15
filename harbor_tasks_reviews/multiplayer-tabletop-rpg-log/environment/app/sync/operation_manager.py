from __future__ import annotations

from sync.transform import transform_insert


def apply_insert(store, campaign_id, player_id, pos, text, base_version):
    return store.atomic_insert(
        campaign_id=campaign_id,
        player_id=player_id,
        pos=pos,
        text=text,
        base_version=base_version,
        transform_fn=transform_insert,
    )
