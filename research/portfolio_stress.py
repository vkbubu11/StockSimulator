"""Portfóliókorlátok és végrehajtási költségek stressztesztje -> reports/portfolio_stressz.md. Előtte: python research/downside_cases.py

A fagyasztott szabály jelöltjeit a portfolio.engine.simulate játssza le. A szabály és a motor változatlan, csak a tőke, a korlátok
és a költségek változnak. Az ágazat a mai Yahoo-besorolás (data/yahoo_cache.joblib), nem a döntés napján ismert."""
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from calibrate import fetch_sectors
from portfolio.engine import simulate
from sim import HERE
from strategy.execution import fee, target_multiple
from validation.holdout import FROZEN
from validation.splits import HOLDOUT_START, complete_sessions

D, F = HERE / "data", ["Open", "High", "Low", "Close"]
REASONS = {"held": "már tartott papír", "position_limit": "nincs szabad hely", "cash": "nincs elég készpénz", "missing_entry": "nincs nyitóár",
           "unknown_sector": "ismeretlen ágazat", "sector_limit": "ágazati korlát", "correlation_limit": "korrelációs korlát", "unknown_correlation": "hiányos korrelációs adat"}


def signals(cases, narrow=True):
    """Decision day -> candidates in the frozen order (rank, then ticker). Every candidate known that day stays, whatever its outcome was."""
    c = cases[cases["signal"] & cases["strong"] & ((cases["ret3y"] <= 0) | (not narrow))].sort_values(["day", "rank", "ticker"], ascending=[True, False, True])
    return {day: g["ticker"].tolist() for day, g in c.groupby("day")}


def opening_gaps(picks, prices, calendar):
    """Open of the entry session against the decision close, NaN without either price."""
    rows = [(day, t, prices[t]["Open"].get(calendar[calendar.get_loc(day) + 1], np.nan) / prices[t]["Close"].get(day, np.nan) - 1)
            for day, names in picks.items() if calendar.get_loc(day) + 1 < len(calendar) for t in names]
    return pd.DataFrame(rows, columns=["day", "ticker", "gap"])


def summary(r):
    """Closed trades of a run, paired by ticker in order; net is per dollar paid."""
    o = r["orders"]
    buys, sells = (o[m].assign(k=lambda x: x.groupby("ticker").cumcount()) for m in (o["action"] == "buy", o["action"] != "buy"))
    t = sells.merge(buys, on=["ticker", "k"], suffixes=("", "_buy"))
    net = t["flow"] / -t["flow_buy"] - 1
    return dict(trades=len(t), open=len(r["open_positions"]), hits=int((t["action"] == "target").sum()), net=net.mean(), worst=net.min(), sum=net.sum(),
                total=r["total_return"], drawdown=r["max_drawdown"], exposure=r["mean_exposure"], fees=r["total_fees"], stale=r["stale_days"], held=(r["daily"].index.get_indexer(t["day"]) - r["daily"].index.get_indexer(t["day_buy"]) + 1).mean(),
                days_in=float((r["daily"]["opening_capital"] > 0).mean()), rejected=r["rejected"]["reason"].value_counts())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_parquet(D / "downside_cases.parquet")
    P = pd.read_parquet(D / "prices_all.parquet")
    P = P.loc[P.index < HOLDOUT_START]
    cal = complete_sessions(P["Close"].drop(columns=["SPY", "^VIX"], errors="ignore"))
    last, full = cal[-1], cal.union(pd.bdate_range(cal[-1] + pd.Timedelta(days=1), periods=200))
    narrow, wide = signals(d), signals(d, False)
    names = {t for x in wide.values() for t in x}
    prices = {t: (lambda x: x[(x > 0).all(axis=1)])(P.xs(t, axis=1, level=1)[F].astype(float).reindex(cal).dropna()) for t in names}
    sectors = {t: s for t, s in fetch_sectors(sorted(names)).items() if s}

    def run(picks, positions=1, cfg=FROZEN, spare=1, **limits):
        """spare: starting cash as a multiple of what the slots need. With 1 a loss can leave too little for the next slot."""
        cfg = replace(cfg, max_positions=positions)
        cash = spare * positions * (cfg.amount + fee(cfg.amount, cfg))
        return summary(simulate(picks, prices, full, last, cash, cfg, sectors=sectors, **limits))

    pct = lambda v, s="": "–" if pd.isna(v) else f"{100 * v:{s}.1f}%".replace(".", ",")
    num = lambda v: f"{v:,.0f}".replace(",", " ")
    head = "| {} | Lezárt ügylet | Célárat elérte | Nettó átlag | Legrosszabb | Teljes hozam | Max. visszaesés | Átlagos napi kitettség | Napok pozícióval |\n|---|---|---|---|---|---|---|---|---|"
    line = lambda n, s: f"| {n} | {s['trades']}{' (+' + str(s['open']) + ' nyitott)' if s['open'] else ''} | {s['hits']} | {pct(s['net'], '+')} | {pct(s['worst'], '+')} | {pct(s['total'], '+')} | {pct(s['drawdown'])} | {pct(s['exposure'])} | {pct(s['days_in'])} |"

    L = ["# Portfóliókorlátok és végrehajtási költségek (#72)", "", "Készíti: `python research/downside_cases.py`, majd `python research/portfolio_stress.py`.", "",
         f"Időszak: {min(wide):%Y-%m-%d} – {last:%Y-%m-%d}. A szűk kör a fagyasztott szabály ({len(narrow)} nap, {sum(map(len, narrow.values()))} jelölt, {len({t for x in narrow.values() for t in x})} cég), "
         f"a széles kör ugyanez a 3 éves árszűrő nélkül ({len(wide)} nap, {sum(map(len, wide.values()))} jelölt, {len({t for x in wide.values() for t in x})} cég). A jelöltek forgalma legalább 5M USD, szigorúbb a szabály 1M USD-s küszöbénél. Azonos rangnál ábécérend dönt, mert múltbeli modell-esély nincs. "
         "Pozíciónként 2000 USD, a tőke a helyek számával nő, nincs újrabefektetés.", "", "**Következtetés** (kézzel írt, a 2026-12-25-i futás alapján)", "",
         "1. **Egyetlen pozíciónál a szektor- és korrelációs korlát nem számít.** A szűk kör jelöltjeinek 98,5%-a azért marad ki, mert a pénzt már leköti egy cég (89% másik papír, 10% ugyanaz). A korlátok csak több pozíciónál szűrnek.",
         "2. **Egy nagy veszteség leállíthatja a fix összegű számlát.** A széles körben a −60,7%-os ügylet után nem maradt 2000 USD a következő vételre, ezért 918 jelölt készpénzhiány miatt esett ki, és a számla mínuszban ragadt.",
         "3. **Több pozíciónál a 0,5-ös korrelációs korlát kisebb visszaeséssel járt** (3 pozíció: 43,1% helyett 19,8%, a széles körben 56,1% helyett 38,5%). Ez néhány tucat, időben összefüggő ügylet, ezért nem bizonyíték, és a szabály egy pozíciót tart.",
         "4. **A szűk kör eredménye kis csúszásra nem érzékeny.** 0,25%-ig ugyanannyi ügylet zárul, 2%-nál 19 helyett 15, és az átlagos tartás 29-ről 41 napra nő. A széles körben a sorrend is változik a költséggel, ezért ott az összegek közti különbség nagyrészt véletlen.",
         "5. **500 USD-s pozíciónál a 7 USD-s minimumdíj miatt +12,9% emelkedés kell** a nettó 10%-hoz, 2000 USD-nél +11,0%.", "",
         "A szűk kör hibátlan találati aránya nem előrejelzés: a 3 éves árszűrőt ugyanezen a mintán választottuk, és a független NYSE-próbán 14 ügyletből 2 elbukott. A nyitott pozíció menet közben 56,8%-os visszaesést is mutatott.", "",
         "## Korlátok", ""]
    base = {}
    for title, picks in (("Szűk kör", narrow), ("Széles kör", wide)):
        L += [f"### {title}", "", head.format("Beállítás")]
        rejected = {}
        for name, k, limits in (("1 pozíció (a szabály)", 1, {}), ("3 pozíció", 3, {}), ("3 pozíció, ágazatonként 1", 3, dict(sector_limit=1)),
                                ("3 pozíció, korreláció ≤ 0,75", 3, dict(max_correlation=.75)), ("3 pozíció, korreláció ≤ 0,5", 3, dict(max_correlation=.5)),
                                ("3 pozíció, mindkét korlát (0,75)", 3, dict(sector_limit=1, max_correlation=.75)), ("5 pozíció", 5, {}), ("5 pozíció, mindkét korlát (0,75)", 5, dict(sector_limit=1, max_correlation=.75))):
            s = run(picks, k, **limits)
            base.setdefault(title, s)
            rejected[name] = s["rejected"]
            L.append(line(name, s))
        t = pd.DataFrame(rejected).fillna(0).astype(int)
        L += ["", f"Elutasított jelöltek, {title.lower()} (egy jelölt több napon is szerepelhet; mindig az első ok számít):", "", "| Beállítás | " + " | ".join(REASONS[r] for r in t.index) + " |", "|---" * (len(t) + 1) + "|"]
        L += [f"| {n} | " + " | ".join(num(v) for v in t[n]) + " |" for n in t] + [""]

    g = opening_gaps(narrow, prices, cal)
    w = opening_gaps(wide, prices, cal)
    L += ["## Nyitási rés: a döntés napi zárótól a másnapi nyitóig", "", "| Kör | Jelölt | Hiányzó ár | Átlag | 5% / medián / 95% | 5%-nál nagyobb emelkedés | 5%-nál nagyobb esés |", "|---|---|---|---|---|---|---|"]
    for n, x in (("szűk", g), ("széles", w)):
        v = x["gap"].dropna()
        L.append(f"| {n} | {len(x)} | {int(x['gap'].isna().sum())} | {pct(v.mean(), '+')} | " + " / ".join(pct(q, "+") for q in v.quantile([.05, .5, .95])) + f" | {pct((v > .05).mean())} | {pct((v < -.05).mean())} |")
    L += ["", "A célár a tényleges nyitóárból számolódik, ezért a rés nem veszi el a célt, csak a vételárat mozdítja el a tervezettől.", "",
          "## Hiányzó árak", "", "| Kör | Meghiúsult belépés | Hiányzó záróár tartás közben (nap) | A minta végén még nyitott, nem beragadt pozíció |", "|---|---|---|---|"]
    for n, s in base.items():
        L.append(f"| {n.lower()}, 1 pozíció | {int(s['rejected'].get('missing_entry', 0))} | {s['stale']} | {s['open']} |")
    L += ["", "A minta mai NASDAQ-cégekből áll, a csődbe ment papírok hiányoznak. A nulla közeli szám ezért nem bizonyítja, hogy élesben sem marad be pozíció.", "",
          "## Költségérzékenység, 1 pozíció", "", "A célár nettó +10%, ezért a nagyobb költség magasabb eladási árat követel. A csúszás vételkor és lejáratkor rontja az árat, a célár limitáras. Itt a számlán mindig van pénz a következő ügyletre, ezért a sor nem szakad meg egy veszteség után, és csak a költség hatása látszik.", ""]
    costs = [("a program díja: 0,45%, legalább 7 USD", {}), ("díj nélkül", dict(fee_rate=0., minimum_fee=0.)), ("dupla díj: 0,9%, legalább 14 USD", dict(fee_rate=.009, minimum_fee=14.)),
             *((f"csúszás {100 * s:g}%".replace(".", ","), dict(slippage=s)) for s in (.001, .0025, .005, .01, .02)), ("500 USD pozíció", dict(amount=500.)), ("10 000 USD pozíció", dict(amount=10000.)), ("dupla díj és 1% csúszás", dict(fee_rate=.009, minimum_fee=14., slippage=.01))]
    for title, picks in (("Szűk kör", narrow), ("Széles kör", wide)):
        L += [f"### {title}", "", "| Költség | Szükséges bruttó emelkedés | Lezárt ügylet | Célárat elérte | Nettó átlag | Legrosszabb | Nettó hozamok összege | Átlagos tartás a lezártaknál (tőzsdenap) |", "|---|---|---|---|---|---|---|---|"]
        for name, change in costs:
            cfg = replace(FROZEN, **change)
            s = run(picks, cfg=cfg, spare=10)
            L.append(f"| {name} | {pct(target_multiple(cfg) - 1, '+')} | {s['trades']}{' (+' + str(s['open']) + ' nyitott)' if s['open'] else ''} | {s['hits']} | {pct(s['net'], '+')} | {pct(s['worst'], '+')} | {pct(s['sum'], '+')} | {s['held']:.0f} |")
        L.append("")
    out = HERE / "reports" / "portfolio_stressz.md"
    out.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
