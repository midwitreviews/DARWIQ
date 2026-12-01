"""Local web UI for DARWIQ: serves docs/index.html and scores passages with writingtoiq.com.

    python server.py            # live mode: real scores from writingtoiq.com
    python server.py --offline  # stand-in scorer, no network

Then open http://127.0.0.1:8000. Only listens on localhost.
"""
from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from scorers import CachedScorer, OfflineScorer, SiteScorer

PAGE = Path(__file__).parent / "docs" / "index.html"
MAX_BODY = 20_000


def make_handler(scorer: CachedScorer, inner, live: bool):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/ping":
                self._send(200, json.dumps({"live": live}).encode())
            else:
                self._send(404, b'{"error":"not found"}')

        def do_POST(self):
            if self.path != "/api/score":
                return self._send(404, b'{"error":"not found"}')
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length > MAX_BODY:
                    raise ValueError("too big")
                text = json.loads(self.rfile.read(length))["text"]
                if not isinstance(text, str):
                    raise TypeError
            except (ValueError, KeyError, TypeError):
                return self._send(400, b'{"error":"bad request"}')
            iq = scorer.score(text)
            self._send(200, json.dumps({"iq": iq, "reason": inner.last_reason}).encode())

        def log_message(self, *args):  # keep the terminal quiet
            pass

    return Handler


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Local DARWIQ web interface.")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--delay", type=float, default=1.0, help="seconds between website requests (default 1.0)")
    p.add_argument("--offline", action="store_true", help="use the stand-in scorer instead of writingtoiq.com")
    args = p.parse_args(argv)

    inner = OfflineScorer() if args.offline else SiteScorer(delay=args.delay)
    # Plain HTTPServer handles one request at a time, which keeps site requests politely spaced.
    server = HTTPServer(("127.0.0.1", args.port), make_handler(CachedScorer(inner), inner, not args.offline))
    print(f"DARWIQ ({'stand-in scorer' if args.offline else 'live writingtoiq.com'}) at http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
