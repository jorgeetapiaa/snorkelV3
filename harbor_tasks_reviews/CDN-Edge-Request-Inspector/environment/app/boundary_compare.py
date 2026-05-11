"""Inclusive boundary check for windowing CDN requests."""
from datetime import datetime

from app.models import CdnRequest


def request_in_window(request: CdnRequest, start: datetime, end: datetime) -> bool:
    return start <= request.ts <= end
