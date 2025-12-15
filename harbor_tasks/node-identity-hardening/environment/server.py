"""Minimal control-plane HTTPS server enforcing node identity via mutual TLS."""

from __future__ import annotations

import ssl
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from socketserver import ThreadingMixIn
from typing import Dict, Iterable, Tuple
import os
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent
CERTS_DIR = BASE_DIR / "pki"
LOG_PATH = BASE_DIR / "server.log"
EXPECTED_CN = "system:node:worker1"
EXPECTED_ORG = "system:nodes"
HOST = "0.0.0.0"
PORT = 8443
TOKEN = os.environ.get("NODE_IDENTITY_TOKEN", "OK")


def _flatten_subject(pairs: Iterable[Tuple[Tuple[str, str], ...]]) -> Dict[str, str]:
    """Convert OpenSSL-style subject tuples into a dict."""
    flattened: Dict[str, str] = {}
    for items in pairs:
        for key, value in items:
            flattened[key] = value
    return flattened


def _log(message: str) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(f"{timestamp} {message}\n")


class NodeIdentityHandler(BaseHTTPRequestHandler):
    server_version = "NodeIdentityHardening/1.0"

    def log_message(self, fmt: str, *args) -> None:  # pragma: no cover - keep server output quiet
        return

    def _reject(self, code: int, message: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(f"{message}\n".encode("utf-8"))

    def _peer_subject(self) -> Dict[str, str]:
        cert = self.connection.getpeercert()
        if not cert:
            return {}
        subject = cert.get("subject", ())
        return _flatten_subject(subject)

    def do_GET(self) -> None:  # noqa: N802
        subject = self._peer_subject()
        if not subject:
            self._reject(400, "Client certificate required")
            return

        if subject.get("commonName") != EXPECTED_CN or subject.get("organizationName") != EXPECTED_ORG:
            self._reject(403, "Invalid node identity")
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        _log(f"accepted {subject.get('commonName', '')}")
        self.wfile.write(f"Hello {EXPECTED_CN}, identity verified. token={TOKEN}\n".encode("utf-8"))


class ThreadedHTTPSServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _build_ssl_context() -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_mode = ssl.CERT_REQUIRED
    context.check_hostname = False
    context.load_cert_chain(
        certfile=str(CERTS_DIR / "server" / "server.crt"),
        keyfile=str(CERTS_DIR / "server" / "server.key"),
    )
    context.load_verify_locations(cafile=str(CERTS_DIR / "ca" / "ca.crt"))
    return context


def run_server() -> None:
    ssl_context = _build_ssl_context()
    httpd = ThreadedHTTPSServer((HOST, PORT), NodeIdentityHandler)
    httpd.socket = ssl_context.wrap_socket(httpd.socket, server_side=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    run_server()
