"""Which decision days may be evaluated (docs/metrics.md, section 5)."""


def complete_sessions(closes):
    """Days on which at least half as many stocks have a close as on the median day; drops a partly downloaded last day.
    closes: one column per stock, without indices such as ^VIX."""
    n = closes.notna().sum(axis=1)
    return closes.index[n >= n.median() / 2]


def last_mature_day(sessions, window=126):
    """Last decision day with a whole window after it: entry is the next session, which is day 1 of the window."""
    return sessions[-1 - window]
