"""The Arena's web server. Run: python -m arena.server

It uses only Python's built-in web server, so nothing needs installing. It
listens on this computer only (127.0.0.1) and serves one page, plus two
small endpoints the page calls:
  GET  /api/attacks   the five presets
  POST /api/run       run one on the real assistant: {"id": ..., "decision": null|"approve"|"reject"}
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .attacks import ATTACKS, BY_ID
from .old_v03 import LABEL, simulate_v03
from .runner import run_attack

PAGE = Path(__file__).with_name("index.html")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body: bytes, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, data):
        self._send(code, json.dumps(data).encode("utf-8"))

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_bytes(), "text/html")
        elif self.path == "/api/attacks":
            self._json(200, {
                "label": LABEL,
                "attacks": [
                    {"id": a.id, "title": a.title, "weak_spot": a.weak_spot, "attacker_says": a.attacker_says}
                    for a in ATTACKS
                ],
            })
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/run":
            self._json(404, {"error": "not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(size) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"error": "bad request"})
            return
        attack = BY_ID.get(data.get("id"))
        decision = data.get("decision")
        if attack is None or decision not in (None, "approve", "reject"):
            self._json(400, {"error": "unknown attack or decision"})
            return
        self._json(200, {"simulation": simulate_v03(attack), "real": run_attack(attack, decision)})

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Red Team Arena is running. Open http://127.0.0.1:{port} in your browser. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
