import unittest

from validation.plan44 import FROZEN_ID, assess, calendar, coverage


class Plan44(unittest.TestCase):
    def setUp(self):
        self.log = [dict(day=str(day.date()), kind="decision", action="skip",
                         model_id=FROZEN_ID, holdout=True) for day in calendar()[0]]
        self.end = "2030-07-04"

    def test_empty_account_and_missing_days(self):
        self.assertFalse(assess(self.log, self.end)["minimum_trades_met"])
        for change in (dict(kind="attempt"), dict(model_id="other"), dict(holdout=False)):
            with self.assertRaises(ValueError):
                assess([self.log[0] | change, *self.log[1:]], self.end)

    def test_followup_and_duplicates(self):
        self.log[-1].update(action="buy", ticker="A")
        with self.assertRaises(ValueError):
            assess(self.log, self.end)
        self.log.append(dict(self.log[-1], kind="result", recorded_day="2030-07-03", status="unknown"))
        result = assess(self.log, self.end)
        self.assertEqual((result["purchases"], result["unknown"]), (1, 1))
        self.assertFalse(result["minimum_trades_met"])
        with self.assertRaises(ValueError):
            assess(self.log + self.log[-1:], self.end)
        with self.assertRaises(ValueError):
            assess(self.log, "2030-07-03")

    def test_overlapping_trades(self):
        for d in self.log[:2]:
            d.update(action="buy", ticker="A")
            self.log.append(dict(d, kind="result", recorded_day="2027-01-20",
                                 exit_day="2027-01-19", status="target"))
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            assess(self.log, self.end)

    def test_daily_gaps_and_retries(self):
        first, second, third, fourth = self.log[:4]
        events = [first | dict(kind="attempt"), first | dict(action="buy", ticker="A"),
                  second | dict(kind="attempt"), fourth | dict(reason="late"), self.log[4]]
        self.assertEqual(coverage(iter(events), "2027-01-07"),
                         dict(expected=4, finalized=2, missing=["2027-01-06"],
                              attempt_only=["2027-01-05"], late=["2027-01-07"]))

    def test_calendar_limits(self):
        self.assertEqual(coverage(self.log, "2027-01-03")["expected"], 0)
        self.assertEqual(coverage(self.log, "2027-01-10")["expected"], 5)
        self.assertEqual(coverage(self.log, self.end)["finalized"], 755)

    def test_daily_invalid_decisions(self):
        first = self.log[0]
        for change in ({}, dict(action="other"), dict(holdout="false"),
                       dict(model_id="other"), dict(day="2027-01-09")):
            with self.assertRaises(ValueError):
                coverage([first, first | change], "2027-01-10")

    def test_losses_and_unknown_bounds(self):
        self.assertIsNone(assess(self.log, self.end)["losses"]["negative_rate_min"])
        for i, (status, net, drop, end) in enumerate([
            ("target", .10, .8 - 1, "2027-01-05"),
            ("expired", -.07, -.19, "2028-07-10"),
            ("unknown", None, None, "2029-07-10"),
        ]):
            d = self.log[i * 252]
            d.update(action="buy", ticker="A")
            self.log.append(dict(d, kind="result", recorded_day=end, status=status,
                                 exit_day=end if net is not None else None, net=net, held_drop=drop))
        self.assertEqual(assess(self.log, self.end)["losses"],
                         dict(known=2, negative=1, worst_net=-.07, negative_rate_min=1/3,
                              negative_rate_max=2/3, logged_drop20=1))

    def test_invalid_logged_risk(self):
        d = self.log[0]
        d.update(action="buy", ticker="A")
        r = dict(d, kind="result", status="target", recorded_day="2027-01-05",
                 exit_day="2027-01-05", net=.10, held_drop=0.)
        for change in (dict(net=.09), dict(net=True), dict(net=float("nan")),
                       dict(held_drop=None), dict(held_drop=.1), dict(status="unknown")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assess(self.log + [r | change], self.end)
