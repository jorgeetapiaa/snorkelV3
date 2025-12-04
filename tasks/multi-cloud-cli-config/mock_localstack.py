#!/usr/bin/env python3
"""
Simple mock LocalStack service for testing multi-cloud CLI configuration.
"""

import json
import http.server
import socketserver
import sys


class MockLocalStackHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        sys.stderr.write(f"[MockLocalStack] {format % args}\n")
        sys.stderr.flush()

    def do_GET(self):
        try:
            self.log_message(f"GET request: '{self.path}' (exact match check)")

            if "invalid" in self.path:
                self.send_response(404)
                self.send_header("Content-type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(b'{"error": "Not found"}')
                self.log_message(f"Returned 404 for invalid endpoint: {self.path}")
            elif self.path == "/_localstack/health":
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                health_response = {"services": {"s3": "available"}, "version": "3.8.1"}
                self.wfile.write(json.dumps(health_response).encode())
                self.log_message("Health check responded successfully")
            elif "/devstoreaccount1/test-container-azure" in self.path:
                self.send_response(200)
                self.send_header("Content-type", "application/xml")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(
                    b"<Container><Name>test-container-azure</Name></Container>"
                )
            elif self.path.startswith("/"):
                self.send_response(200)
                self.send_header("Content-type", "application/xml")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                response = """<?xml version="1.0" encoding="UTF-8"?>
<ListAllMyBucketsResult>
    <Buckets>
        <Bucket>
            <Name>test-bucket-aws</Name>
            <CreationDate>2025-11-16T12:00:00.000Z</CreationDate>
        </Bucket>
    </Buckets>
</ListAllMyBucketsResult>"""
                self.wfile.write(response.encode())
            else:
                self.send_response(404)
                self.send_header("Content-type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(b'{"error": "Not found"}')
                self.log_message(f"Returned 404 for unmatched path: {self.path}")
        except Exception as e:
            self.log_message(f"Error in GET: {e}")
            self.send_error(500, str(e))

    def do_PUT(self):
        try:
            self.send_response(200)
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

    def do_OPTIONS(self):
        try:
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header(
                "Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS"
            )
            self.send_header("Access-Control-Allow-Headers", "*")
            self.end_headers()
        except Exception as e:
            self.log_message(f"Error in OPTIONS: {e}")


class ReuseAddrTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


if __name__ == "__main__":
    PORT = 4566
    try:
        with ReuseAddrTCPServer(("", PORT), MockLocalStackHandler) as httpd:
            print(f"Mock LocalStack serving at port {PORT}")
            sys.stdout.flush()
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down mock LocalStack")
    except Exception as e:
        print(f"Error starting mock LocalStack: {e}")
        sys.exit(1)
