#!/usr/bin/env python3
"""
Simple mock Azurite service for testing.
"""

import http.server
import socketserver
import sys


class MockAzuriteHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        sys.stderr.write(f"[MockAzurite] {format % args}\n")
        sys.stderr.flush()

    def do_GET(self):
        try:
            self.log_message(f"GET request: {self.path}")

            if (
                "/devstoreaccount1/test-container-azure" in self.path
                and "restype=container" in self.path
            ):
                self.send_response(200)
                self.send_header("Content-type", "application/xml")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(
                    b"<Container><Name>test-container-azure</Name></Container>"
                )
            elif "/devstoreaccount1" in self.path and "comp=list" in self.path:
                self.send_response(200)
                self.send_header("Content-type", "application/xml")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                response = """<?xml version="1.0" encoding="utf-8"?>
<EnumerationResults ServiceEndpoint="http://localhost:10000/devstoreaccount1">
    <Containers>
        <Container>
            <Name>test-container-azure</Name>
        </Container>
    </Containers>
</EnumerationResults>"""
                self.wfile.write(response.encode())
            elif "/devstoreaccount1/test-container-azure" in self.path:
                self.send_response(404)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
            else:
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
        except Exception as e:
            self.log_message(f"Error in GET: {e}")
            self.send_error(500, str(e))

    def do_PUT(self):
        try:
            self.log_message(f"PUT request: {self.path}")
            self.send_response(201)
            self.send_header("Content-type", "application/xml")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
        except Exception as e:
            self.log_message(f"Error in PUT: {e}")

    def do_POST(self):
        try:
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
        except Exception as e:
            self.log_message(f"Error in POST: {e}")


class ReuseAddrTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


if __name__ == "__main__":
    PORT = 10000
    try:
        with ReuseAddrTCPServer(("", PORT), MockAzuriteHandler) as httpd:
            print(f"Mock Azurite serving at port {PORT}")
            sys.stdout.flush()
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down mock Azurite")
    except Exception as e:
        print(f"Error starting mock Azurite: {e}")
        sys.exit(1)
