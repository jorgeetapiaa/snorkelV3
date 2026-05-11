"""Filter CDN requests within a datetime window."""
from __future__ import annotations

from datetime import datetime
from typing import List

from app.boundary_compare import request_in_window
from app.models import CdnRequest


def filter_in_window(requests: List[CdnRequest], start: datetime, end: datetime) -> List[CdnRequest]:
    return [r for r in requests if request_in_window(r, start, end)]
