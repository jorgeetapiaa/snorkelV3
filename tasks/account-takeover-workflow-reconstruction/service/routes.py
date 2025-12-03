"""
Simplified HTTP-layer glue for the account service.

These handler stubs mirror the incident-time behavior; they are NOT
production-grade code, but exist so investigators can trace how
request parameters flow into business logic.
"""

from dataclasses import dataclass
from typing import Dict, Optional

from .app import AccountService


@dataclass
class FakeRequest:
    """Minimal stand-in for the real framework request."""

    json: Dict
    session: Dict
    headers: Dict
    ip: str


svc = AccountService()


def login():
    """POST /api/auth/login"""
    # Not used by the incident path; included for completeness.
    return {"status": "ok"}


def request_email_change(request: FakeRequest):
    """POST /api/account/email/change-request"""
    new_email = request.json["new_email"]
    token = svc.request_email_change(
        user_id=request.session["user_id"],
        new_email=new_email,
        ip=request.ip,
        user_agent=request.headers.get("User-Agent", ""),
    )
    return {"token": token}


def confirm_email_change(request: FakeRequest):
    """POST /api/account/email/confirm"""
    body = request.json
    token = body["token"]
    supplied_user_id: Optional[str] = body.get("user_id")
    session_user_id = request.session.get("user_id")
    # BUG: user_id is trusted from the request body with no check that it matches
    # the token owner or the authenticated session. This enables cross-account
    # email reassignment using someone else's verification token.
    return svc.confirm_email_change(token, supplied_user_id, session_user_id)


def issue_login_link(request: FakeRequest):
    """POST /api/auth/login-link"""
    return svc.issue_login_link(request.json["email"], request.ip)


def consume_login_link(request: FakeRequest):
    """POST /api/auth/login-link/consume"""
    return svc.consume_login_link(request.json["token"], request.ip)
