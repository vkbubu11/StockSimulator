import sqlite3
from contextlib import closing
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import pandas as pd

from validation.monitor import MIN_TRADES, REFERENCE, alerts, monthly

DAYS = pd.bdate_range("2027-01-04", periods=400)


def log(trades=(), free=(), holdout=True):
    """trades: (day index, exit index, status); free: (day index, reason) on signal days without a position."""
    e = []
    for i, x, status in trades:
        e += [dict(kind="decision", day=str(DAYS[i].date()), action="buy", reason="first_ranked", vix=30., holdout=holdout)]
        if status:
            e += [dict(kind="result", day=str(DAYS[i].date()), recorded_day=str(DAYS[x].date()), exit_day=str(DAYS[x].date()) if status != "unknown" else None,
                       status=status, net=.1 if status == "target" else (-.2 if status == "expired" else None), holdout=holdout)]
    for i, reason in free:
        kind = "attempt" if reason == "stale_scan" else "decision"
        e += [dict(kind=kind, day=str(DAYS[i].date()), action="skip", reason=reason, vix=30., holdout=holdout)]
    return e


class Monitor(unittest.TestCase):
    def test_too_little_data(self):
        a = alerts(log([(0, 5, "target"), (10, 15, "expired"), (20, None, None)]))
        self.assertEqual((a["status"], a["closed"], a["failed"], a["open"]), ("too_little_data", 2, 1, 1))
        self.assertEqual(a["alerts"], [])

    def test_calibration_gets_worse(self):
        good = [(i * 10, i * 10 + 3, "target") for i in range(12)]
        self.assertEqual(alerts(log(good))["status"], "ok")
        bad = good[:6] + [(i * 10, i * 10 + 3, "expired") for i in range(6, 12)]
        a = alerts(log(bad))
        self.assertEqual(a["status"], "alert")
        self.assertTrue(a["alerts"][0].startswith("worse_than_history: 6 / 12"))
        self.assertTrue(alerts(log(good[:4] + [(40, 44, "unknown")] * 2))["p_worse"] > .05)  # 2 of 6 is not yet proof
        self.assertTrue(alerts(log([(i * 10, i * 10 + 3, "unknown") for i in range(4)]))["alerts"])  # unknown counts against

    def test_missed_recommendations(self):
        runs = [(i, "first_ranked") for i in range(0, 8)] + [(8, "late"), (9, "stale_scan"), (10, "late")]
        a = alerts(log(free=runs))
        self.assertEqual((a["free_signal_days"], a["missed"]), (11, 3))
        self.assertTrue(any(x.startswith("missed_recommendations") for x in a["alerts"]))
        self.assertFalse(alerts(log(free=runs[:9]))["alerts"])
        rare = alerts(log(free=[(i, "no_candidate") for i in range(14)] + [(20, "first_ranked")]))
        self.assertTrue(any(x.startswith("few_candidates: 1 / 15") for x in rare["alerts"]))
        self.assertGreater(REFERENCE["candidate_days"], .5)

    def test_months_split_open_and_closed(self):
        m = monthly(log([(0, 30, "target"), (40, None, None)], free=[(41, "holding"), (42, "stale_scan")])).set_index("month")
        self.assertEqual(m.loc["2027-01", ["buys", "closed", "open"]].tolist(), [1, 0, 1])  # bought in January, closed in February
        self.assertEqual(m.loc["2027-02", ["closed", "target", "open"]].tolist(), [1, 1, 0])
        self.assertEqual(m.loc["2027-03", ["buys", "holding", "attempt_only", "open"]].tolist(), [1, 1, 1, 1])

    def test_only_independent_days_count(self):
        early = log([(0, 3, "expired")] * 3, holdout=False)
        self.assertEqual(alerts(early)["closed"], 0)
        self.assertEqual(alerts(early, holdout_only=False)["closed"], 3)
        self.assertTrue(monthly(early).empty)

    def test_never_writes_the_log(self):
        from paper.runner import encode
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "paper.sqlite3"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE events (day TEXT, kind TEXT, payload TEXT NOT NULL, created TEXT, PRIMARY KEY(day, kind))")
                db.executemany("INSERT INTO events(day,kind,payload) VALUES (?,?,?)", [(e["day"], e["kind"], encode(e)) for e in log([(0, 5, "target")])])
            before = path.read_bytes()
            from validation import monitor
            with unittest.mock.patch("builtins.print"):
                monitor.main(path)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(MIN_TRADES, 10)


if __name__ == "__main__":
    unittest.main()
