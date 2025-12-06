import os
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        greeting = os.getenv("MYAPP_GREETING", "Hello from myapp")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(greeting.encode("utf-8"))

    def log_message(self, fmt, *args):
        # Log to a file instead of stderr
        msg = "%s - - [%s] %s\n" % (
            self.client_address[0],
            self.log_date_time_string(),
            fmt % args,
        )
        with open("/var/log/myapp/access.log", "a", encoding="utf-8") as f:
            f.write(msg)

def run():
    host = "0.0.0.0"
    port = 8000
    httpd = HTTPServer((host, port), Handler)
    httpd.serve_forever()

if __name__ == "__main__":
    run()
