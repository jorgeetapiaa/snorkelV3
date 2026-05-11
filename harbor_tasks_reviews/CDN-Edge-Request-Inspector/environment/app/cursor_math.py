"""Cursor arithmetic for paginated event queries."""
from __future__ import annotations

from typing import Optional


def next_page_cursor(page_token: int, page_size: int, total_rows: int) -> Optional[int]:
    next_pos = page_token + page_size
    # BUG: should be < total_rows — returns cursor even when page ends exactly at last row
    if next_pos <= total_rows:
        return next_pos
    return None
