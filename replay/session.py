"""Read-only portfolio snapshots for the active Streamlit session."""
import json
from pathlib import Path
from math import isclose, isfinite


def export(book, cfg, source, sessions, factors=None):
    """Convert split-adjusted engine units to each session's traded share units.
    
    Conversion is presentation-only: q / factor * (price * factor) preserves
    notional, fees, cash, exits and the strategy's decisions. No factor means
    explicitly split-adjusted display (legacy callers)."""
    def units(day, ticker, quantity, price):
        factor = 1.
        if factors is not None:
            try:
                factor = float(factors.at[day, ticker])
            except (KeyError, ValueError, TypeError) as exc:
                raise ValueError(f"Hiányzó részvényfelosztási adat: {ticker}, {day.date()}.") from exc
        if not isfinite(factor) or factor <= 0:
            raise ValueError(f"Érvénytelen részvényfelosztási adat: {ticker}, {day.date()}.")
        quantity, price = float(quantity) / factor, float(price) * factor
        if not (isfinite(quantity) and quantity > 0 and isfinite(price) and price > 0):
            raise ValueError("Érvénytelen ár vagy darabszám.")
        return quantity, price
    daily = book["daily"]
    if not daily.index.equals(sessions) or not sessions.is_unique or not sessions.is_monotonic_increasing:
        raise ValueError("Hiányos vagy hibás tőzsdenaptár.")
    orders = {}
    for r in book["orders"].itertuples():
        if r.day not in sessions or not isfinite(r.price) or r.price <= 0:
            raise ValueError("Érvénytelen kötés.")
        q, px = units(r.day, r.ticker, r.shares, r.price)
        orders.setdefault(r.day,[]).append([str(r.ticker), str(r.action), q, px, float(r.fee), float(r.flow)])
    result = []
    for day, row in daily.iterrows():
        holdings = [[str(tk), *units(day, tk, q, last), tk in row.stale]
                    for tk, (q, last) in row.holdings.items()]
        total = row.cash + sum(q*px for tk,q,px,stale in holdings)
        if not isclose(total,row.equity,abs_tol=1e-6):
            raise ValueError("A pozíciók értéke és a számla eltér.")
        result.append(dict(day=str(day.date()),cash=float(row.cash),equity=float(row.equity),
                           holdings=holdings,events=orders.get(day,[])))
    return json.dumps(dict(version=1,source=source,strategy=cfg.strategy_id,
                           settings=json.loads(cfg.to_json()),price_basis="split_units" if factors is not None else "adjusted",days=result),allow_nan=False)


def page(payload):
    template = Path(__file__).with_name("session.html").read_text(encoding="utf-8")
    return template.replace("__RUN__",payload.replace("<",r"\u003c"))


def single_position(raw, factors, days, chosen, capital, cfg, session):
    """The whole historical run of the rule: one open company at a time, all the money in it. JSON for page(), or None without a buy."""
    import pandas as pd
    from portfolio.engine import simulate
    end = raw.index[-1]
    calendar = raw.index.append(pd.date_range(end + session, periods=150, freq=session))
    signals = {days[i]: [ticker] for i, ticker in chosen}
    if not signals:
        return None
    prices = {t: pd.DataFrame({f: raw[f][t].astype(float) for f in ("Open", "High", "Low", "Close")}) for t in {t for _, t in chosen}}
    book = simulate(signals, prices, calendar, end, capital, cfg, reinvest=True)
    if book["orders"].empty:
        return None
    return export(book, cfg, "Egyszerre egy cég · minden pénz benne", book["daily"].index, factors)


def offer(st, raw, day, names, cfg, gain, horizon, amount, session, *, factors=None):
    from dataclasses import replace
    import pandas as pd
    from portfolio.engine import simulate
    from strategy.execution import fee
    st.caption("Külön portfóliópróba: a lista első cége, egyetlen nyitott pozícióval. "
               "Vétel a következő nyitón, limit és pótvétel nélkül. Csak az aktuális munkamenetben tároljuk.")
    if not st.button("Portfóliópróba mentése a Szimulációhoz"):
        return
    scenario = replace(cfg, amount=float(amount), max_positions=1, target_basis="gross",
                       target_gain=float(gain), horizon_unit="trading_days", horizon=int(horizon))
    calendar = pd.date_range(day, periods=horizon+1, freq=session)
    available = calendar[calendar<=raw["Close"].index.max()]
    if len(available)<2:
        st.info("Még nincs elérhető nyitónap.")
        return
    prices = {t:pd.DataFrame({f:raw[f][t].astype(float) for f in ("Open","High","Low","Close")}) for t in names}
    capital = amount+fee(amount,scenario)
    try:
        book = simulate({day:list(names)[:1]},prices,calendar,available[-1],capital,scenario)
        if book["orders"].empty:
            st.warning("Nem teljesült vétel. Ellenőrizd a nyitóárakat.")
            return
        payload = export(book,scenario,"StockSimulator · historikus OHLC",available,factors)
    except ValueError as exc:
        st.error(str(exc))
        return
    runs = st.session_state.setdefault("portfolio_runs",{})
    key = f"{len(runs)+1}. {day.date()} · +{gain:.0%} · {horizon} nap · {amount:g} USD"
    runs[key]=payload
    st.success(f"Mentve a Szimuláció menübe. {key}")

