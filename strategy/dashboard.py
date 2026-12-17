"""Daily first pick, using only completed historical windows."""
import pandas as pd

from dataclasses import replace
from selective import cp_upper
from strategy.execution import evaluate_trade
from strategy.selection import select_snapshot
from validation.metrics import failure_summary, one_at_a_time
from validation.splits import HOLDOUT_START, complete_sessions


def last_close(now, session):
    local = now.tz_convert("America/New_York")
    day = local.normalize().tz_localize(None)
    return session.rollback(day) if local.hour >= 16 else day - session


def selection_key(cfg):
    """Execution settings and display length do not affect the first pick."""
    return replace(cfg, amount=2000., target_gain=.1, horizon=1, top_n=1)


def sample(history, scores, spacs, cfg):
    return summarize(history[0], first_picks(history, scores, spacs, selection_key(cfg)), cfg)


def first_picks(history, scores, spacs, cfg):
    raw, rv, dv, factor = history
    if cfg.ranking != "fund_then_ticker" or spacs is None:
        return None
    close = raw["Close"].loc[raw.index < HOLDOUT_START]
    stocks = close.columns.difference(["SPY", "^VIX"])
    days = complete_sessions(close[stocks])
    close = close.loc[days]
    lag = close.shift(756)
    returns = close / lag.where(lag > 0) - 1
    chosen = []
    for i, day in enumerate(days):
        vix = close.at[day, "^VIX"]
        if pd.isna(vix) or vix < cfg.min_vix:
            continue
        # row first, then columns: .loc[day, names] would copy the whole history for every day
        names = stocks[rv.loc[day][stocks].ge(cfg.min_volatility).fillna(False)]
        if names.empty:
            continue
        recent = scores[(scores.date <= day) & (scores.date > day - pd.Timedelta(days=40))]
        funds = recent.sort_values("date").drop_duplicates("ticker", keep="last").set_index("ticker").reindex(names)
        frame = pd.DataFrame(dict(ticker=names, fund=funds["rank"], mc=funds.mc,
                                  price=close.loc[day][names] * factor.loc[day][names],
                                  dv20=dv.loc[day][names], rv63=rv.loc[day][names],
                                  ret3y=returns.loc[day][names]))
        picks, _ = select_snapshot(frame, vix, spacs, cfg)
        if picks.empty:
            continue
        chosen.append((i, picks.ticker.iloc[0]))
    return days, chosen


def summarize(raw, selection, cfg):
    if selection is None:
        return None
    days, chosen = selection
    rows, unknown = [], 0
    for i, ticker in chosen:
        if i + cfg.horizon >= len(days):
            break
        day = days[i]
        window = days[i:i + cfg.horizon + 1]
        bars = raw.loc[window[1:], [(k, ticker) for k in ("Open", "High", "Low", "Close")]]
        if bars.isna().any().any() or (bars <= 0).any().any():
            unknown += 1
            continue
        try:
            trade = evaluate_trade(bars.itertuples(name=None), day, window, window[-1], cfg)
        except ValueError:
            unknown += 1
            continue
        rows.append(dict(day=day, ticker=ticker, failed=trade["raw"] != "target",
                         rank=1, exit_day=trade["exit_day"], net=trade["net"], drop=trade["held_drop"]))
    if not rows:
        return {"cases": 0, "unknown": unknown}
    cases = pd.DataFrame(rows)
    result = failure_summary(cases)
    if not unknown:
        trades = one_at_a_time(cases)
        failed = int(trades.failed.sum())
        result.update(trades=len(trades), failed=failed, lower=1 - cp_upper(failed, len(trades), .95))
    return result | dict(unknown=unknown, net=cases.net.mean(), drop=cases["drop"].min(),
                                         start=cases.day.min().date(), end=cases.day.max().date())
