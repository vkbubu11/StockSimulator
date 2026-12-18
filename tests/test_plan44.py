import unittest

from validation.plan44 import FROZEN_ID, assess, calendar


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
