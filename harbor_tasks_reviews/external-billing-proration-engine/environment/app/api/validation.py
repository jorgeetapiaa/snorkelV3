from __future__ import annotations


def validate_charge(document: dict, amount: float, description: str, base_version: int) -> None:
    if not isinstance(description, str) or description == "":
        raise ValueError("invalid description")
    if not isinstance(amount, (int, float)):
        raise ValueError("invalid amount")
    if not isinstance(base_version, int):
        raise ValueError("invalid base version")
