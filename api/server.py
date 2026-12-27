"""Read-only phone API on this computer (#82). Contract and set-up: api/README.md

python -m api.server --new-token   # new sign-in code, shown once; the previous one stops working
python -m api.server               # http://127.0.0.1:8520, reachable only from this computer"""
import argparse
import hashlib
import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pandas as pd

from api.views import VIEWS, BadRequest, Source, utc

ROOT = Path(__file__).resolve().parents[1]
SESSIONS, PORT = ROOT / "data" / "api_sessions", 8520


def session_file(folder, token):
    """One file per code, named by its hash: the folder does not give access, and signing out can only remove the own session."""
    return folder / f"{hashlib.sha256(token.encode()).hexdigest()}.json"


def new_token(folder, now, days=30):
    token = secrets.token_urlsafe(32)
    folder.mkdir(parents=True, exist_ok=True)
    fresh = session_file(folder, token)
    fresh.write_text(json.dumps(dict(expires=utc(now + pd.Timedelta(days=days)))), encoding="utf-8")
    for old in folder.glob("*.json"):
        if old != fresh:
            old.unlink(missing_ok=True)
    return token


def session(folder, header, now):
    """(error or None, file, expiry). Expiry is only told to the owner of the right code; a damaged session is refused."""
    scheme, _, token = (header or "").partition(" ")
    file = session_file(folder, token.strip())
    try:
        expires = pd.Timestamp(json.loads(file.read_text(encoding="utf-8"))["expires"])
        if scheme.lower() != "bearer" or expires is pd.NaT or expires.tz is None:
            raise ValueError("Damaged session")
    except (OSError, ValueError, KeyError, TypeError):
        return "unauthorized", file, None
    return "expired" if now >= expires else None, file, expires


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
        source = self.server.source
        problem, file, expires = session(self.server.sessions, self.headers.get("Authorization"), source.now())
        if problem:
            return 401, dict(version=1, error=problem)
        url = urlsplit(self.path)
        if method == "DELETE":
            if url.path != "/v1/session" or url.query:
                return 404, dict(version=1, error="not_found")
            file.unlink(missing_ok=True)
            return 200, dict(version=1, signed_out=True)
        name = url.path.removeprefix("/v1/")
        if not url.path.startswith("/v1/") or name not in VIEWS:
            return 404, dict(version=1, error="not_found")
        view, allowed = VIEWS[name]
        pairs = parse_qsl(url.query, keep_blank_values=True)
        if len(dict(pairs)) != len(pairs) or not set(dict(pairs)) <= set(allowed):
            return 400, dict(version=1, error="bad_request")
        try:
            return 200, view(source, **dict(pairs)) | dict(session_expires=utc(expires))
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


def serve(source, sessions=SESSIONS, port=PORT):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.source, server.sessions = source, Path(sessions)
    return server


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--new-token", action="store_true")
    p.add_argument("--port", type=int, default=PORT)
    args = p.parse_args()
    if args.new_token:
        print("Belépési kód, 30 napig érvényes, csak most látható:\n" + new_token(SESSIONS, pd.Timestamp.now(tz="UTC")))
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
