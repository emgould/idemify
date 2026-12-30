"""Keep bearer and ownership tokens out of workflow execution history."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from guard import rename


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if (
            self.path != "/rename"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send_error(400)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 1024:
                return self.send_error(400)
            body = json.loads(self.rfile.read(size))
        except ValueError:
            return self.send_error(400)
        if body != {"file_id": "abc", "name": "n8n budget"}:
            return self.send_error(400)
        try:
            outcome = rename(body["file_id"], body["name"])
        except Exception:
            return self.send_error(503)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"outcome": outcome}).encode())


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8787), Handler).serve_forever()
