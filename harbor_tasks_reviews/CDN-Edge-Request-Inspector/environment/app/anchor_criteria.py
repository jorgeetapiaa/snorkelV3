"""Wrapper for selecting the anchor request within a group."""
from __future__ import annotations

from typing import List

from app.anchor_selector import select_first_request
from app.models import CdnRequest


def pick_anchor_request(requests: List[CdnRequest]) -> CdnRequest:
    return select_first_request(requests)
