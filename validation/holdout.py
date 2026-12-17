"""The frozen rule and the one-time evaluation on companies never used before (docs/holdout_protocol.md, #12)."""
from dataclasses import replace

import numpy as np
import pandas as pd
from scipy.stats import beta

from strategy.config import StrategyConfig
from strategy.execution import evaluate_trade, trade_dates
from strategy.selection import select_snapshot, three_year_return
from validation.metrics import failure_summary, one_at_a_time, rate_difference
from validation.splits import HOLDOUT_START

FROZEN = StrategyConfig(ranking="fund_then_ticker", top_n=10_000)  # every passing company is a case; the order decides which one is bought
FROZEN_ID = "29253c62bf2a79796e7aecb433f32ed6e33e2124edcb357f074136baad0276d2"
GOAL, MIN_CASES, MIN_EPISODES = .9, 30, 5
PRICES = ["Open", "High", "Low", "Close"]


def candidates(prices, scores, vix, calendar, spacs=(), only=None, start="2013-01-01"):
    """Every company passing the original filter on every signal day whose window is over; `filter` = also passes the 3-year rule.
    prices: adjusted Open, High, Low, Close, Volume and the actually traded `Traded` close, (field, ticker) columns on `calendar`.
    scores: monthly ticker, date, rank, mc. only: restrict the cases (not the ranking) to these tickers."""
    c, names = prices["Close"], list(prices["Close"].columns)
    vol = np.log(c).diff().rolling(63, min_periods=60).std() * np.sqrt(252)
    turnover = (c * prices["Volume"]).rolling(20, min_periods=18).median()
    full = calendar.union(pd.bdate_range(calendar[-1] + pd.Timedelta(days=1), periods=200))
    loose, scores, rows, days = replace(FROZEN, require_not_above_3y=False), scores.sort_values("date"), [], []
    for day in calendar[calendar >= start]:
        if not vix.get(day, 0) >= FROZEN.min_vix:
            continue
        last = trade_dates(day, full, FROZEN)[1]
        if last > calendar[-1] or last >= HOLDOUT_START:
            continue
        days.append(day)
        s = scores[(scores["date"] <= day) & (scores["date"] > day - pd.Timedelta(days=40))].groupby("ticker").last().reindex(names)
        t = pd.DataFrame({"ticker": names, "price": prices["Traded"].loc[day].to_numpy(), "rv63": vol.loc[day].to_numpy(), "dv20": turnover.loc[day].to_numpy(),
                          "ret3y": three_year_return(c.loc[:day]).to_numpy(), "fund": s["rank"].to_numpy(), "mc": s["mc"].to_numpy()})
        picked = select_snapshot(t, vix[day], set(spacs), loose)[0]
        rows.append(picked[["ticker", "fund", "ret3y"]].assign(day=day, filter=picked["ret3y"] <= 0))
    out = pd.concat(rows, ignore_index=True).rename(columns={"fund": "rank"}) if rows else pd.DataFrame(columns=["ticker", "rank", "ret3y", "day", "filter"])
    return (out if only is None else out[out["ticker"].isin(only)].reset_index(drop=True)), pd.DatetimeIndex(days)


def outcomes(cases, prices, calendar, cfg=FROZEN, delay=0):
    """Outcome of every case under cfg; delay = buy this many sessions later than the rule says.
    An unknown outcome (no price on the entry day, or a price error before the exit) keeps the money tied up until the deadline."""
    full = calendar.union(pd.bdate_range(calendar[-1] + pd.Timedelta(days=1), periods=200))
    rows = []
    for ticker, g in cases.groupby("ticker"):
        x = prices.xs(ticker, axis=1, level=1)[PRICES].astype(float).dropna()
        bars, jump = list(zip(x.index, *(x[f] for f in PRICES))), x.index[x["Close"] > 10 * x["Close"].shift()]
        for r in g.itertuples():
            day = full[full.get_loc(r.day) + delay]
            k = x.index.searchsorted(day, side="right")
            t = evaluate_trade(bars[k:k + 140], day, full, calendar[-1], cfg)
            end = t["exit_day"] if t["exit_day"] is not None else t["deadline"]
            broken = bool(((jump > day) & (jump <= end)).any())
            known = t["mature"] and t["raw"] != "missing_entry" and not broken
            rows.append((r.Index, known, t["raw"] != "target", *t["first"], t["net"] if known else np.nan, t["held_drop"] if known else np.nan, end if known else t["deadline"]))
    o = pd.DataFrame(rows, columns=["i", "known", "failed", "first10", "first15", "first20", "net", "held_drop", "exit_day"]).set_index("i")
    return cases.join(o)


def lower_bound(successes, n, confidence=.95):
    """One-sided Clopper-Pearson lower bound of a success rate."""
    return 0. if successes <= 0 else float(beta.ppf(1 - confidence, successes, n - successes + 1))


def worst_case(cases):
    """Unknown outcomes against us: a failure for the frozen rule, a success for the rest."""
    known, mine = cases["known"].astype(bool), cases["filter"].astype(bool)
    return cases.assign(filter=mine, failed=np.where(known, cases["failed"].astype(bool), mine))


def verdict(cases):
    """The primary answers of the protocol: True, False, or None when there is too little data. Every candidate takes part in the order of
    purchases; unknown outcomes count as in worst_case(). goal_met assumes that consecutive trades are independent; goal_by_episode does not."""
    full = worst_case(cases)
    mine = full[full["filter"]]
    if mine.empty:
        return {"cases": 0, "filter_works": None, "goal_met": None, "goal_by_episode": None}
    s, trades = failure_summary(mine), one_at_a_time(mine)
    wins = int((~trades["failed"]).sum())
    out = {"cases": len(mine), "unknown": int((~cases["known"].astype(bool))[full["filter"]].sum()), "companies": s["companies"], "episodes": s["episodes"],
           "hit": 1 - s["rate"], "hit_ci": [1 - s["ci"][1], 1 - s["ci"][0]], "failed_episodes": s["failed_episodes"], "episode_failure_upper": s["upper_episode"],
           "trades": len(trades), "trades_failed": len(trades) - wins, "trade_lower": lower_bound(wins, len(trades)),
           "difference": None, "filter_works": None, "goal_met": None, "goal_by_episode": None}
    if (~full["filter"]).any():
        out["difference"] = rate_difference(full, full["filter"])
    if len(mine) >= MIN_CASES and s["episodes"] >= MIN_EPISODES:
        out["filter_works"] = None if out["difference"] is None else bool(out["difference"][1][1] < 0)
        out["goal_met"] = bool(out["hit_ci"][0] > GOAL and out["trade_lower"] >= GOAL)
        out["goal_by_episode"] = bool(s["upper_episode"] <= 1 - GOAL)
    return out


def missing_bankruptcies(cases, goal=GOAL):
    """Share of unseen, total-loss cases that would pull the hit rate down to `goal`, and the average net result down to zero."""
    hit, net = 1 - cases["failed"].mean(), cases["net"].mean()
    share = lambda value, floor, worst: max(0., (value - floor) / (value - worst))
    return float(share(hit, goal, 0.)), float(share(net, 0., -1.))
