"""Read-only phone API on this computer (#82). Contract and set-up: api/README.md

python -m api.server --new-token   # new sign-in code, shown once; the previous one stops working
python -m api.server               # http://127.0.0.1:8520, reachable only from this computer"""
import argparse
import hashlib
import hmac
import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pandas as pd

from api.views import VIEWS, BadRequest, Source, utc

ROOT = Path(__file__).resolve().parents[1]
SESSION, PORT = ROOT / "data" / "api_session.json", 8520


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(path, now, days=30):
    """Only the hash is kept on disk, so the file does not give access."""
    token = secrets.token_urlsafe(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(hash=digest(token), expires=utc(now + pd.Timedelta(days=days)))), encoding="utf-8")
    return token


def session_error(path, header, now):
    """None, 'unauthorized' or 'expired'. Expiry is only told to the owner of the right code."""
    scheme, _, token = (header or "").partition(" ")
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        good, expires = hmac.compare_digest(saved["hash"], digest(token.strip())), pd.Timestamp(saved["expires"])
    except (OSError, ValueError, KeyError, TypeError):
        return "unauthorized"
    if scheme.lower() != "bearer" or not good:
        return "unauthorized"
    return "expired" if now >= expires else None


class Handler(BaseHTTPRequestHandler):
    timeout, server_version, sys_version = 10, "StockSimulator", ""

    def reply(self, status, body):
        raw = json.dumps(body, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(status)
        for name, value in (("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(raw))),
                            ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff")):
            self.send_header(name, value)
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        self.end_headers()
        self.wfile.write(raw)

    def handle_request_line(self, method):
        source, path = self.server.source, self.server.session_path
        problem = session_error(path, self.headers.get("Authorization"), source.now())
        if problem:
            return 401, dict(version=1, error=problem)
        url = urlsplit(self.path)
        if method == "DELETE":
            if url.path != "/v1/session" or url.query:
                return 404, dict(version=1, error="not_found")
            path.unlink(missing_ok=True)
            return 200, dict(version=1, signed_out=True)
        name = url.path.removeprefix("/v1/")
        if not url.path.startswith("/v1/") or name not in VIEWS:
            return 404, dict(version=1, error="not_found")
        view, allowed = VIEWS[name]
        pairs = parse_qsl(url.query, keep_blank_values=True)
        if len(dict(pairs)) != len(pairs) or not set(dict(pairs)) <= set(allowed):
            return 400, dict(version=1, error="bad_request")
        try:
            return 200, view(source, **dict(pairs))
        except BadRequest:
            return 400, dict(version=1, error="bad_request")

    def respond(self, method):
        try:
            status, body = self.handle_request_line(method)
        except Exception as error:  # the phone gets no detail, the terminal only the kind of the fault
            print(f"{method} {type(error).__name__}", file=sys.stderr)
            status, body = 500, dict(version=1, error="internal")
        self.reply(status, body)

    def do_GET(self):
        self.respond("GET")

    def do_DELETE(self):
        self.respond("DELETE")

    def log_message(self, *args):
        pass  # the default log prints the whole address, and a wrongly used one could hold a code


def serve(source, session_path=SESSION, port=PORT):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.source, server.session_path = source, Path(session_path)
    return server


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--new-token", action="store_true")
    p.add_argument("--port", type=int, default=PORT)
    args = p.parse_args()
    if args.new_token:
        print("Belépési kód, 30 napig érvényes, csak most látható:\n" + new_token(SESSION, pd.Timestamp.now(tz="UTC")))
        return
    from sim import TRADING_DAY
    server = serve(Source(TRADING_DAY), port=args.port)
    print(f"http://127.0.0.1:{args.port} · leállítás: Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
