#!/usr/bin/env python3
"""
Simple mock fake-gcs-server for testing.
"""

import json
import http.server
import socketserver
import sys


class MockGCSHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        sys.stderr.write(f"[MockGCS] {format % args}\n")
        sys.stderr.flush()

    def do_GET(self):
        try:
            self.log_message(f"GET request: {self.path}")

            if "/storage/v1/b/test-bucket-gcp" in self.path:
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                response = {"name": "test-bucket-gcp", "kind": "storage#bucket"}
                self.wfile.write(json.dumps(response).encode())
            elif "/storage/v1/b" in self.path:
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                response = {
                    "kind": "storage#buckets",
                    "items": [{"name": "test-bucket-gcp", "kind": "storage#bucket"}],
                }
                self.wfile.write(json.dumps(response).encode())
            else:
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
        except Exception as e:
            self.log_message(f"Error in GET: {e}")
            self.send_error(500, str(e))

    def do_POST(self):
        try:
            self.log_message(f"POST request: {self.path}")
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            if "/upload/" in self.path:
                response = {
                    "name": "test-gcp.txt",
                    "kind": "storage#object",
                    "bucket": "test-bucket-gcp",
                }
            else:
                response = {"name": "test-bucket-gcp", "kind": "storage#bucket"}

            self.wfile.write(json.dumps(response).encode())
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
    PORT = 4443
    try:
        with ReuseAddrTCPServer(("", PORT), MockGCSHandler) as httpd:
            print(f"Mock fake-gcs-server serving at port {PORT}")
            sys.stdout.flush()
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down mock fake-gcs-server")
    except Exception as e:
        print(f"Error starting mock fake-gcs-server: {e}")
        sys.exit(1)
