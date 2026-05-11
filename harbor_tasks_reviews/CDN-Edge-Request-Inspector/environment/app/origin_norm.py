"""Field anchoring for missing or blank origin identifiers."""
from __future__ import annotations

from typing import Optional


def should_anchor_unknown_origin(origin_id: Optional[str]) -> bool:
    # BUG: must also return True for empty string and whitespace-only
    return origin_id is None
