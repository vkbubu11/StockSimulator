"""Daily first pick, using only completed historical windows."""
import pandas as pd

from strategy.execution import evaluate_trade
from strategy.selection import select_snapshot, three_year_return
from validation.metrics import failure_summary
from validation.splits import HOLDOUT_START, complete_sessions


def last_close(now, session):
    local = now.tz_convert("America/New_York")
    day = local.normalize().tz_localize(None)
    return session.rollback(day) if local.hour >= 16 else day - session


def sample(history, scores, spacs, cfg):
    raw, rv, dv, factor = history
    if cfg.ranking != "fund_then_ticker" or spacs is None:
        return None
    close = raw["Close"].loc[raw.index < HOLDOUT_START]
    stocks = close.columns.difference(["SPY", "^VIX"])
    days = complete_sessions(close[stocks])
    close = close.loc[days]
    rows, unknown = [], 0
    for i, day in enumerate(days[:-cfg.horizon]):
        vix = close.at[day, "^VIX"]
        if pd.isna(vix) or vix < cfg.min_vix:
            continue
        names = stocks[rv.loc[day, stocks].ge(cfg.min_volatility).fillna(False)]
        if names.empty:
            continue
        recent = scores[(scores.date <= day) & (scores.date > day - pd.Timedelta(days=40))]
        funds = recent.sort_values("date").drop_duplicates("ticker", keep="last").set_index("ticker").reindex(names)
        frame = pd.DataFrame(dict(ticker=names, fund=funds["rank"], mc=funds.mc,
                                  price=close.loc[day, names] * factor.loc[day, names],
                                  dv20=dv.loc[day, names], rv63=rv.loc[day, names],
                                  ret3y=three_year_return(close.iloc[:i+1].loc[:, names])))
        picks, _ = select_snapshot(frame, vix, spacs, cfg)
        if picks.empty:
            continue
        ticker = picks.ticker.iloc[0]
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
                         net=trade["net"], drop=trade["held_drop"]))
    if not rows:
        return {"cases": 0, "unknown": unknown}
    cases = pd.DataFrame(rows)
    return failure_summary(cases) | dict(unknown=unknown, net=cases.net.mean(), drop=cases["drop"].min(),
                                         start=cases.day.min().date(), end=cases.day.max().date())
