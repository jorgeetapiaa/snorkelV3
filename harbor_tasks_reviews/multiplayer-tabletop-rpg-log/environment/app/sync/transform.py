from __future__ import annotations


def transform_insert(op: dict, history: list[dict], seq: int) -> int:
    pos = op["pos"]
    for prior in history:
        if prior["version"] > op["base_version"]:
            if prior["transformed_pos"] <= pos:
                pos += len(prior["text"])
    return pos
