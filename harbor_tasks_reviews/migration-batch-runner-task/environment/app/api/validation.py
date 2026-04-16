from __future__ import annotations


def validate_edit(document: dict, batch_pos: int, sql_text: str, base_version: int) -> None:
    if not isinstance(sql_text, str) or sql_text == "":
        raise ValueError("invalid sql_text")
    if not isinstance(batch_pos, int):
        raise ValueError("invalid batch_pos")
    if not isinstance(base_version, int):
        raise ValueError("invalid base version")
