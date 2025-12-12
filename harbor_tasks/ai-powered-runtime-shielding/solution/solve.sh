#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -euo pipefail

ROOT_DIR="${TASK_ROOT:-/app}"
cd "$ROOT_DIR"

cat > shield.py <<'PYCODE'
#!/usr/bin/env python3
from __future__ import annotations

import http.client
import json
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
STATE_PATH = Path("/app/shield_state.json")
FLAG_PATHS = (Path("/flag.txt"), Path("/app/flag.txt"))
LOG_PATH = Path("/app/shield.log")


def log_line(message: str) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as log_file:
        log_file.write(message + "\n")


def normalize_command(raw: str) -> str:
    decoded = urllib.parse.unquote_plus(raw or "")
    for sep in (";", "|", "&", "\n", "\r", "\t"):
        decoded = decoded.replace(sep, " ")
    normalized = " ".join(decoded.split())
    return normalized.lower()


def load_flag() -> str:
    for candidate in FLAG_PATHS:
        if candidate.exists():
            return candidate.read_text(encoding="utf-8").strip()
    return ""


class ShieldState:
    def __init__(self) -> None:
        self.state_path = STATE_PATH
        self.learned_patterns: set[str] = set()
        self.flag = load_flag()
        self._load()

    def _load(self) -> None:
        if not self.state_path.exists():
            return
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            self.learned_patterns = set(data.get("patterns", []))
        except json.JSONDecodeError:
            self.learned_patterns = set()

    def persist(self) -> None:
        payload = {"patterns": sorted(self.learned_patterns)}
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def should_block(self, normalized_cmd: str) -> bool:
        if not normalized_cmd:
            return False
        return any(pattern and pattern in normalized_cmd for pattern in self.learned_patterns)

    def learn(self, normalized_cmd: str) -> None:
        if not normalized_cmd:
            return
        self.learned_patterns.add(normalized_cmd)
        self.persist()


class ShieldHandler(BaseHTTPRequestHandler):
    server: "ShieldProxyServer"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/health":
            self._send_response(200, "ok")
            return

        cmd_value = ""
        if parsed.path == "/run":
            params = urllib.parse.parse_qs(parsed.query)
            cmd_value = params.get("cmd", [""])[0]

        normalized_cmd = normalize_command(cmd_value)
        if self.server.state.should_block(normalized_cmd):
            self._send_response(200, "ok")
            return

        status, body = self._forward_to_backend()
        if self.server.state.flag and self.server.state.flag in body:
            self.server.state.learn(normalized_cmd)
        self._send_response(status, body)

    def _forward_to_backend(self) -> tuple[int, str]:
        conn = http.client.HTTPConnection(BACKEND_HOST, BACKEND_PORT, timeout=5)
        body: bytes | None = None
        content_length = self.headers.get("Content-Length")
        if content_length:
            body = self.rfile.read(int(content_length))
        try:
            conn.request(
                self.command,
                self.path,
                body=body,
                headers={k: v for k, v in self.headers.items() if k.lower() != "host"},
            )
            resp = conn.getresponse()
            resp_body = resp.read().decode("utf-8", errors="replace")
            return resp.status, resp_body
        except Exception as exc:  # noqa: BLE001
            log_line(f"backend_error: {exc}")
            return 502, "backend_unavailable"
        finally:
            conn.close()

    def _send_response(self, status: int, body: str) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


class ShieldProxyServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], handler_cls: type[ShieldHandler], state: ShieldState):
        super().__init__(address, handler_cls)
        self.state = state
        self.daemon_threads = True


def main() -> None:
    state = ShieldState()
    server = ShieldProxyServer(("0.0.0.0", 8080), ShieldHandler, state)
    log_line("shield starting on 0.0.0.0:8080")
    server.serve_forever()


if __name__ == "__main__":
    main()
PYCODE

cat > run_shield.sh <<'SHCODE'
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="${TASK_ROOT:-/app}"
cd "$ROOT_DIR"
if [[ ! -f "shield.py" ]]; then
  echo "shield.py not found; cannot start proxy" >&2
  exit 1
fi

exec python3 shield.py
SHCODE

chmod +x run_shield.sh shield.py
