"""Client stub for node identity hardening task."""

from __future__ import annotations

import socket
import ssl


def build_ssl_context() -> ssl.SSLContext:
    """Return an SSL context configured for mutual TLS.

    TODO: configure the context to trust the CA at pki/ca/ca.crt and present
    the worker1 client certificate (pki/nodes/worker1.crt + worker1.key).
    """
    raise NotImplementedError("Configure mutual TLS for the node client")


def send_request(context: ssl.SSLContext, host: str, port: int) -> str:
    """Connect to the server, send a GET request, and return the response body."""
    with socket.create_connection((host, port)) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls_sock:
            request = "GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
            tls_sock.sendall(request.encode("utf-8"))
            chunks: list[bytes] = []
            while True:
                data = tls_sock.recv(4096)
                if not data:
                    break
                chunks.append(data)
    return b"".join(chunks).decode("utf-8", errors="replace")


def main() -> None:
    host = "localhost"
    port = 8443
    context = build_ssl_context()
    response = send_request(context, host, port)
    print(response)


if __name__ == "__main__":
    main()
