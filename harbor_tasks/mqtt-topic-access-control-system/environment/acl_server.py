#!/usr/bin/env python3

"""
Skeleton implementation for the MQTT Topic Access Control System.

This file is provided as a structural reference for agents and humans.
The test environment will NOT use this file directly; instead, your
`solution.sh` script must create `/app/acl_server.py` inside the container,
typically by emitting a full implementation via a heredoc.

You should mirror this structure in `/app/acl_server.py` and fill in all
the required business logic as described in `task.yaml`.
"""

import socket
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Tuple


TCP_PORT = 1884
HTTP_PORT = 8080


class ACLServer:
    """
    Core ACL server that:
    - Loads ACL data from `/app/data/acl.yaml`
    - Validates CONNECT, PUBLISH, SUBSCRIBE requests
    - Applies ACL updates coming from TCP (ACL_UPDATE) and HTTP API
    """

    def __init__(self) -> None:
        # TODO: initialize users, groups, locks, and load ACL from YAML
        raise NotImplementedError("ACLServer.__init__ must be implemented")

    def _load_acl(self) -> None:
        """Load ACL configuration from `/app/data/acl.yaml`."""
        raise NotImplementedError("_load_acl must be implemented")

    def validate_connect(self, username: str, client_id: str) -> Tuple[bool, str]:
        """
        Validate CONNECT operation.

        Returns:
            (allowed: bool, reason: str)
        """
        raise NotImplementedError("validate_connect must be implemented")

    def validate_publish(self, username: str, topic: str) -> Tuple[bool, str]:
        """
        Validate PUBLISH operation (write access for a topic).

        Returns:
            (allowed: bool, reason: str)
        """
        raise NotImplementedError("validate_publish must be implemented")

    def validate_subscribe(self, username: str, topic_filter: str) -> Tuple[bool, str]:
        """
        Validate SUBSCRIBE operation (read access for a topic filter).

        Returns:
            (allowed: bool, reason: str)
        """
        raise NotImplementedError("validate_subscribe must be implemented")

    def handle_tcp_client(self, sock: socket.socket, addr: Tuple[str, int]) -> None:
        """
        Handle a single TCP client connection on port 1884.

        This method should:
          - Read the binary protocol messages
          - Dispatch to validate_* or ACL update handlers
          - Send back the 3-byte response packets
        """
        raise NotImplementedError("handle_tcp_client must be implemented")

    def run_tcp_server(self) -> None:
        """
        Start the TCP server on `TCP_PORT` and accept multiple concurrent clients.
        Each client should typically be handled in its own thread.
        """
        raise NotImplementedError("run_tcp_server must be implemented")


class ACLHTTPHandler(BaseHTTPRequestHandler):
    """
    HTTP handler exposing the REST API for ACL updates:
      - POST /api/acl/permissions
      - DELETE /api/acl/permissions/:username/:topic
      - POST /api/acl/users
      - DELETE /api/acl/users/:username
      - POST /api/acl/groups
      - DELETE /api/acl/groups/:name
      - POST /api/acl/users/:username/groups
      - DELETE /api/acl/users/:username/groups/:group
    """

    def __init__(self, acl_server: ACLServer, *args, **kwargs):
        self.acl_server = acl_server
        super().__init__(*args, **kwargs)

    def do_POST(self) -> None:
        """Handle HTTP POST requests for ACL mutations."""
        raise NotImplementedError("ACLHTTPHandler.do_POST must be implemented")

    def do_DELETE(self) -> None:
        """Handle HTTP DELETE requests for ACL mutations."""
        raise NotImplementedError("ACLHTTPHandler.do_DELETE must be implemented")

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        """Suppress default HTTP server logging."""
        # Intentionally left blank to avoid noisy stderr logs.
        return


def run_http_server(acl_server: ACLServer) -> None:
    """
    Run the HTTP server on `HTTP_PORT`, binding to 0.0.0.0.

    This is typically started in a background thread from `__main__`.
    """

    def handler(*args, **kwargs):
        return ACLHTTPHandler(acl_server, *args, **kwargs)

    httpd = HTTPServer(("0.0.0.0", HTTP_PORT), handler)
    httpd.serve_forever()


def main() -> None:
    """
    Entry point for the ACL server.

    In the real implementation (emitted into `/app/acl_server.py` by `solution.sh`),
    you should:
      - Instantiate `ACLServer`
      - Start the HTTP server in a daemon thread
      - Run the TCP server in the main thread
    """
    raise NotImplementedError(
        "main() must be implemented in the real /app/acl_server.py implementation"
    )


if __name__ == "__main__":
    main()


