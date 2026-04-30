#!/bin/bash
set -euo pipefail
cat > /app/api/validation.py <<'PY'
from __future__ import annotations


def validate_charge(document: dict, amount: float, description: str, base_version: int) -> None:
    if not isinstance(description, str) or description == "":
        raise ValueError("invalid description")
    if type(amount) is bool or not isinstance(amount, (int, float)):
        raise ValueError("invalid amount")
    if type(base_version) is not int:
        raise ValueError("invalid base version")
    if amount < 0:
        raise ValueError("negative amount")
    if base_version < 0 or base_version > document["version"]:
        raise ValueError("invalid base version")
PY
