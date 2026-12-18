"""Financial distress from SEC filings (#32): ratios known from the day after a quarter is first filed, and a bankruptcy in the next six months.

Event: an 8-K reporting item 1.03 (bankruptcy or receivership) after the decision day and at most six calendar months later.
Unknown: no such 8-K, and the company filed no figures in the year after the decision day (acquired, deregistered or failed quietly).
Rows after a company's first bankruptcy filing are left out. Later amendments never change a row: every figure is the first one filed.
"""
import numpy as np
import pandas as pd

from fundamentals import EPOCH, features

HORIZON = pd.DateOffset(months=6)
RATIOS = {"lev": "kötelezettség / eszköz", "neg_equity": "negatív saját tőke", "cash_assets": "készpénz / eszköz", "runway": "készpénz / negyedéves égetés (negyedév)",
          "cop": "működési cash flow / eszköz", "roa_t": "éves ROA", "issue": "részvényhígítás", "log_assets": "eszközök (log)"}


def panel(facts, events, data_end):
    """facts: cik, item, start, end, val, filed (first filing of every figure); events: cik, filed. One row per (cik, decision day)."""
    first = events.groupby("cik")["filed"].min().to_dict()
    filed = {cik: np.sort(g.unique()) for cik, g in facts.groupby("cik")["filed"]}
    parts = []
    for cik, g in facts.groupby("cik"):
        feats, _ = features(g.rename(columns={"cik": "ticker"}), lambda d: 0.)
        if not feats:
            continue
        d = pd.DataFrame(feats)
        assets = d["assets"].where(d["assets"] > 0)
        d = pd.DataFrame({"cik": cik, "day": EPOCH + pd.to_timedelta(d["t"] + 1, unit="D"), "lev": d["lev"], **distress_inputs(d["equity"], d["cash"], d["cfo_t"]),
                          "cash_assets": d["cash"] / assets, "cop": d["cop"], "roa_t": d["roa_t"], "issue": d["issue"], "log_assets": np.log(assets.where(assets > 0))})[["cik", "day", *RATIOS]]
        bankrupt = first.get(cik)
        if bankrupt is not None:
            d = d[d["day"] <= bankrupt]
        d["event"] = (d["day"] < bankrupt) & (bankrupt <= d["day"] + HORIZON) if bankrupt is not None else False
        f, day = filed[cik], d["day"].to_numpy()
        later = np.searchsorted(f, (d["day"] + pd.Timedelta(days=365)).to_numpy(), "right") > np.searchsorted(f, day, "right")  # any filing in (day, day + 1 year]
        d["known"] = d["event"] | later
        d["mature"] = d["day"] + pd.Timedelta(days=365) <= data_end  # the quiet test needs a full year
        parts.append(d)
    return pd.concat(parts, ignore_index=True).astype({"event": bool, "known": bool, "mature": bool})


def distress_inputs(equity, cash, cfo_t):
    """Negative equity, and how many quarters the cash lasts at the yearly operating burn (40 = no burn, missing if cash or cash flow is unknown)."""
    return pd.DataFrame({"neg_equity": (equity < 0).astype(float).where(equity.notna()),
                         "runway": (cash / (-cfo_t / 4)).where(cfo_t < 0, 40.).clip(upper=40.).where(cash.notna() & cfo_t.notna())})


def simple_rule(p):
    """The yardstick: negative equity, or cash for less than two quarters of the current burn."""
    return ((p["neg_equity"] == 1) | (p["runway"] < 2)).astype(float)


def caught(p, alarm):
    """Share of the events with an alarm, and share of the alarms without an event (known outcomes only)."""
    k, a = p["known"].to_numpy(bool), np.asarray(alarm, bool)
    e = p["event"].to_numpy(bool) & k
    return {"events": int(e.sum()), "alarms": int((a & k).sum()), "caught": float((a & e).sum() / max(e.sum(), 1)), "false_alarm": float((a & k & ~e).sum() / max((a & k).sum(), 1))}
