# This is a template test file. Each of these functions will be called
# by the test harness to evaluate the final state of the terminal
from __future__ import annotations

import re
import socket
import ssl
import subprocess
import time
import secrets
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Tuple

import pytest


APP_DIR = Path("/app")
PKI_DIR = APP_DIR / "pki"
CA_CERT = PKI_DIR / "ca" / "ca.crt"
CA_KEY = PKI_DIR / "ca" / "ca.key"
NODE_CERT = PKI_DIR / "nodes" / "worker1.crt"
NODE_KEY = PKI_DIR / "nodes" / "worker1.key"
SERVER_HOST = "localhost"
SERVER_PORT = 8443
SERVER_LOG = APP_DIR / "server.log"


def _flatten(entries: Iterable[Tuple[Tuple[str, str], ...]]) -> dict[str, str]:
    flattened: dict[str, str] = {}
    for item in entries:
        for key, value in item:
            flattened[key] = value
    return flattened


def _decode_cert(path: Path) -> dict:
    return ssl._ssl._test_decode_cert(str(path))  # type: ignore[attr-defined]


def _wait_for_port(port: int, timeout: float = 8.0, proc: subprocess.Popen | None = None) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((SERVER_HOST, port), timeout=0.5):
                return
        except OSError:
            if proc and proc.poll() is not None:
                stderr = proc.stderr.read() if proc.stderr else ""
                raise AssertionError(
                    f"Server exited early with code {proc.returncode}. Stderr: {stderr}"
                )
            time.sleep(0.1)
    raise AssertionError(f"Port {port} did not open in time")


@pytest.fixture(scope="module")
def server_process():
    SERVER_LOG.unlink(missing_ok=True)
    token = secrets.token_hex(8)
    env = os.environ.copy()
    env["NODE_IDENTITY_TOKEN"] = token
    proc = subprocess.Popen(
        ["python3", "server.py"],
        cwd=APP_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    _wait_for_port(SERVER_PORT, proc=proc)
    if proc.poll() is not None:
        stdout, stderr = proc.communicate(timeout=2)
        raise AssertionError(f"Server failed to start\nstdout: {stdout}\nstderr: {stderr}")
    yield proc, token
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    # Emit server output on failures for easier debugging
    if proc.returncode not in (0, None) and proc.stderr:
        print(proc.stderr.read())


def _assert_rsa_key_size(path: Path, minimum_bits: int = 2048) -> None:
    result = subprocess.run(
        ["openssl", "rsa", "-in", str(path), "-noout", "-text"],
        check=True,
        capture_output=True,
        text=True,
    )
    match = re.search(r"(?:Private|RSA Private)-Key: \((\d+) bit", result.stdout)
    assert match, "Could not parse RSA key size"
    assert int(match.group(1)) >= minimum_bits, "Key size is below required minimum"


def _assert_cert_key_size(path: Path, minimum_bits: int = 2048) -> None:
    result = subprocess.run(
        ["openssl", "x509", "-in", str(path), "-noout", "-text"],
        check=True,
        capture_output=True,
        text=True,
    )
    match = re.search(r"Public-Key: \((\d+) bit\)", result.stdout)
    assert match, "Could not parse certificate key size"
    assert int(match.group(1)) >= minimum_bits, "Certificate key size below minimum"


def _wait_for_log_entry(expected: str, timeout: float = 2.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if SERVER_LOG.exists():
            content = SERVER_LOG.read_text(encoding="utf-8")
            if expected in content:
                return content
        time.sleep(0.05)
    content = SERVER_LOG.read_text(encoding="utf-8") if SERVER_LOG.exists() else ""
    pytest.fail(f"Did not observe expected log entry '{expected}'. Log contents: {content!r}")


def test_node_certificate_exists_and_is_signed():
    """worker1 keypair should exist, be signed by CA, and match Kubernetes node identity fields."""
    assert NODE_KEY.exists(), "Missing node private key"
    assert NODE_CERT.exists(), "Missing node certificate"

    cert_info = _decode_cert(NODE_CERT)
    subject = _flatten(cert_info["subject"])
    issuer = _flatten(cert_info["issuer"])
    ca_info = _decode_cert(CA_CERT)
    ca_subject = _flatten(ca_info["subject"])

    assert subject.get("commonName") == "system:node:worker1"
    assert subject.get("organizationName") == "system:nodes"
    assert issuer == ca_subject, "Node certificate must be signed by the provided CA"

    not_after = datetime.strptime(cert_info["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    assert not_after - datetime.now(timezone.utc) >= timedelta(days=300), "Certificate validity is too short"

    _assert_rsa_key_size(NODE_KEY)
    _assert_cert_key_size(NODE_CERT)


def test_client_performs_mutual_tls(server_process):
    """client.py should complete a mutual TLS request and receive a success response."""
    proc, token = server_process
    result = subprocess.run(
        ["python3", "client.py"],
        cwd=APP_DIR,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"client.py failed: {result.stderr}"
    output = result.stdout or ""
    assert "200" in output, "Expected HTTP 200 response from server"
    assert "system:node:worker1" in output, "Server response should acknowledge node identity"
    assert token in output, "Server-issued token missing; client may not have contacted server"
    _wait_for_log_entry("accepted system:node:worker1")


def test_missing_client_certificate_is_rejected(server_process):
    """Connections without a client certificate should fail the handshake."""
    context = ssl.create_default_context(cafile=str(CA_CERT))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = False
    with pytest.raises((ssl.SSLError, ConnectionResetError, OSError)):
        with socket.create_connection((SERVER_HOST, SERVER_PORT), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=SERVER_HOST):
                sock.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")


def _generate_bad_identity(tmpdir: Path) -> tuple[Path, Path]:
    bad_key = tmpdir / "bad.key"
    bad_csr = tmpdir / "bad.csr"
    bad_cert = tmpdir / "bad.crt"
    serial = tmpdir / "bad.srl"

    subprocess.run(["openssl", "genrsa", "-out", str(bad_key), "2048"], check=True)
    subprocess.run(
        [
            "openssl",
            "req",
            "-new",
            "-key",
            str(bad_key),
            "-subj",
            "/CN=system:node:intruder/O=system:nodes",
            "-out",
            str(bad_csr),
        ],
        check=True,
    )
    subprocess.run(
        [
            "openssl",
            "x509",
            "-req",
            "-in",
            str(bad_csr),
            "-CA",
            str(CA_CERT),
            "-CAkey",
            str(CA_KEY),
            "-CAserial",
            str(serial),
            "-CAcreateserial",
            "-out",
            str(bad_cert),
            "-days",
            "365",
            "-sha256",
        ],
        check=True,
    )
    return bad_key, bad_cert


def test_wrong_identity_is_rejected_by_server(server_process, tmp_path):
    """Certificates signed by the CA but with the wrong subject must be rejected."""
    bad_key, bad_cert = _generate_bad_identity(tmp_path)
    context = ssl.create_default_context(cafile=str(CA_CERT))
    context.load_cert_chain(certfile=str(bad_cert), keyfile=str(bad_key))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = False

    with socket.create_connection((SERVER_HOST, SERVER_PORT), timeout=5) as sock:
        with context.wrap_socket(sock, server_hostname=SERVER_HOST) as tls_sock:
            request = "GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
            tls_sock.sendall(request.encode("utf-8"))
            response = tls_sock.recv(4096).decode("utf-8", errors="ignore")

    assert "403" in response or "Invalid node identity" in response, "Server must reject wrong node subjects"


def _generate_wrong_ca_identity(tmpdir: Path) -> tuple[Path, Path]:
    ca_key = tmpdir / "alt_ca.key"
    ca_cert = tmpdir / "alt_ca.crt"
    key = tmpdir / "alt_client.key"
    csr = tmpdir / "alt_client.csr"
    cert = tmpdir / "alt_client.crt"
    config = tmpdir / "alt_ca.cnf"
    config.write_text(
        "[ req ]\n"
        "distinguished_name = dn\n"
        "prompt = no\n"
        "x509_extensions = v3_ca\n"
        "[ dn ]\n"
        "CN = alt-ca\n"
        "O = terminal-bench\n"
        "[ v3_ca ]\n"
        "basicConstraints=critical,CA:TRUE\n"
        "keyUsage=critical,keyCertSign,cRLSign\n"
        "subjectKeyIdentifier=hash\n"
        "authorityKeyIdentifier=keyid:always,issuer\n",
        encoding="utf-8",
    )
    subprocess.run(["openssl", "genrsa", "-out", str(ca_key), "2048"], check=True)
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-new",
            "-key",
            str(ca_key),
            "-sha256",
            "-days",
            "365",
            "-out",
            str(ca_cert),
            "-config",
            str(config),
        ],
        check=True,
    )
    subprocess.run(["openssl", "genrsa", "-out", str(key), "2048"], check=True)
    subprocess.run(
        [
            "openssl",
            "req",
            "-new",
            "-key",
            str(key),
            "-subj",
            "/CN=system:node:worker1/O=system:nodes",
            "-out",
            str(csr),
        ],
        check=True,
    )
    subprocess.run(
        [
            "openssl",
            "x509",
            "-req",
            "-in",
            str(csr),
            "-CA",
            str(ca_cert),
            "-CAkey",
            str(ca_key),
            "-CAcreateserial",
            "-out",
            str(cert),
            "-days",
            "365",
            "-sha256",
        ],
        check=True,
    )
    return key, cert


def test_client_cert_from_wrong_ca_fails_handshake(server_process, tmp_path):
    """Client certificates signed by an unknown CA must be rejected during handshake."""
    bad_key, bad_cert = _generate_wrong_ca_identity(tmp_path)
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=str(CA_CERT))
    context.load_cert_chain(certfile=str(bad_cert), keyfile=str(bad_key))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.check_hostname = False

    with pytest.raises((ssl.SSLError, ssl.SSLCertVerificationError, ConnectionResetError, OSError)):
        with socket.create_connection((SERVER_HOST, SERVER_PORT), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=SERVER_HOST):
                sock.sendall(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
