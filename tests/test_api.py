"""python -m tests.test_api --write   # rewrites the example answers of api/fixtures after an intended change of the contract"""
import http.client
import io
import json
import sqlite3
import sys
import tempfile
import threading
import unittest
from contextlib import closing, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd

from api import views
from api.server import new_token, serve, session
from paper.scan_coverage import PARTIAL_WARNING
from validation.holdout import FROZEN_ID

FIXTURES = Path(__file__).resolve().parents[1] / "api" / "fixtures"
MONDAY, EVENING = "2027-01-04", "2027-01-05T00:30:00Z"  # 19:30 in New York after Monday's close
CREATED = "2027-01-04T22:00:00+00:00"
BUY = dict(kind="decision", day=MONDAY, action="buy", reason="first_ranked", ticker="AAA", close=20., vix=30., rank=.9, model_id=FROZEN_ID,
           holdout=True, scan_date=MONDAY, scan_created=CREATED, snapshot_id="s", recorded_at="2027-01-04T22:05:00+00:00", excluded={})
SKIP = {k: v for k, v in BUY.items() if k not in ("ticker", "close", "rank")} | dict(action="skip", reason="no_signal", vix=15.)
TABLE = pd.DataFrame([("AAA", 20., .9, 5e6, .9, 3e9, -.2, 126), ("BBB", 30., .9, 5e6, .8, 3e9, -.1, 126), ("CCC", 30., .2, 5e6, .95, 3e9, -.1, 126), ("SPC", 30., .9, 5e6, .95, 3e9, -.1, 126)],
                     columns=["ticker", "price", "rv63", "dv20", "fund", "mc", "ret3y", "h"])
SCAN = dict(date=MONDAY, created=CREATED, closed_session=True, lag=756, tickers=4, table=TABLE,
            coverage=dict(requested=5, ok=4, missing=0, short=1, stale=0, invalid_price=0, error=0))
HOLD = SKIP | dict(day="2027-01-05", scan_date="2027-01-05", scan_created="2027-01-05T22:00:00+00:00", recorded_at="2027-01-05T22:05:00+00:00", reason="holding", open_day=MONDAY, open_target=22.3)
TUESDAY = SCAN | dict(date="2027-01-05", created="2027-01-05T22:00:00+00:00")
PARTIAL = SCAN | dict(coverage=SCAN["coverage"] | dict(short=0, stale=1))


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "names.csv").write_text("Symbol,Name\nAAA,Alpha\nSPC,Some Acquisition Corp\n", encoding="utf-8")
        self.now = pd.Timestamp(EVENING)

    def source(self, events=(BUY,), scan=SCAN, now=EVENING):
        self.now, log = pd.Timestamp(now), self.dir / "log.sqlite3"
        log.unlink(missing_ok=True)
        if events is not None:
            with closing(sqlite3.connect(log)) as db, db:
                db.execute("CREATE TABLE events (payload TEXT)")
                db.executemany("INSERT INTO events VALUES (?)", [(json.dumps(e),) for e in events])
        (self.dir / "scan").unlink(missing_ok=True)
        if scan is not None:
            joblib.dump(scan, self.dir / "scan")
        return views.Source(pd.offsets.BDay(), log, self.dir / "scan", self.dir / "names.csv", lambda: self.now)


def examples(case):
    archive = {"main-adaptive30": {"days": [dict(date="2026-12-01", equity=1., positions=0), dict(date="2026-12-02", equity=1.1, positions=1)],
                                   "trades": [dict(symbol="AAA", entry="2026-12-01", price=10., exit="2026-12-02", gross=.1, target=True)]}}
    good, later = case.source(), "2027-01-05T15:00:00Z"
    out = {"decision_buy": views.decision(good), "candidates": views.candidates(good), "portfolio": views.portfolio(good), "widget_decision": views.widget(good, "decision")}
    partial = case.source(scan=PARTIAL)
    out |= {"decision_partial": views.decision(partial), "widget_partial": views.widget(partial, "decision"), "portfolio_partial": views.portfolio(partial)}
    out["decision_none"] = views.decision(case.source([SKIP]))
    expired = case.source(now=later)
    out |= {"decision_expired": views.decision(expired), "portfolio_unconfirmed": views.portfolio(expired)}
    out["portfolio_held"] = views.portfolio(case.source([BUY, HOLD], TUESDAY, "2027-01-06T00:30:00Z"))
    out["decision_stale"] = views.decision(case.source(now="2027-01-07T00:30:00Z"))
    out["decision_missing"] = views.decision(case.source(None, None))
    with patch.object(views, "archive", lambda: archive):
        out["simulation"] = views.simulation(good)
        out["widget_results"] = views.widget(good)
    return out | {"error_expired": dict(version=1, error="expired"), "error_unauthorized": dict(version=1, error="unauthorized")}


class Views(Case):
    def test_examples_match_the_contract(self):
        got = examples(self)
        self.assertEqual(set(got), {f.stem for f in FIXTURES.glob("*.json")})
        for name, value in got.items():
            with self.subTest(name):
                self.assertEqual(json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8")), json.loads(json.dumps(value, allow_nan=False)))

    def test_a_purchase_is_shown_only_until_the_next_open(self):
        buy = views.decision(self.source())
        self.assertEqual((buy["state"], buy["data"]["ticker"], buy["valid_until"]), ("fresh", "AAA", "2027-01-05T14:30:00Z"))
        late = views.decision(self.source(now="2027-01-05T14:30:00Z"))
        self.assertEqual((late["state"], late["data"]["action"], late["data"]["ticker"]), ("stale", "none", None))

    def test_a_hidden_purchase_is_hidden_everywhere(self):
        source = self.source(scan=SCAN | dict(created="2027-01-04T23:00:00+00:00"))  # scanned again after the decision
        self.assertEqual(views.decision(source)["data"]["action"], "none")
        self.assertIsNone(views.portfolio(source)["data"]["position"])
        self.assertIsNone(views.widget(source, "decision")["data"]["ticker"])

    def test_faulty_sources_are_never_fresh(self):
        source = self.source(scan=PARTIAL)
        for v in (views.decision(source), views.portfolio(source), views.candidates(source), views.widget(source, "decision")):
            self.assertEqual((v["state"], v["warning"]), ("partial", PARTIAL_WARNING), v["view"])
        for wrong in (None, dict(created="2027-01-04T23:00:00+00:00"), dict(lag=0), dict(date="2027-01-03"), dict(date="bad"), dict(closed_session=False)):
            source = self.source([SKIP], wrong and SCAN | wrong)  # the skipped day stays, its source is not proven
            v, w = views.decision(source), views.widget(source, "decision")
            self.assertEqual(v["data"]["coverage"], "unknown", wrong)
            for x in (v, w):
                self.assertEqual((x["state"], x["data"]["action"], x["warning"]), ("partial", "none", views.WARNINGS["unknown"]), wrong)
        for wrong in (dict(date="bad"), dict(date=None), dict(date="2027-01-06"), dict(date="2027-01-03"), dict(lag=0), dict(closed_session=False), dict(created="bad"),
                      dict(created=None), dict(table=None), dict(table=pd.concat([TABLE, TABLE]))):
            v = views.candidates(self.source(scan=SCAN | wrong))
            self.assertEqual((v["state"], v["data"]), ("missing", None), wrong)
        self.assertEqual(views.candidates(self.source(scan=PARTIAL))["state"], "partial")
        self.assertEqual(views.candidates(self.source(scan={k: v for k, v in SCAN.items() if k != "coverage"}))["state"], "partial")
        self.assertEqual(views.candidates(self.source(now="2027-01-06T00:30:00Z"))["state"], "stale")
        self.assertEqual(views.candidates(self.source(scan=None))["state"], "missing")
        source = self.source()
        source.log.write_bytes(b"not a database")
        (self.dir / "scan").write_bytes(b"broken")
        self.assertEqual([v(source)["state"] for v in (views.decision, views.candidates, views.portfolio)], ["missing"] * 3)

    def test_a_position_is_held_only_when_the_log_proves_it(self):
        def status(*args, **kw):
            v = views.portfolio(self.source(*args, **kw))
            return v["state"], v["data"]["position"]["status"], v["valid_until"]
        self.assertEqual(status(), ("fresh", "planned", "2027-01-05T14:30:00Z"))
        self.assertEqual(status(now="2027-01-05T14:30:00Z"), ("stale", "unconfirmed", None))
        self.assertEqual(status(now="2027-01-07T00:30:00Z"), ("stale", "unconfirmed", None))
        self.assertEqual(status([BUY, HOLD], TUESDAY, "2027-01-06T00:30:00Z"), ("fresh", "held", "2027-01-06T21:00:00Z"))
        self.assertEqual(status([BUY, HOLD | dict(open_target=None, reason="price_gap")], TUESDAY, "2027-01-06T00:30:00Z"), ("stale", "unconfirmed", None))
        self.assertEqual(status([BUY, HOLD], TUESDAY, "2027-01-08T00:30:00Z")[:2], ("stale", "held"))

    def test_candidates_are_not_signals_without_the_vix(self):
        listed = views.candidates(self.source())["data"]
        self.assertEqual(([x["ticker"] for x in listed["items"]], listed["signal_day"]), (["AAA", "BBB"], True))
        self.assertFalse(views.candidates(self.source([SKIP]))["data"]["signal_day"])
        for events, scan in ((None, SCAN), ([BUY | dict(model_id="other")], SCAN), ([BUY | dict(holdout=False)], SCAN), ([BUY], SCAN | dict(created="2027-01-04T23:00:00+00:00"))):
            self.assertIsNone(views.candidates(self.source(events, scan))["data"]["signal_day"])

    def test_the_bundled_runs_are_served_as_history(self):
        for strategy in views.STRATEGIES:
            for period in views.PERIODS:
                v = views.simulation(None, strategy, period)
                self.assertEqual((v["kind"], v["state"], v["strategy_id"], v["valid_until"]), ("history", "archived", strategy, None))
                self.assertTrue(v["data"]["days"] and v["data"]["trades"])


class Server(Case):
    def setUp(self):
        super().setUp()
        self.sessions = self.dir / "sessions"
        self.token = new_token(self.sessions, self.now)
        self.server = serve(self.source(), self.sessions, 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, path="/v1/decision", token="", method="GET"):
        link = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        self.addCleanup(link.close)
        link.request(method, path, headers={"Authorization": f"Bearer {token or self.token}"} if token is not None else {})
        r = link.getresponse()
        self.assertEqual(r.getheader("Cache-Control"), "no-store")
        return r.status, json.loads(r.read())

    def test_every_view_needs_the_code(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        for path in ("/v1/decision", "/v1/candidates", "/v1/portfolio", "/v1/simulation", "/v1/widget?area=decision", "/", "/v1/none"):
            for token in (None, "wrong", self.token + "x"):
                self.assertEqual(self.ask(path, token), (401, dict(version=1, error="unauthorized")))
        self.assertEqual(self.ask()[1]["data"]["ticker"], "AAA")

    def test_expired_and_signed_out_sessions(self):
        self.now += pd.Timedelta(days=30)
        self.assertEqual(self.ask(), (401, dict(version=1, error="expired")))
        self.assertEqual(self.ask(token="wrong")[1]["error"], "unauthorized")
        self.now -= pd.Timedelta(days=1)
        self.assertEqual(self.ask("/v1/session", method="DELETE")[0], 200)
        self.assertEqual(self.ask(), (401, dict(version=1, error="unauthorized")))

    def test_a_new_code_ends_the_previous_one_and_is_not_stored(self):
        fresh = new_token(self.sessions, self.now)
        file, = self.sessions.iterdir()
        self.assertNotIn(fresh, file.name + file.read_text())
        self.assertEqual((self.ask()[0], self.ask(token=fresh)[0]), (401, 200))
        self.assertEqual(self.ask(token=fresh)[1]["session_expires"], "2027-02-04T00:30:00Z")

    def test_a_late_sign_out_cannot_end_a_newer_session(self):
        checked = []

        def rotate(*args):  # the new code is made after the old one was accepted, before its file is removed
            out = session(*args)
            checked.append(new_token(self.sessions, self.now))
            return out
        with patch("api.server.session", rotate):
            self.assertEqual(self.ask("/v1/session", method="DELETE")[0], 200)
        self.assertEqual((self.ask()[0], self.ask(token=checked[0])[0]), (401, 200))

    def test_a_damaged_session_is_refused(self):
        file, = self.sessions.iterdir()
        for text in ("", "[]", "{}", "5", '{"expires": null}', '{"expires": "bad"}', '{"expires": "2027-06-01T00:00:00"}', '{"expires": 9e99}'):
            file.write_text(text, encoding="utf-8")
            self.assertEqual(self.ask(), (401, dict(version=1, error="unauthorized")), text)

    def test_a_code_in_the_address_is_refused_and_never_logged(self):
        seen = io.StringIO()
        with redirect_stderr(seen):
            self.assertEqual(self.ask(f"/v1/decision?token={self.token}", None)[0], 401)
            self.assertEqual(self.ask(f"/v1/decision?token={self.token}")[0], 400)
        self.assertNotIn(self.token, seen.getvalue())

    def test_wrong_requests(self):
        for path in ("/v1/simulation?strategy=foo", "/v1/simulation?strategy=base&strategy=base", "/v1/widget?area=../x", "/v1/decision?day=2020-01-01"):
            self.assertEqual(self.ask(path), (400, dict(version=1, error="bad_request")))
        self.assertEqual(self.ask("/v1/../data/paper.sqlite3")[0], 404)

    def test_an_internal_fault_tells_nothing(self):
        with patch.object(self.server.source, "day", side_effect=RuntimeError("secret path")), redirect_stderr(io.StringIO()) as seen:
            self.assertEqual(self.ask(), (500, dict(version=1, error="internal")))
        self.assertNotIn("secret", seen.getvalue())


if __name__ == "__main__":
    if "--write" in sys.argv:
        case = Case()
        case.setUp()
        FIXTURES.mkdir(exist_ok=True)
        for name, value in examples(case).items():
            (FIXTURES / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        case.doCleanups()
    else:
        unittest.main()
