"""Company events from SEC filings and news, known only from the close they could have been read at (#40).

A filing accepted at or after the close (16:00 New York time, 13:00 on the early-close days), or on a day without a session, is known from the next session's close.
An amendment (form ending in /A) is a later correction: it never changes the original event and is not an event itself.
The same filing (accession number) counts once per company. A news day without a time is known from the next session.
"""
import numpy as np
import pandas as pd

CLOSE = 16


def early_close(day):
    """NYSE closes at 13:00 on the day after Thanksgiving, on 24 December and on 3 July (shortcut: by rule, not from a calendar of the exchange;
    an extra early close would make a 13:00-16:00 filing count one session too early)."""
    day = pd.DatetimeIndex(day)
    thanksgiving_friday = (day.month == 11) & (day.day_of_week == 4) & (day.day >= 23) & (day.day <= 29)
    return thanksgiving_friday | ((day.month == 12) & (day.day == 24)) | ((day.month == 7) & (day.day == 3))
EVENTS = {  # name: (rule on form and 8-K items, look-back in sessions)
    "earnings_recent": (lambda f, i: (f == "8-K") & i.str.contains(r"\b2\.02\b"), 5),
    "filings_21": (lambda f, i: f == "8-K", 21),
    "offering_63": (lambda f, i: f.str.match(r"^(424B[1-5]|S-1|S-3)$"), 63),
    "officer_change_63": (lambda f, i: (f == "8-K") & i.str.contains(r"\b5\.02\b"), 63),
    "delisting_notice_126": (lambda f, i: (f == "8-K") & i.str.contains(r"\b3\.01\b"), 126),
    "non_reliance_252": (lambda f, i: (f == "8-K") & i.str.contains(r"\b4\.02\b"), 252),
}
INPUTS = [*EVENTS, "days_since_earnings", "earnings_ahead", "news_5", "sentiment_5"]


def known_session(accepted, filed, sessions):
    """Index of the first session at whose close the filing was public."""
    accepted, filed = pd.to_datetime(accepted), pd.to_datetime(filed)
    day = accepted.dt.normalize().fillna(filed)
    late = accepted.isna() | (accepted.dt.hour >= np.where(early_close(day), 13, CLOSE))
    i = sessions.searchsorted(day)  # first session on or after the day
    on_session = (i < len(sessions)) & (sessions[np.minimum(i, len(sessions) - 1)] == day)
    return np.where(on_session & ~late, i, i + on_session.astype(int))


def clean(filings):
    f = filings[~filings["form"].str.endswith("/A")]
    return f.drop_duplicates(["ticker", "accessionNumber"])


def features(cases, filings, news, sessions):
    """One row per case (day, ticker) with the event inputs known at its decision close."""
    f = clean(filings).assign(k=lambda x: known_session(x["accepted"], x["filed"], sessions))
    items = f["items"].fillna("")
    pos = sessions.get_indexer(cases["day"])
    if (pos < 0).any():
        raise ValueError("Decision day is not a session")
    out = pd.DataFrame(index=cases.index, columns=INPUTS, dtype=float)
    earn = f[EVENTS["earnings_recent"][0](f["form"], items)]
    if news.duplicated(["date", "ticker"]).any():
        raise ValueError("News must have one row per ticker and day")
    news = news.assign(k=sessions.searchsorted(pd.to_datetime(news["date"]), side="right"))  # the session after the news day
    for ticker, g in cases.groupby("ticker"):
        p = pos[cases.index.get_indexer(g.index)]
        mine, i_mine = f[f["ticker"] == ticker], items[f["ticker"] == ticker]
        for name, (rule, back) in EVENTS.items():
            k = np.sort(mine.loc[rule(mine["form"], i_mine), "k"].to_numpy())
            out.loc[g.index, name] = np.searchsorted(k, p, "right") - np.searchsorted(k, p - back, "right")
        k = np.sort(earn.loc[earn["ticker"] == ticker, "k"].to_numpy())
        j = np.searchsorted(k, p, "right") - 1
        since = np.where(j >= 0, p - k[np.maximum(j, 0)], np.nan) if len(k) else np.full(len(p), np.nan)
        out.loc[g.index, "days_since_earnings"] = since
        out.loc[g.index, "earnings_ahead"] = ((since >= 63 - 21) & (since <= 63 + 10)).astype(float)  # the next report is due within about a month
        n = news[news["ticker"] == ticker]
        if len(n):
            k, cnt, s = n["k"].to_numpy(), n["n"].to_numpy(float), n["sent_sum"].to_numpy(float)
            order = np.argsort(k)
            k, c1, s1 = k[order], np.r_[0, np.cumsum(cnt[order])], np.r_[0, np.cumsum(s[order])]
            hi, lo = np.searchsorted(k, p, "right"), np.searchsorted(k, p - 5, "right")
            total = c1[hi] - c1[lo]
            out.loc[g.index, "news_5"] = total
            out.loc[g.index, "sentiment_5"] = np.where(total > 0, (s1[hi] - s1[lo]) / np.maximum(total, 1), np.nan)
    return out
