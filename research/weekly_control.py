"""#79. Compare one #78 rule at a time on pre-holdout exchange sessions.

Pass eligible daily feature rows from entry_cases, explicit coverage (including
empty days), adjusted OHLC frames and an exchange calendar through expiry.
No parameter selection on the evaluation period. The report is exploratory.
"""
from statistics import median

import pandas as pd

from portfolio.engine import simulate
from strategy.config import StrategyConfig
from strategy.execution import evaluate_trade, fee
from strategy.long_entries import score
from strategy.weekly import WeeklySelector
from validation.splits import HOLDOUT_START
from validation.weekly import compare, measure


def weekly_control(cases, rule, floor, coverage, prices, calendar, end):
    end = pd.Timestamp(end)
    days = pd.DatetimeIndex(sorted(coverage))
    calendar = pd.DatetimeIndex(calendar)
    if days.empty or days[-1] > end or end >= HOLDOUT_START or end not in calendar:
        raise ValueError("Invalid research period")
    if not days.equals(calendar[(calendar >= days[0]) & (calendar <= days[-1])]):
        raise ValueError("Supply coverage for every exchange session")
    data = cases[cases.day.isin(days)].copy()
    data["ticker"] = data.ticker.str.strip().str.upper()
    data["rank_score"] = score(data, rule)
    candidates = {day: list(zip(g.ticker, g.rank_score))
                  for day, g in data.dropna(subset=["rank_score"]).groupby("day")}
    # Give both arms enough slots even for an uncapped fixed-threshold scan.
    slots = max(100, data.ticker.nunique())
    cfg = StrategyConfig(target_basis="gross", top_n=slots, max_positions=slots)
    cash = slots * (cfg.amount + fee(cfg.amount, cfg))
    bars = {t: prices[t].loc[:end, ["Open", "High", "Low", "Close"]].dropna()
            for t in data.ticker.unique() if t in prices}

    def run(adaptive):
        selector = WeeklySelector(floor, adaptive=adaptive)
        held, picks, rows, history, levels = {}, {}, [], [], {}
        week, best, complete = None, {}, True
        for day in days:
            current = day.to_period("W-SUN")
            if current != week:
                if week is not None and complete and len(best) >= 3:
                    history.append(sorted(best.values(), reverse=True)[2])
                # Only the third slot can become stricter. Never relax the floor.
                selector.premium = max(0., median(history[-8:]) - floor) if adaptive and history else 0.
                levels[str(current)] = floor + selector.premium
                week, best, complete = current, {}, True
            scan = candidates.get(day, []) if coverage[day] else None
            complete &= scan is not None
            held = {t: exit_day for t, exit_day in held.items() if exit_day > day}
            for ticker, value in scan or []:
                if ticker not in held and value >= floor:
                    best[ticker] = max(value, best.get(ticker, value))
            picks[day] = selector.close(day, scan, held)
            for ticker in picks[day]:
                frame = bars.get(ticker)
                events = () if frame is None else frame.loc[day:].itertuples(name=None)
                trade = evaluate_trade(events, day, calendar, end, cfg)
                status = {"target": "target", "expired": "miss", "open": "pending",
                          "pending_entry": "pending", "missing_entry": "unfilled"}.get(trade["raw"], "unknown")
                gross = None
                if trade["exit_day"] is not None:
                    gross = trade["exit_price"] / trade["entry_price"] - 1
                if status != "unfilled":
                    held[ticker] = trade["exit_day"] or end + pd.Timedelta(days=1)
                rows.append((day, ticker, status, gross, trade["net"]))
        book = simulate(picks, bars, calendar, end, cash, cfg)
        if any(book["rejected"].reason != "missing_entry"):
            raise ValueError("Portfolio did not execute the selected trades")
        metrics = measure(rows, coverage, [cash, *book["daily"].equity])
        return dict(metrics=metrics, empty_weeks=selector.empty_weeks(),
                    third_threshold=levels, log=selector.days)

    fixed, adaptive = run(False), run(True)
    gate = compare(fixed["metrics"], adaptive["metrics"], held_out=False, same_universe=True)
    return dict(fixed=fixed, adaptive=adaptive, comparison=gate)
