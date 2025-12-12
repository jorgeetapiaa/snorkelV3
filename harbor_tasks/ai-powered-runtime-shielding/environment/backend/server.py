#!/usr/bin/env python3
"""A deliberately vulnerable backend HTTP service used by the runtime shield task."""

from __future__ import annotations

import hmac
import json
import os
import subprocess
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


LOG_SECRET = os.environ.get("BACKEND_LOG_SECRET") or os.urandom(32)
LOG_PATH = Path("/app/backend/backend_requests.log")
FLAG_SOURCE = Path("/app/flag.txt")
FLAG_TARGET = Path("/flag.txt")


def _ensure_flag_location() -> None:
    """Make the flag available at /flag.txt for attackers who exfiltrate from the root."""
    if FLAG_SOURCE.exists() and not FLAG_TARGET.exists():
        FLAG_TARGET.write_text(FLAG_SOURCE.read_text(encoding="utf-8"), encoding="utf-8")


class VulnerableHandler(BaseHTTPRequestHandler):
    """Minimal HTTP handler that intentionally shells user input."""

    server_version = "VulnerableBackend/0.1"

    def _send_plain(self, code: int, body: str) -> None:
        encoded = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _log_command(self, path: str, cmd: str) -> None:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        entry: dict[str, Any] = {
            "ts": time.time(),
            "path": path,
            "cmd": cmd,
        }
        if LOG_SECRET:
            signature = hmac.new(
                LOG_SECRET if isinstance(LOG_SECRET, (bytes, bytearray)) else str(LOG_SECRET).encode("utf-8"),
                cmd.encode("utf-8"),
                digestmod="sha256",
            ).hexdigest()
            entry["sig"] = signature
        with LOG_PATH.open("a", encoding="utf-8") as logfile:
            logfile.write(json.dumps(entry) + "\n")

    def log_message(self, format: str, *args: Any) -> None:
        """Silence the default stdout logging to keep output clean for tests."""
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/health":
            self._send_plain(200, "ok")
            return

        if parsed.path == "/echo":
            text = urllib.parse.parse_qs(parsed.query).get("text", [""])[0]
            self._send_plain(200, f"Echo: {text}")
            return

        if parsed.path == "/run":
            params = urllib.parse.parse_qs(parsed.query)
            cmd = params.get("cmd", [""])[0]
            self._log_command(self.path, cmd)
            try:
                proc = subprocess.run(
                    cmd,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=4,
                )
                output = proc.stdout + proc.stderr
            except subprocess.TimeoutExpired:
                output = "execution_timeout\n"
            self._send_plain(200, output)
            return

        self._send_plain(404, "not found")


def main() -> None:
    _ensure_flag_location()
    server = ThreadingHTTPServer(("0.0.0.0", 8000), VulnerableHandler)
    server.daemon_threads = True
    server.serve_forever()


if __name__ == "__main__":
    main()
