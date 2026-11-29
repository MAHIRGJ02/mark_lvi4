import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(__file__))
from _core import handle_chat  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except Exception:
            return self._send(400, {"error": "Invalid JSON."})
        try:
            code, obj = handle_chat(body)
        except Exception as exc:  # never return an empty/HTML 500
            code, obj = 500, {"error": f"Server error: {exc}"}
        self._send(code, obj)

    def do_GET(self):
        self._send(405, {"error": "Use POST."})
