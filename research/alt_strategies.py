"""Lendület és visszarendeződés a mostani szabály és a SPY ellen, egy céggel egyszerre (#38) -> reports/alternativ_strategiak.md
Előtte: a #33 tanítómintája (data/training-v1). A változatokat a #38-ban a mérés előtt rögzítettük."""
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from model_compare import pick, pool
from sim import HERE
from strategy.execution import fee
from validation.holdout import FROZEN, outcomes
from validation.splits import HOLDOUT_START

D, START = HERE / "data", pd.Timestamp("2013-01-02")
LAST_ENTRY = HOLDOUT_START - pd.DateOffset(months=6) - pd.Timedelta(days=7)  # every trade ends before the untouched period
VARIANTS = {"M1": ("lendület: legnagyobb 12−1 havi hozam", lambda a: a.shift(21) / a.shift(252) - 1, False),
            "M2": ("lendület: legnagyobb 6 havi hozam", lambda a: a / a.shift(126) - 1, False),
            "R1": ("visszarendeződés: legnagyobb 1 havi esés", lambda a: a / a.shift(21) - 1, True),
            "R2": ("visszarendeződés: legnagyobb 5 napos esés", lambda a: a / a.shift(5) - 1, True)}


def best(score, ok, lowest):
    """The day's single best company; ties by ticker."""
    s = score[ok].dropna()
    if s.empty:
        return None
    s = s.sort_index()
    return (s.idxmin() if lowest else s.idxmax()), float(s.min() if lowest else s.max())


def investable(cash, cfg=FROZEN):
    """The amount that buys shares when the buying fee is paid from the same cash; None when the cash does not cover a trade."""
    a = cash / (1 + cfg.fee_rate) if cash * cfg.fee_rate / (1 + cfg.fee_rate) >= cfg.minimum_fee else cash - cfg.minimum_fee
    return float(a) if a > 0 else None  # the config accepts plain numbers only


def run(choose, prices, sessions, cash=FROZEN.amount, start=START, last=LAST_ENTRY):
    """One company at a time with all the money: the next decision is on the exit day (as validation.metrics.one_at_a_time).
    Every trade is evaluated with the amount actually invested, so the net target and the minimum fee follow the money.
    An unknown outcome holds the money to its deadline and is closed at the last close, both fees paid."""
    rows, i = [], sessions.searchsorted(start)
    while i < len(sessions) and sessions[i] <= last:
        day = sessions[i]
        b = choose(day)
        if b is None:
            i += 1
            continue
        a = investable(cash)
        if a is None:
            break
        o = outcomes(pd.DataFrame({"ticker": [b[0]], "day": [day], "rank": [b[1]]}), prices, sessions, cfg=replace(FROZEN, amount=a)).iloc[0].copy()
        e, x = sessions.searchsorted(day) + 1, sessions.searchsorted(o["exit_day"])
        if o["known"]:
            after = cash * (1 + o["net"])
        else:
            c = prices[("Close", b[0])].iloc[e:x + 1].dropna()
            value = a * c.iloc[-1] / prices[("Open", b[0])].iloc[e] if len(c) and e < len(sessions) and pd.notna(prices[("Open", b[0])].iloc[e]) else a
            after = value - fee(value, FROZEN)
        o["amount"], o["cash_before"], o["cash_after"] = a, cash, after
        rows.append(o)
        cash = after
        i = max(x, i + 1)
    return pd.DataFrame(rows).reset_index(drop=True)


def equity(trades, prices, sessions, cash=FROZEN.amount):
    """Daily value of the money; between entry and exit the invested amount is marked at the close (shortcut: the selling fee is left out of the marks)."""
    eq, busy = pd.Series(np.nan, sessions), pd.Series(False, sessions)
    eq.iloc[0] = cash
    for t in trades.itertuples():
        e, x = sessions.searchsorted(t.day) + 1, sessions.searchsorted(t.exit_day)
        if e >= len(sessions):
            break
        mark = t.amount * prices[("Close", t.ticker)].iloc[e:x + 1] / prices[("Open", t.ticker)].iloc[e]
        eq.iloc[e:x] = mark.iloc[:-1].ffill().to_numpy()
        busy.iloc[e:x + 1] = True
        eq.iloc[min(x, len(sessions) - 1)] = t.cash_after
    return eq.ffill(), busy


def summary(name, trades, eq, busy):
    tot = eq.iloc[-1] / eq.iloc[0] - 1
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    failed = (~trades["known"].astype(bool) | trades["failed"].astype(bool)) if len(trades) else pd.Series(dtype=bool)
    return dict(name=name, trades=len(trades), hit=float(1 - failed.mean()) if len(trades) else np.nan, failed=int(failed.sum()), unknown=int((~trades["known"].astype(bool)).sum()) if len(trades) else 0,
                total=tot, annual=(1 + tot) ** (1 / years) - 1, mdd=float((eq / eq.cummax() - 1).min()), busy=float(busy.mean()))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    prices = pd.read_parquet(D / "prices_all.parquet")
    prices = prices.loc[prices.index < HOLDOUT_START]
    sessions = prices.index[prices.index >= START]
    names = [t for t in prices["Close"].columns if not t.startswith("^") and t not in ("SPY", "IWM")]
    close, adj = prices["Close"][names], prices["Adj Close"][names]
    s = pd.read_parquet(D / "fund_scores.parquet")
    mc = s.pivot_table(index="date", columns="ticker", values="mc").reindex(prices.index.union(s["date"].unique())).ffill(limit=40).reindex(prices.index).reindex(columns=names)
    ok = (close >= FROZEN.min_price) & ((close * prices["Volume"][names]).rolling(20).mean() >= FROZEN.min_daily_turnover) & (mc >= FROZEN.min_market_cap)
    p = prices.loc[prices.index >= START]
    res = []
    d = pool(D / "training-v1")
    d = d[(d["day"] >= START) & (d["day"] <= LAST_ENTRY)]
    picks = pick(d[d["rule"]], d.loc[d["rule"], "rank"]).set_index("day")
    s0 = run(lambda day: (picks.at[day, "ticker"], picks.at[day, "rank"]) if day in picks.index else None, prices, prices.index)
    res.append(summary("S0: a mostani szabály (`FROZEN`)", s0, *equity(s0, p, sessions)))
    for key, (name, f, lowest) in VARIANTS.items():
        sc = f(adj)
        sc = sc.where((sc < 10) & (sc > -.95))  # a price error must not be the day's best (shortcut: crude bounds, a split mistake inside them stays)
        t = run(lambda day, sc=sc, lowest=lowest: best(sc.loc[day], ok.loc[day], lowest), prices, prices.index)
        res.append(summary(f"{key}: {name}", t, *equity(t, p, sessions)))
    spy = prices[("Close", "SPY")].loc[sessions].ffill()
    seq = investable(FROZEN.amount) * spy / prices[("Open", "SPY")].loc[sessions].iloc[1]
    seq.iloc[0] = FROZEN.amount
    seq.iloc[-1] -= fee(float(seq.iloc[-1]), FROZEN)
    res.append(summary("SPY: vétel és tartás", pd.DataFrame(columns=["known", "failed"]), seq, pd.Series(True, sessions)))
    pct = lambda v: "–" if pd.isna(v) else f"{100 * v:.1f}%".replace(".", ",")
    L = ["# Lendület és visszarendeződés a mostani szabály ellen (#38)", "", "Készíti: `python research/alt_strategies.py`. A változatokat és a keretet a mérés előtt rögzítettük a #38-ban; mást nem próbáltunk.", "",
         f"Egyszerre egy cég a teljes összeggel (2000 USD-ról kamatos kamattal), díj 0,45%, legalább 7 USD vételkor és eladáskor; minden vétel a ténylegesen befektethető összeggel számol, így a nettó célár és a minimumdíj a pénzzel együtt változik. Vétel a következő nyitáskor, kiszállás nettó +10%-nál vagy 6 hónap után. "
         f"Belépés {START:%Y-%m-%d} és {LAST_ENTRY:%Y-%m-%d} között, értékelés {sessions[0]:%Y-%m-%d} – {sessions[-1]:%Y-%m-%d}. Cégkör: ár ≥ 1 USD, 20 napos forgalom ≥ 1M USD, cégérték ≥ 2 Mrd USD. Az ismeretlen kimenet bukónak számít, és a határidejéig leköti a pénzt.", "",
         "| Változat | Ügylet | Elérte a célt | Bukó (ebből ismeretlen) | Teljes nettó hozam | Évente | Legnagyobb visszaesés | Tőkekihasználtság |", "|---|---|---|---|---|---|---|---|"]
    for r in res:
        L.append(f"| {r['name']} | {r['trades'] or '–'} | {pct(r['hit'])} | " + (f"{r['failed']} ({r['unknown']})" if r["trades"] else "–") + f" | {pct(r['total'])} | {pct(r['annual'])} | {pct(r['mdd'])} | {pct(r['busy'])} |")
    L += ["", "A visszaesés napi záróáron mért legnagyobb csökkenés a korábbi csúcshoz képest, a nyitott ügylet eladási díja nélkül. A NASDAQ-lista a mai és a #33 szerinti közelítés, ezért a kivezetett cégek hiánya minden cégválasztó változatot egyformán szépít.", "",
          "**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)", "",
          "1. **A lendület és a visszarendeződés egy céggel veszteséges:** mind a négy változat 15–16 bukót adott 60–73 ügyletből, és a pénz 54–91%-a elveszett. A 6 hónapos tartás után eladott bukó elviszi sok +10%-os nyereség hasznát.",
          "2. **A mostani szabály ezen a mintán a legjobb** (évente 13,9% a SPY 11,8%-ával szemben, a pénz csak a napok 15,5%-án van cégben), de nagyobb a visszaesése (−56,8% a −34,1%-kal szemben), és a 3 éves szűrőt ezen a mintán választottuk. A független NYSE-próbán (#12) nem igazolódott.",
          "3. **Nincs jelölt a #44 elé:** egyik változat sem ad több nettó hozamot a mostani szabálynál és a SPY-nál. A program vételi szabálya nem változik.", ""]
    out = HERE / "reports" / "alternativ_strategiak.md"
    out.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
