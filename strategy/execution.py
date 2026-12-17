"""One next-open trade. Supply the exchange calendar through the deadline."""
from math import isclose, isfinite
import pandas as pd

from .config import StrategyConfig


def fee(value, cfg):
    return max(value * cfg.fee_rate, cfg.minimum_fee)


def net_return(gross, cfg):
    proceeds = cfg.amount * (1 + gross)
    paid = cfg.amount + fee(cfg.amount, cfg)
    return (proceeds - fee(proceeds, cfg) - paid) / paid


def target_multiple(cfg):
    if cfg.target_basis == "gross":
        return 1 + cfg.target_gain
    required = (cfg.amount + fee(cfg.amount, cfg)) * (1 + cfg.target_gain)
    return max(required + cfg.minimum_fee, required / (1 - cfg.fee_rate)) / cfg.amount


def trade_dates(signal, calendar, cfg):
    days = pd.DatetimeIndex(calendar)
    if days.hasnans or not days.is_unique or not days.is_monotonic_increasing:
        raise ValueError("Invalid exchange calendar")
    i = days.get_loc(pd.Timestamp(signal)) + 1
    if i >= len(days):
        raise ValueError("Missing entry session")
    entry = days[i]
    if cfg.horizon_unit == "trading_days":
        end = i + cfg.horizon - 1
        if end >= len(days):
            raise ValueError("Incomplete exchange calendar")
        return entry, days[end]
    limit = entry + pd.DateOffset(months=cfg.horizon)
    if days[-1] < limit:
        raise ValueError("Extend exchange calendar through the calendar deadline")
    return entry, days[days.searchsorted(limit, side="right") - 1]


def evaluate_trade(bars, signal, calendar, market_end, cfg=StrategyConfig()):
    """bars are sorted (date, open, high, low, close) rows. Omit missing sessions.

    drop is a conservative full-day bound. held_drop excludes lows known to
    follow an opening fill. Unpriced delistings carry no invented proceeds.
    """
    entry, last = trade_dates(signal, calendar, cfg)
    end = pd.Timestamp(market_end)
    mature = end >= last
    sessions = set(pd.DatetimeIndex(calendar))
    first = ["neither"] * 3
    previous = price = target = exit_price = None
    low_bound = held_low = float("inf")
    status = "open"
    for day, opening, high, low, close in bars:
        day = pd.Timestamp(day)
        if day < entry or day > min(last, end):
            continue
        if day not in sessions or (previous is not None and day <= previous):
            raise ValueError("Unexpected session")
        if not all(isfinite(x) and x > 0 for x in (opening, high, low, close)):
            raise ValueError("Invalid prices")
        if not low <= min(opening, close) <= max(opening, close) <= high:
            raise ValueError("Invalid OHLC")
        if previous is None:
            if day != entry:
                break
            price = opening * (1 + cfg.slippage)
            target = price * target_multiple(cfg)
            fill = target * (1 + cfg.fill_tolerance)
        previous = day
        hit = high >= fill or isclose(high, fill, rel_tol=1e-12)
        gap = opening >= fill or isclose(opening, fill, rel_tol=1e-12)
        low_bound = min(low_bound, low)
        held_low = min(held_low, opening if gap else low)
        for j, loss in enumerate((.1, .15, .2)):
            if first[j] != "neither":
                continue
            threshold = price * (1 - loss)
            touched = low <= threshold or isclose(low, threshold, rel_tol=1e-12)
            if hit and (gap or not touched):
                first[j] = "target_first"
            elif touched:
                at_open = opening <= threshold or isclose(opening, threshold, rel_tol=1e-12)
                first[j] = "loss_first" if not hit or at_open else "ambiguous"
        if hit:
            status, exit_price = "target", target
            break
        if day == last:
            status, exit_price = "expired", close * (1 - cfg.slippage)
    if previous is None:
        status = "missing_entry" if end >= entry else "pending_entry"
    elif status == "open" and mature:
        status = "delisted"
    return dict(raw=status, mature=mature, first=first, deadline=last,
                entry_price=price, target_price=target, exit_price=exit_price,
                exit_day=previous if exit_price is not None else None,
                drop=round(low_bound / price - 1, 3) if price else None,
                held_drop=min(0., held_low / price - 1) if price else None,
                net=net_return(exit_price / price - 1, cfg) if exit_price is not None else None)
