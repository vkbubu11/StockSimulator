"""Két új long belépési szabály időrendi mérése (#78) -> reports/uj_belepesek.md

python research/long_entries.py --build   # data/entry_cases.parquet: minden jogosult cég minden napja a kimenetével; data/entry_sessions.parquet: minden tőzsdenap és a lefedettsége
python research/long_entries.py           # szabályválasztás és jelentés

Jogosult: a fagyasztott szabály cégszűrője (cégérték, fundamentális rang, nem SPAC), legalább 5M USD napi forgalom. VIX-feltétel nincs.
Kilépés mindenhol: bruttó +10% vagy 6 naptári hónap, stop nélkül. A paramétert minden évre az addig lezárult ügyletek választják."""
import sys
from dataclasses import replace
from itertools import product
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from portfolio.engine import simulate
from risk.downside import attach_filed
from sim import HERE
from strategy.config import StrategyConfig
from strategy.execution import fee, net_return
from strategy.long_entries import LOOKBACKS, Breakout, Pullback, features, score, signals
from strategy.weekly import WeeklySelector
from validation.metrics import one_at_a_time
from validation.splits import HOLDOUT_START, complete_sessions
from validation.weekly import compare, measure

D, F, FIRST_YEAR, NEIGHBOURS = HERE / "data", ["Open", "High", "Low", "Close", "Volume"], 2016, 10
CFG = replace(StrategyConfig(), target_basis="gross", max_positions=100)
GRID = {"Visszahúzódás": [Pullback(*p) for p in product((.05, .1, .15), (0., .4, .6))],
        "Kitörés": [Breakout(*p) for p in product(LOOKBACKS, (1.5, 2., 3.), (0., .4, .6))]}


def sessions(close, macro):
    """Every exchange session of the price table (days with an S&P 500 close) -> does the table cover it. 
    A day without an eligible company stays in; a partly downloaded end is cut off."""
    days = macro.index[macro["^GSPC"].notna()]
    days = days[(days >= close.index[0]) & (days <= close.index[-1])]
    covered = pd.Series(days.isin(complete_sessions(close.drop(columns=["SPY", "^VIX"], errors="ignore"))), days, name="covered")
    return covered.loc[:covered.index[covered][-1]]


def valid(x):
    """Bars of one stock without the unusable ones (no finite price, or an open or close outside the day's range), as in paper.runner.settle()."""
    ends = x[["Open", "Close"]]
    return x[((x > 0) & (x < np.inf)).all(axis=1) & (x["Low"] <= ends.min(axis=1)) & (ends.max(axis=1) <= x["High"])]


def outcomes(x, cal, full):
    """evaluate_trade() for every session of one stock at once (raw, gross, exit position); x is indexed by cal, gaps as NaN."""
    o, h, c = (x[k].to_numpy(float) for k in ("Open", "High", "Close"))
    n = len(cal)
    entry = full[1:n + 1]
    last = full.searchsorted(entry + pd.DateOffset(months=CFG.horizon), side="right") - 1  # position of the deadline session
    raw, gross, leave = np.full(n, "open", dtype=object), np.full(n, np.nan), last.copy()
    for i in range(n):
        if i + 1 >= n:
            raw[i] = "pending_entry"
            continue
        if not np.isfinite(o[i + 1]):
            raw[i] = "missing_entry"
            continue
        end = min(last[i], n - 1)
        hit = np.flatnonzero(h[i + 1:end + 1] >= o[i + 1] * (1 + CFG.target_gain) * (1 + CFG.fill_tolerance) * (1 - 1e-12))
        if len(hit):
            raw[i], gross[i], leave[i] = "target", CFG.target_gain, i + 1 + hit[0]
        elif last[i] < n:
            raw[i], gross[i] = ("expired", c[end] / o[i + 1] - 1) if np.isfinite(c[end]) else ("delisted", np.nan)
    return pd.DataFrame({"raw": raw, "gross": gross, "exit_day": full[leave], "deadline": full[last]}, cal)


def eligible_cases(P, macro, panel, names):
    """(every eligible company of every session with its outcome, covered sessions) from raw prices, monthly fundamentals and the listing."""
    P = P.loc[P.index < HOLDOUT_START]
    covered = sessions(P["Close"], macro)
    cal = covered.index
    full = cal.union(pd.bdate_range(cal[-1] + pd.Timedelta(days=1), periods=200))
    spac, parts = set(names.loc[names["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"]), []
    for ticker, g in panel.groupby("ticker"):
        if ticker in spac or ticker not in P["Close"]:
            continue
        x = P.xs(ticker, axis=1, level=1)[F].astype(float).reindex(cal)
        x = valid(x)
        f = features(x)
        z = f[(f.index >= "2013-01-01") & covered[f.index].to_numpy() & (f["turnover"] >= 5e6) & f["vol63"].notna()].rename_axis("day").reset_index()
        z = attach_filed(z, g)
        z = z[(z["mc"] >= CFG.min_market_cap) & (z["rank"] >= CFG.min_fund_rank)]
        if z.empty:
            continue
        t = outcomes(x.reindex(cal), cal, full)
        jump = x.index[x["Close"] > 10 * x["Close"].shift()]
        z = z.join(t, on="day").assign(ticker=ticker)
        z["known"] = z["raw"].isin(["target", "expired"]) & ~np.array([((jump > a) & (jump <= b)).any() for a, b in zip(z["day"], z["exit_day"])], bool)
        parts.append(z)
    d = pd.concat(parts, ignore_index=True)
    d["net"] = [net_return(v, CFG) if np.isfinite(v) else np.nan for v in d["gross"]]
    d["vix"], sp = d["day"].map(macro["^VIX"].ffill()), macro["^GSPC"].ffill()
    d["uptrend"] = d["day"].map(sp > sp.rolling(200).mean())
    return d[["day", "ticker", "close", "sma50", "sma200", "depth", "volume_ratio", "vol63", *(f"high{n}" for n in LOOKBACKS), "mc", "rank", "raw", "gross", "net",
              "exit_day", "deadline", "known", "vix", "uptrend"]], covered


def build():
    d, covered = eligible_cases(*(pd.read_parquet(D / f"{k}.parquet") for k in ("prices_all", "macro", "fund_panel")), pd.read_csv(D / "nasdaq.csv", keep_default_na=False))
    covered.to_frame().to_parquet(D / "entry_sessions.parquet")
    d.to_parquet(D / "entry_cases.parquet")
    print(len(d), d["ticker"].nunique(), d["day"].min(), d["day"].max(), d["raw"].value_counts().to_dict())


def choose(d, days, rule_for):
    """Rows bought when each close is seen once, in order. rule_for(day) gives the rule in force. A company is not bought while held."""
    selector, held, rows, tables = WeeklySelector(0.), {}, [], {}
    for day in days:
        rule = rule_for(day)
        if rule not in tables:
            s = score(d, rule).dropna()
            tables[rule] = {k: g for k, g in pd.DataFrame({"day": d.loc[s.index, "day"], "ticker": d.loc[s.index, "ticker"], "s": s}).groupby("day")}
        held = {t: end for t, end in held.items() if end > day}
        g = tables[rule].get(day)
        picks = selector.close(day, [] if g is None else list(zip(g["ticker"], g["s"])), held)
        for t in picks:
            i = g.index[g["ticker"] == t][0]
            held[t] = d.at[i, "exit_day"]
            rows.append(i)
    return d.loc[rows], selector


def pick_rule(runs, days, start):
    """Best hit rate on trades closed before start among the rules with 2-3 signals a week, then the higher net result.
    Without such a rule the one whose weekly average is closest."""
    known, table = days[days < start], []
    for rule, t in runs.items():
        t = t[(t["deadline"] < start) & t["known"]]
        last = known[known <= t["day"].max()] if len(t) else known
        weeks = max(1, last.to_period("W-SUN").nunique())
        average = len(t) / weeks
        table.append((min(average - 2, 3 - average, 0), (t["raw"] == "target").mean() if len(t) else 0, t["net"].mean() if len(t) else -1, rule))
    return max(table, key=lambda r: r[:3])[3]


def matched(d, by_day, picks):
    """What the same day's other eligible companies of the most similar volatility did: the expected result of a random pick."""
    out = []
    for i, r in picks.iterrows():
        g = by_day[r["day"]]
        g = g[g["known"] & (g["ticker"] != r["ticker"])]
        g = g.loc[(np.log(g["vol63"]) - np.log(r["vol63"])).abs().nsmallest(NEIGHBOURS).index]
        out.append(((g["raw"] == "target").mean(), g["net"].mean(), (g["gross"] < -.4).mean()))
    return pd.DataFrame(out, picks.index, ["hit", "net", "severe"])


def same_count_by_rank(by_day, picks, rule_for):
    """Control: as many purchases on the same days, by fundamental rank, with the strategy's own volatility floor."""
    held, rows = {}, []
    for day, n in picks.groupby("day").size().items():
        held = {t: end for t, end in held.items() if end > day}
        g = by_day[day]
        g = g[(g["vol63"] >= rule_for(day).min_vol) & ~g["ticker"].isin(held)].sort_values(["rank", "ticker"], ascending=[False, True]).head(n)
        held |= dict(zip(g["ticker"], g["exit_day"]))
        rows += list(g.index)
    return rows


def report(t, covered, P, full):
    """validation.weekly.measure() with the account curve of the shared portfolio engine."""
    sig = {k: list(g["ticker"]) for k, g in t.groupby("day")}
    prices = {k: valid(P.xs(k, axis=1, level=1)[F[:4]].astype(float)) for k in t["ticker"].unique()}
    cash = CFG.max_positions * (CFG.amount + fee(CFG.amount, CFG))
    book = simulate(sig, prices, full, full[full < HOLDOUT_START][-1], cash, CFG)
    status = np.where(~t["known"], "unknown", np.where(t["raw"] == "target", "target", "miss"))
    rows = list(zip(t["day"], t["ticker"], status, t["gross"], t["net"]))
    return measure(rows, {k: bool(v) for k, v in covered.items()}, book["daily"]["equity"]), book


def evaluate(d, by_day, t, rule_for, covered, P, full):
    """The purchases t beside their two controls: as many by fundamental rank, and a random company of similar volatility.
    Returns (measured rule, measured rank control, expected random control, that control per purchase)."""
    control = d.loc[same_count_by_rank(by_day, t, rule_for)]
    m, (r, book), (rc, _) = matched(d, by_day, t), report(t, covered, P, full), report(control, covered, P, full)
    assert book["orders"]["action"].eq("target").sum() == (t["raw"] == "target").sum()  # the outcomes at once agree with the engine
    k, week = t["known"].to_numpy(), t["day"].dt.to_period("W-SUN").astype(str)
    g = pd.DataFrame({"hit": m["hit"], "n": 1.})[k].groupby(week[k]).sum().reindex(r["weeks"], fill_value=0)
    chance = r | dict(outcomes=g.to_numpy().tolist(), hit=float(m.loc[k, "hit"].mean()), expected_net=float(m.loc[k, "net"].mean()), severe=round(m.loc[k, "severe"].sum()), drawdown=None)
    return r, rc, chance, m


def one_company(t):
    """The trades of a person holding one company at a time: the best scored signal of the day (t is in that order) when the money is free. Unknown is a failure."""
    return one_at_a_time(t.assign(rank=-np.arange(len(t), dtype=float), failed=t["raw"] != "target"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_parquet(D / "entry_cases.parquet")
    P = pd.read_parquet(D / "prices_all.parquet", columns=[str((k, t)) for k in F[:4] for t in sorted(d["ticker"].unique())])
    P = P.loc[P.index < HOLDOUT_START]
    covered = pd.read_parquet(D / "entry_sessions.parquet")["covered"].loc["2013":]
    cal = covered.index
    full = cal.union(pd.bdate_range(cal[-1] + pd.Timedelta(days=1), periods=200))
    entry = full[1:len(cal) + 1]
    last = full[full.searchsorted(entry + pd.DateOffset(months=CFG.horizon), side="right") - 1]
    test = cal[(cal.year >= FIRST_YEAR) & (last <= cal[-1])]
    by_day = dict(tuple(d.groupby("day")))
    pct = lambda v, s="": "–" if v is None or pd.isna(v) else f"{100 * v:{s}.1f}%".replace(".", ",")
    dec = lambda v: f"{v:.2f}".replace(".", ",")
    pp = lambda v: "{:+.1f}".format(100 * v).replace(".", ",")
    text = lambda r: (f"visszaesés ≥ {r.min_depth:.0%}" if isinstance(r, Pullback) else f"{r.lookback} napos csúcs, forgalom ≥ {r.min_ratio:g}×".replace(".", ",")) + (f", volatilitás ≥ {r.min_vol:.0%}" if r.min_vol else "")
    main_table = ["| Szabály | Választás | Jelzés | Heti átlag | 2–3 jelzéses hét | Üres hét | Leghosszabb szünet (hét) | Célárat elérte | Nettó várható érték | Bruttó −40%-nál nagyobb veszteség | Max. visszaesés |", "|" + "---|" * 11]
    gate, yearly, regime, variants, single, example = [], [], [], [], [], []
    for name, rules in GRID.items():
        runs = {r: choose(d, cal, lambda day, r=r: r)[0] for r in rules}
        chosen = {y: pick_rule(runs, cal, pd.Timestamp(y, 1, 1)) for y in sorted(set(test.year))}
        rule_for = lambda day, c=chosen: c[day.year]
        t, selector = choose(d, test, rule_for)
        r, rc, chance, m = evaluate(d, by_day, t, rule_for, covered[test], P, full)
        for label, q in (("a szabály", r), ("kontroll: fundamentális rang", rc), ("kontroll: hasonló volatilitású cég", chance)):
            main_table.append(f"| {name} | {label} | {q['signals']} | {dec(q['average'])} | {pct(q['ideal'])} | {q['empty']} | {q['gap']} | {pct(q['hit'])} | {pct(q['expected_net'], '+')} | {q['severe']} | {pct(q['drawdown'])} |")
        for label, q in (("fundamentális rang", rc), ("hasonló volatilitású cég", chance)):
            v = compare(q, r, held_out=False, same_universe=True)  # the period was already used by other studies
            gate.append(f"| {name} | {label} | {pp(r['hit'] - q['hit'])} ({pp(v['hit_delta_ci95'][0])} – {pp(v['hit_delta_ci95'][1])}) | {pp(r['expected_net'] - q['expected_net'])} | {'igen' if v['improved'] else 'nem'} |")
        z = t.assign(mh=m["hit"], mn=m["net"], hit=t["raw"] == "target")[t["known"]]
        row = lambda label, q: f"| {name} | {label} | {len(q)} | {pct(q['hit'].mean())} | {pct(q['mh'].mean())} | {pct(q['net'].mean(), '+')} | {pct(q['mn'].mean(), '+')} |"
        yearly += [row(f"{y} · {text(chosen[y])}", q) for y, q in z.groupby(z["day"].dt.year)]
        regime += [row(label, z[mask]) for label, mask in (("VIX ≥ 24,5", z["vix"] >= 24.5), ("VIX < 24,5", z["vix"] < 24.5), ("S&P 500 a 200 napos átlag fölött", z["uptrend"]), ("S&P 500 a 200 napos átlag alatt", ~z["uptrend"]))]
        one = one_company(t)
        single.append(f"| {name} | {len(one)} | {int(one['failed'].sum())} | {pct(one['net'].mean(), '+')} | {pct(one['net'].min(), '+')} |")
        for rule, x in runs.items():
            x = x[x["day"].isin(test) & x["known"]]
            v = matched(d, by_day, x)
            hit = (x["raw"] == "target").mean()
            variants.append(f"| {name} | {text(rule)} | {dec(len(x) / len(r['weeks']))} | {pct(hit)} | {pct(v['hit'].mean())} | {pp(hit - v['hit'].mean())} | {pct(x['net'].mean(), '+')} | {pct(v['net'].mean(), '+')} |")
        last = t.iloc[-1]
        s = signals(last["day"], by_day[last["day"]], rule_for(last["day"])).set_index("ticker").loc[last["ticker"]]
        example.append(f"| {last['day']:%Y-%m-%d} | {last['ticker']} | {dec(s['score'])} | {s['reason']} |")
    gaps = [f"{k:%Y-%m-%d}" for k in test[~covered[test].to_numpy()]]
    idle = test.difference(pd.DatetimeIndex(d["day"].unique()))
    L = ["# Két új long belépési szabály (#78)", "", "Készíti: `python research/long_entries.py --build`, majd `python research/long_entries.py`. Szabályok: `strategy/long_entries.py`.", "",
         f"Tesztidőszak: {test[0]:%Y-%m-%d} – {test[-1]:%Y-%m-%d}, {len(test)} tőzsdenap. Hiányos árfolyamú nap: {', '.join(gaps) or 'nincs'}. Jogosult cég nélküli nap: {len(idle)}. Mindkét szabály ugyanabból a körből választ: legalább 2 milliárd dolláros cégérték, a fundamentális rang felső 30%-a, legalább 5M USD napi forgalom, nem SPAC. "
         "Vétel a következő nyitón, kilépés bruttó +10%-nál vagy 6 naptári hónap után, stop nélkül. Díj 0,45%, legalább 7 USD oldalanként, 2000 USD ügyletenként. Hetente legfeljebb három jelzés, már tartott papír nem kap újat.", "",
         "A paramétert minden évre az addig lezárult ügyletek választják: a heti 2–3 jelzést adó változatok közül a legjobb találati arányú.", "",
         "**Következtetés** (kézzel írt, a 2026-12-25-i futás alapján)",
         "",
         "1. **Egyik szabály sem javít.** A visszahúzódás 69,8%-ban, a kitörés 70,7%-ban érte el a célárat. Egy hasonló volatilitású cég véletlen választása ugyanazokon a napokon 71,7%-ot és 70,3%-ot adott.",
         "2. **A visszahúzódás a fundamentális rangnál rosszabb** (69,8% a 74,3% ellen, a különbség hibahatáron túli). A kitörésnél a különbség a hibahatáron belül van.",
         "3. **A magasabb találati arányt a volatilitás és az ijedt piac adja, nem a belépési minta.** A szűkebb változatok 80% fölötti aránya mellett a hasonló volatilitású kontroll is magas.",
         "4. **Egy céget tartva túl sok a bukás:** 35 ügyletből 10, illetve 43-ból 11 nem érte el a célárat.",
         "5. **Egyik szabályt sem javaslom bevezetni.** A heti 2–3 jelzés teljesíthető, de a jobb találati arány nem.",
         "",
         "## Eredmény", "", *main_table, "", "A „hasonló volatilitású cég” kontroll az aznapi jogosultak közül a tíz legközelebbi volatilitású cég átlaga, vagyis egy véletlen választás várható eredménye. A visszaesés 100 helyes, mindig teljesen feltöltött számlára vonatkozik, ezért csak egymás közt hasonlítható.", "",
         "## Javulás a #77 feltételei szerint", "", "Az időszakot más vizsgálatok is használták, ezért a mérés kedvező eredménynél sem állíthatna igazolt javulást (`held_out=False`).", "", "| Szabály | Kontroll | Találati különbség (százalékpont, 95%) | Nettó különbség (százalékpont) | Javulás |", "|---|---|---|---|---|", *gate, "",
         "## Évenként", "", "| Szabály | Év és választott változat | Ügylet | Célárat elérte | Véletlen kontroll | Nettó átlag | Véletlen kontroll |", "|" + "---|" * 7, *yearly, "",
         "## Piaci időszakonként", "", "| Szabály | Időszak | Ügylet | Célárat elérte | Véletlen kontroll | Nettó átlag | Véletlen kontroll |", "|" + "---|" * 7, *regime, "",
         "## Egyszerre egy cég", "", "A nap legmagasabb pontszámú jelzése, amikor szabad a pénz.", "", "| Szabály | Ügylet | Célárat nem érte el | Nettó átlag | Legrosszabb |", "|---|---|---|---|---|", *single, "",
         "## Minden kipróbált változat", "", "Utólagos táblázat ugyanarra a tesztidőszakra. Innen választani tilos, mert az már a teszt eredményét használná.", "",
         "| Szabály | Változat | Heti átlag | Célárat elérte | Véletlen kontroll | Különbség (százalékpont) | Nettó átlag | Véletlen kontroll |", "|" + "---|" * 8, *variants, "",
         "## Példa a jelzés formájára", "", "Lezárt múltbeli jelzések, nem ajánlás.", "", "| Nap | Részvény | Pontszám | Indoklás |", "|---|---|---|---|", *example, "",
         "## Korlátok", "", "- A minta ma is jegyzett NASDAQ-cégekből áll (#31), ezért a találati arányok szépítettek. Ez a kontrollokra is igaz.",
         "- A tesztidőszakot a projekt más vizsgálatai már használták. Kedvező eredmény sem lett volna érintetlen próba.",
         f"- A #44 mintájához és a {HOLDOUT_START:%Y-%m-%d} utáni döntésekhez a mérés nem nyúl. A fagyasztott szabály változatlan.", ""]
    out = HERE / "reports" / "uj_belepesek.md"
    out.write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    build() if "--build" in sys.argv else main()
