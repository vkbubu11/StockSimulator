import json
from pathlib import Path
import unittest

import numpy as np

from risk.competing import AMBIGUOUS, LOSS, NONE, TARGET, cumulative_incidence, first_passage, observe
from strategy.config import StrategyConfig
from strategy.execution import target_multiple


class FirstPassage(unittest.TestCase):
    def test_shared_examples(self):
        """The same answers as docs/metrics.md for the 20% level; delisting and open cases have no event of their own."""
        cfg, code = StrategyConfig(), {"target_first": TARGET, "loss_first": LOSS, "ambiguous": AMBIGUOUS, "neither": NONE}
        for e in json.loads((Path(__file__).parent / "fixtures" / "metrics_examples.json").read_text(encoding="utf-8")):
            b = np.array([x[1:] for x in e["bars"] if x[0] <= e["last_day"]], float)
            fill = b[0, 0] * target_multiple(cfg) * (1 + cfg.fill_tolerance)
            event, _, hit = first_passage(b[:, 1], b[:, 2], fill, b[0, 0] * .8 + 1e-9, b[:, 0])
            with self.subTest(e["name"]):
                self.assertEqual(event[0], code[e["expected"]["first"][2]])
                self.assertEqual(hit[0] > 0, e["expected"]["raw"] == "target")

    def test_times_and_missing_sessions(self):
        high = [[1, np.nan, 1.2], [1, 1, 1], [1, 1.2, 1]]
        low = [[1, np.nan, 1], [1, 1, .7], [.7, 1, 1]]
        event, time, hit = first_passage(high, low, 1.1, .8)
        self.assertEqual(event.tolist(), [TARGET, LOSS, LOSS])
        self.assertEqual(time.tolist(), [3, 3, 1])
        self.assertEqual(hit.tolist(), [3, 0, 2])  # the last one still reaches the target after the fall


class Observation(unittest.TestCase):
    """Rows: decision day, entry day, ...; the window is ten sessions long but only these are known yet (an immature case)."""
    flat = [100., 101, 99, 100]

    def test_missing_entry_is_never_at_risk(self):
        self.assertEqual(observe([self.flat, [np.nan] * 4, [100, 130, 99, 120]], 10, 1.1), (NONE, 0, 0, 0))
        self.assertEqual(observe([self.flat], 10, 1.1), (NONE, 0, 0, 0))

    def test_price_error_censors_before_it(self):
        jump = [1500., 1600, 1400, 1500]
        self.assertEqual(observe([self.flat] * 3 + [jump], 10, 1.1), (NONE, 2, 0, 2))
        self.assertEqual(observe([self.flat] * 3 + [[np.nan] * 4, jump], 10, 1.1), (NONE, 3, 0, 3))  # also across a gap
        self.assertEqual(observe([self.flat, jump], 10, 1.1), (NONE, 0, 0, 0))

    def test_earlier_event_is_kept(self):
        jump, hit, fall = [1500., 1600, 1400, 1500], [100., 112, 99, 111], [100., 101, 75, 80]
        self.assertEqual(observe([self.flat, self.flat, hit, jump], 10, 1.1), (TARGET, 2, 2, 2))
        self.assertEqual(observe([self.flat, self.flat, fall, jump], 10, 1.1), (LOSS, 2, 0, 2))  # the jump is no target hit either


class Incidence(unittest.TestCase):
    def test_without_censoring_it_is_the_plain_share(self):
        c = cumulative_incidence([1, 2, 2, 5, 10], [TARGET, LOSS, TARGET, AMBIGUOUS, NONE], 10)
        self.assertEqual(c.iloc[-1].round(12).tolist(), [.4, .2, .2, .2])
        self.assertEqual(c.iloc[1].round(12).tolist(), [.2, 0, 0, .8])

    def test_censored_case_counts_only_while_observed(self):
        # one of two is censored after session 1, then the other hits: the hit counts for everybody still at risk
        c = cumulative_incidence([1, 2], [NONE, TARGET], 3)
        self.assertEqual(c["target"].tolist(), [0, 0, 1, 1])
        # dropping the open case or calling it a failure would both be wrong here
        c = cumulative_incidence([1, 1, 2, 3], [TARGET, NONE, LOSS, NONE], 3)
        self.assertAlmostEqual(c["target"].iloc[-1], .25)
        self.assertAlmostEqual(c["loss"].iloc[-1], .375)

    def test_always_consistent(self):
        r = np.random.default_rng(0)
        for _ in range(50):
            n = r.integers(1, 60)
            c = cumulative_incidence(r.integers(1, 40, n), r.integers(0, 4, n), 30)
            np.testing.assert_allclose(c.sum(axis=1), 1)
            self.assertTrue(((c >= -1e-12) & (c <= 1 + 1e-12)).all().all())
            self.assertTrue((c[["target", "loss", "ambiguous"]].diff().dropna() >= -1e-12).all().all())

    def test_bad_input(self):
        for t, e in (([], []), ([0], [TARGET]), ([-1], [NONE])):
            with self.assertRaises(ValueError):
                cumulative_incidence(t, e, 5)


if __name__ == "__main__":
    unittest.main()
