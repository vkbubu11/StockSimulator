"""Which comes first: the target or a 20% fall? (docs/metrics.md, sections 3-5)

Incomplete paths: a case whose window is not over yet is censored at its last observed session; it counts as at risk until then.
A case whose window ended without an event stays event-free to the horizon. A delisting before any event counts as a loss (cautious).
A session without prices is no touch and does not stop the clock. A price error censors the case, a missing entry never enters the risk set."""
import numpy as np
import pandas as pd

NONE, TARGET, LOSS, AMBIGUOUS = range(4)
NAMES = {TARGET: "target", LOSS: "loss", AMBIGUOUS: "ambiguous"}


def first_passage(high, low, target, loss, open_=None):
    """Rows are paths, columns sessions from the entry day; target and loss are price levels (scalar or one per path).
    Returns (event, session of the event, session of the target whatever came before); sessions count from 1, 0 = never.
    Both levels on one session: the open decides if it is already beyond one of them, otherwise AMBIGUOUS."""
    high, low = np.atleast_2d(high), np.atleast_2d(low)
    target, loss = np.reshape(target, (-1, 1)), np.reshape(loss, (-1, 1))
    up, down = high >= target, low <= loss
    n = high.shape[1]
    tu, td = np.where(up.any(1), up.argmax(1), n), np.where(down.any(1), down.argmax(1), n)
    event = np.select([(tu == n) & (td == n), tu < td, td < tu], [NONE, TARGET, LOSS], AMBIGUOUS)
    if open_ is not None and (event == AMBIGUOUS).any():
        i = np.flatnonzero(event == AMBIGUOUS)
        o = np.atleast_2d(open_)[i, tu[i]]
        t, s = np.broadcast_to(target, (len(high), 1))[i, 0], np.broadcast_to(loss, (len(high), 1))[i, 0]
        event[i] = np.select([o >= t, o <= s], [TARGET, LOSS], AMBIGUOUS)
    return event, np.where(event == NONE, 0, np.minimum(tu, td) + 1), np.where(tu == n, 0, tu + 1)


def observe(prices, sessions, target_multiple, loss=.2):
    """One case from its Open, High, Low, Close rows on consecutive exchange sessions; row 0 is the decision day, NaN = no prices.
    Returns (event, time, target_time, observed). A close more than ten times the last known one is a data error: the case is
    observed only until the session before it, and an earlier event is kept. observed = 0 without a price on the entry day."""
    p = np.asarray(prices, float)[:sessions + 1]
    if len(p) < 2 or not p[1, 0] > 0:
        return NONE, 0, 0, 0
    known = pd.Series(p[:, 3]).ffill().to_numpy()
    broken = np.flatnonzero(p[1:, 3] > 10 * known[:-1])
    w = p[1:broken[0] + 1] if len(broken) else p[1:]
    if not len(w):
        return NONE, 0, 0, 0
    event, time, hit = (int(v[0]) for v in first_passage(w[:, 1], w[:, 2], w[0, 0] * target_multiple, w[0, 0] * (1 - loss) * (1 + 1e-12), w[:, 0]))
    return event, time if event != NONE else len(w), hit, len(w)


def cumulative_incidence(time, event, horizon):
    """Aalen-Johansen estimate by session 0..horizon. Columns target, loss, ambiguous and none add up to 1 on every row.
    event NONE means censored after `time` sessions; pass time >= horizon when the whole window was observed."""
    time, event = np.asarray(time, int), np.asarray(event, int)
    if len(time) == 0 or (time < 0).any() or ((event != NONE) & (time < 1)).any():
        raise ValueError("Expected at least one case with a valid time")
    t = np.minimum(time, horizon + 1)
    leaving = np.bincount(t, minlength=horizon + 2)
    at_risk = len(t) - np.r_[0, np.cumsum(leaving)][:horizon + 2]  # before session s
    out, alive = np.zeros((horizon + 1, 4)), 1.
    out[0, 3] = 1
    d = {k: np.bincount(t[event == k], minlength=horizon + 2) for k in NAMES}
    for s in range(1, horizon + 1):
        step = np.array([d[k][s] for k in NAMES], float) / at_risk[s] if at_risk[s] else np.zeros(3)
        out[s, :3] = out[s - 1, :3] + alive * step
        alive *= 1 - step.sum()
        out[s, 3] = alive
    return pd.DataFrame(out, columns=[*NAMES.values(), "none"])
