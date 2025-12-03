"""
Lightweight account service model used in the staged ATO incident.

The real HTTP handlers live in routes.py; this module holds the stateful
operations that manipulate users, email verification tokens, and magic
login links. The data files in service/data/ mirror the incident window.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Optional

DATA_DIR = Path(__file__).resolve().parent / "data"
USERS_PATH = DATA_DIR / "users.json"
EMAIL_TOKENS_PATH = DATA_DIR / "pending_email_tokens.json"
LOGIN_LINKS_PATH = DATA_DIR / "login_links.json"


def _load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))


class AccountService:
    """Stateful helper for account data used by the HTTP layer."""

    def __init__(self):
        self.users = {u["id"]: u for u in _load_json(USERS_PATH, {"users": []}).get("users", [])}
        self.pending_email_tokens: Dict[str, Dict] = _load_json(EMAIL_TOKENS_PATH, {})
        self.login_links: Dict[str, Dict] = _load_json(LOGIN_LINKS_PATH, {})

    def user_for_email(self, email: str) -> Optional[Dict]:
        for user in self.users.values():
            if user["email"].lower() == email.lower():
                return user
        return None

    def request_email_change(self, user_id: str, new_email: str, ip: str, user_agent: str) -> str:
        token = f"evc-{uuid.uuid4().hex[:8]}"
        record = {
            "user_id": user_id,
            "new_email": new_email,
            "ip": ip,
            "user_agent": user_agent,
            "issued_at": datetime(2025, 6, 3, 14, 2, 45, 905000, tzinfo=timezone.utc).isoformat(),
            "expires_at": (datetime(2025, 6, 3, 14, 2, 45, 905000, tzinfo=timezone.utc) + timedelta(minutes=10)).isoformat(),
        }
        self.pending_email_tokens[token] = record
        _write_json(EMAIL_TOKENS_PATH, self.pending_email_tokens)
        return token

    def confirm_email_change(self, token: str, acting_user_id: Optional[str], session_user_id: Optional[str]) -> Dict:
        record = self.pending_email_tokens.get(token)
        if not record:
            raise ValueError("invalid token")

        issued_for = record["user_id"]
        target_user = acting_user_id or issued_for

        # BUG: Missing binding between the token and the account being modified.
        # The handler in routes.py lets the caller supply acting_user_id from the
        # request body, so a token issued for one user can update a different user.
        # There is no validation that session_user_id matches issued_for.
        if target_user not in self.users:
            raise ValueError("unknown user id supplied in body")

        self.users[target_user]["email"] = record["new_email"]
        self.users[target_user]["email_verified_at"] = datetime(2025, 6, 3, 14, 3, 12, 120000, tzinfo=timezone.utc).isoformat()
        _write_json(USERS_PATH, {"users": list(self.users.values())})
        return {
            "updated_user": target_user,
            "token_owner": issued_for,
            "email": record["new_email"],
        }

    def issue_login_link(self, email: str, ip: str) -> Dict:
        user = self.user_for_email(email)
        if not user:
            raise ValueError("email not found")
        token = f"ml-{uuid.uuid4().hex[:6]}"
        payload = {
            "token": token,
            "user_id": user["id"],
            "email": email,
            "ip": ip,
            "issued_at": datetime(2025, 6, 3, 14, 3, 40, 775000, tzinfo=timezone.utc).isoformat(),
        }
        self.login_links[token] = payload
        _write_json(LOGIN_LINKS_PATH, self.login_links)
        return payload

    def consume_login_link(self, token: str, ip: str) -> Dict:
        link = self.login_links.get(token)
        if not link:
            raise ValueError("token expired or unknown")
        session_id = f"sess-{uuid.uuid4().hex[:8]}"
        return {
            "session_id": session_id,
            "user_id": link["user_id"],
            "email": link["email"],
            "login_ip": ip,
        }


if __name__ == "__main__":
    svc = AccountService()
    print(f"Loaded users: {len(svc.users)}")
    print(f"Pending email tokens: {list(svc.pending_email_tokens.keys())}")
    print(f"Login links: {list(svc.login_links.keys())}")
