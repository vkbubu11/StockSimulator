"""Cash-only replay of ranked close signals, using the shared execution rules."""
from dataclasses import replace
from math import isfinite

import pandas as pd

from strategy.config import StrategyConfig
from strategy.execution import evaluate_trade, fee


def simulate(signals, prices, calendar, market_end, initial_cash, cfg=StrategyConfig(),
             *, reinvest=False, sectors=None, sector_limit=None, max_correlation=None, lookback=63):
    """signals maps decision session to ordered tickers from select_snapshot.

    prices maps tickers to adjusted Open, High, Low, Close frames. Calendar must
    extend through all deadlines. Limits apply at admission. sector_limit counts
    simultaneous names per sector. Pearson correlations use the last lookback
    close returns through the decision, never the entry session. Missing risk
    data blocks admission when its limit is enabled. reinvest puts the whole
    account into the single allowed position instead of cfg.amount.

    Record end-of-day equity at the last known close. A missing expiry price
    freezes the holding and flags the report; never release hypothetical cash.
    """
    days = pd.DatetimeIndex(calendar)
    if days.empty or days.hasnans or not days.is_unique or not days.is_monotonic_increasing:
        raise ValueError("Expected an ordered exchange calendar")
    if not isfinite(initial_cash) or initial_cash <= 0:
        raise ValueError("initial_cash")
    if sector_limit is not None and (type(sector_limit) is not int or sector_limit < 1):
        raise ValueError("sector_limit")
    if max_correlation is not None and not (0 <= max_correlation <= 1 and lookback >= 2):
        raise ValueError("correlation settings")
    if reinvest and cfg.max_positions != 1:
        raise ValueError("reinvest needs a single position")
    end = pd.Timestamp(market_end)
    picks = {pd.Timestamp(day): list(names) for day, names in signals.items()}
    if not picks or not set(picks).issubset(days) or end not in days or max(picks) > end:
        raise ValueError("Invalid decision or market end")
    fields = ["Open", "High", "Low", "Close"]
    bars = {tk: prices[tk].loc[:, fields].reindex(days[days <= end])
            for tk in {t for names in picks.values() for t in names} if tk in prices}
    returns = {}
    if max_correlation is not None:
        returns = {tk: x.Close.pct_change(fill_method=None) for tk, x in bars.items()}
    sectors = sectors or {}
    cash = float(initial_cash)
    amount = cfg.amount
    buy_fee = fee(amount, cfg)
    cost = amount + buy_fee
    peak = cash
    positions, history, orders, rejected = {}, [], [], []

    def rejection(ticker, decision):
        if ticker in positions:
            return "held"
        if len(positions) >= cfg.max_positions:
            return "position_limit"
        if cash < cost:
            return "cash"
        if ticker not in bars:
            return "missing_entry"
        if sector_limit is not None:
            sector = sectors.get(ticker)
            if pd.isna(sector) or not sector:
                return "unknown_sector"
            if sum(sectors[t] == sector for t in positions) >= sector_limit:
                return "sector_limit"
        if max_correlation is not None:
            for other in positions:
                pair = pd.concat([returns[ticker].loc[:decision].tail(lookback),
                                  returns[other].loc[:decision].tail(lookback)], axis=1)
                if len(pair) < lookback or pair.isna().any().any() or pair.nunique().min() < 2:
                    return "unknown_correlation"
                corr = pair.corr().iloc[0, 1]
                if not isfinite(corr) or abs(corr) > max_correlation:
                    return "correlation_limit"
        return None

    start = days.get_loc(min(picks))
    for i in range(start, days.get_loc(end) + 1):
        day = days[i]
        fees = 0.
        # All orders compete for the same opening balance, before any exit.
        if i > start:
            decision = days[i - 1]
            if reinvest and not positions:
                amount = min(cash / (1 + cfg.fee_rate), cash - cfg.minimum_fee)
                if amount > 0:
                    cfg = replace(cfg, amount=amount)
                    buy_fee = cash - amount
                    cost = cash
                else:
                    cost = float("inf")
            for tk in picks.get(decision, [])[:cfg.top_n]:
                why = rejection(tk, decision)
                if not why:
                    window = bars[tk].loc[day:].dropna()
                    trade = evaluate_trade(window.itertuples(name=None), decision, days, end, cfg)
                    if trade["entry_price"] is None:
                        why = "missing_entry"
                if why:
                    rejected.append((day, tk, why))
                    continue
                cash -= cost
                fees += buy_fee
                shares = cfg.amount / trade["entry_price"]
                positions[tk] = (shares, trade, trade["entry_price"])
                orders.append((day, tk, "buy", -cost, buy_fee, shares, trade["entry_price"]))
        opening_capital = len(positions) * cfg.amount
        value = 0.
        stale = []
        for tk, (shares, trade, last) in list(positions.items()):
            # Only consume a precomputed execution on its actual exit day.
            if trade["exit_day"] == day:
                proceeds = shares * trade["exit_price"]
                sell_fee = fee(proceeds, cfg)
                cash += proceeds - sell_fee
                if cash < 0:
                    raise ValueError("Insufficient cash for exit fee")
                fees += sell_fee
                orders.append((day, tk, trade["raw"], proceeds - sell_fee, sell_fee, shares, trade["exit_price"]))
                del positions[tk]
                continue
            close = bars[tk].at[day, "Close"]
            if day > trade["deadline"] or not pd.notna(close):
                stale.append(tk)
            else:
                last = close
                positions[tk] = (shares, trade, close)
            value += shares * last
        equity = cash + value
        peak = max(peak, equity)
        history.append(dict(holdings={k:(q,last) for k,(q,_,last) in positions.items()}, day=day, cash=cash, invested=len(positions) * cfg.amount,
                            opening_capital=opening_capital, market_value=value, fees=fees,
                            equity=equity, exposure=value / equity if equity else 0.,
                            drawdown=equity / peak - 1, stale=tuple(stale)))
    daily = pd.DataFrame(history).set_index("day")
    return dict(daily=daily, orders=pd.DataFrame(orders, columns=["day", "ticker", "action", "flow", "fee", "shares", "price"]),
                rejected=pd.DataFrame(rejected, columns=["day", "ticker", "reason"]),
                total_return=equity / initial_cash - 1, max_drawdown=-daily.drawdown.min(),
                mean_exposure=daily.exposure.mean(), total_fees=daily.fees.sum(),
                stale_days=int(daily.stale.map(bool).sum()), open_positions=tuple(positions))

