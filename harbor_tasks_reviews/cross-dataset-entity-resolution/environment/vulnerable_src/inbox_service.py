"""
Inbox processing utility.

VULNERABLE: uses pickle to load messages from /app/data/inbox.bin.
"""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any


INBOX_PATH = Path("/app/data/inbox.bin")


def process_inbox(path: Path = INBOX_PATH) -> list[dict[str, Any]]:
    """
    Load messages from the inbox file and return them as dictionaries.

    Vulnerable behavior: unpickles arbitrary objects from disk.
    """
    with path.open("rb") as f:
        obj = pickle.load(f)

    if not isinstance(obj, list):
        raise ValueError("inbox must contain a list")

    out: list[dict[str, Any]] = []
    for item in obj:
        if isinstance(item, dict):
            out.append(item)
        else:
            raise ValueError("unexpected message type")
    return out

