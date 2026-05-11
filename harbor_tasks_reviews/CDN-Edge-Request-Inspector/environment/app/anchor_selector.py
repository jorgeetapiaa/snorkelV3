"""Select the earliest-submitted request for anchor attribution."""
from __future__ import annotations

from typing import List

from app.models import CdnRequest


def select_first_request(requests: List[CdnRequest]) -> CdnRequest:
    # BUG: secondary key on request_id breaks stable file-order tie-breaking
    return min(requests, key=lambda r: (r.ts, r.request_id))
