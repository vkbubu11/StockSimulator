"""A fő mérés (nettó +10%, 6 naptári hónap) hibahatárokkal -> reports/idorendi_validacio.md
Előtte: python research/one_stock_check.py és python research/one_stock_cases.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
from selective import cp_upper
from sim import HERE
from strategy.execution import evaluate_trade
from validation.metrics import failure_summary, one_at_a_time, rate_difference, without_year
from validation.splits import HOLDOUT_START, complete_sessions

D, FIELDS = HERE / "data", ["Open", "High", "Low", "Close"]


def outcomes(cases, prices):
    """A HOLDOUT_START előtt megérett esetek kimenete, és a kihagyottak száma okonként. A hibás (egy nap alatt 10-szeres)
    árugrást tartalmazó esetek kimenete ismeretlen."""
    prices = prices.loc[prices.index < HOLDOUT_START]
    cases = cases[cases["day"] < HOLDOUT_START]
    stocks = prices["Close"].drop(columns=["SPY", "^VIX", "IWM"], errors="ignore")
    calendar = complete_sessions(stocks)
    end = calendar[-1]
    full = calendar.union(pd.bdate_range(end + pd.Timedelta(days=1), periods=200))
    rows, skipped = [], {"még nem érett": 0, "hiányzó belépési nap": 0, "hibás árugrás": 0}
    for ticker, g in cases.groupby("ticker"):
        x = prices.xs(ticker, axis=1, level=1)[FIELDS].astype(float).loc[:end].dropna()
        x = x[(x > 0).all(axis=1)]
        bars, jump = list(zip(x.index, *(x[f] for f in FIELDS))), x.index[x["Close"] > 10 * x["Close"].shift()]
        for r in g.itertuples():
            k = x.index.searchsorted(r.day, side="right")
            t = evaluate_trade(bars[k:k + 140], r.day, full, end)
            if not t["mature"]:
                skipped["még nem érett"] += 1
                continue
            if t["raw"] == "missing_entry":
                skipped["hiányzó belépési nap"] += 1
                continue
            if ((jump > r.day) & (jump <= (t["exit_day"] or t["deadline"]))).any():
                skipped["hibás árugrás"] += 1
                continue
            rows.append((r.day, ticker, r.rank, r.r3 <= 0, t["raw"] != "target", t["exit_day"] or t["deadline"], t["net"]))
    return pd.DataFrame(rows, columns=["day", "ticker", "rank", "filter", "failed", "exit_day", "net"]), skipped


def main():
    new = pd.read_parquet(D / "one_stock_check.parquet", columns=["day", "ticker", "rank", "r3"])
    old = pd.read_parquet(D / "one_cases.parquet", columns=["day", "ticker", "era", "vix", "rv63", "dv", "ret756"])
    old = old[(old["era"] == "old") & (old["vix"] >= 24.5) & (old["rv63"] >= .8) & (old["dv"] >= 2e7)].rename(columns={"ret756": "r3"}).assign(rank=0.)
    n1, n2 = len(new), len(old)
    new, u1 = outcomes(new, pd.read_parquet(D / "history.parquet"))
    old, u2 = outcomes(old, pd.read_parquet(D / "prices_9813.parquet"))
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    num = lambda v: f"{v:,}".replace(",", " ")
    L = ["# Időrendi validáció: a fő mérés hibahatárokkal", "",
         "Készíti: `python research/validation_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md). Nettó +10%, 6 naptári hónap, VIX-jeles napok, volatilitás ≥ 80%, csak érett esetek.", "",
         "**Sikertelen arány.** A 95%-os hibahatár egész piaci epizódok újramintázásából jön. „Bukós cég” és „bukós epizód”: amelyben legalább egy eset sikertelen volt; mellettük az egyoldali 95%-os felső korlát.", "",
         "| Minta | Csoport | Eset | Cég | Epizód | Sikertelen | 95%-os határ | Bukós cég (felső korlát) | Bukós epizód (felső korlát) |", "|---|---|---|---|---|---|---|---|---|"]
    samples = [("1998–2012, csak ár alapján*", old), ("2013–2026", new), ("2013–2026, 2020 nélkül", without_year(new)),
               ("2013–2020", new[new["day"] < "2021"]), ("2013–2020, 2020 nélkül", without_year(new[new["day"] < "2021"])), ("2021–2026", new[new["day"] >= "2021"])]
    for name, z in samples:
        for group, m in (("3 éves szűrő", z["filter"]), ("többi", ~z["filter"])):
            if not m.any():
                L.append(f"| {name} | {group} | 0 | – | – | – | – | – | – |")
                continue
            s = failure_summary(z[m])
            L.append(f"| {name} | {group} | {num(s['cases'])} | {s['companies']} | {s['episodes']} | {pct(s['rate'])} | {pct(s['ci'][0])} – {pct(s['ci'][1])} | "
                     f"{s['failed_companies']} ({pct(s['upper_company'])}) | {s['failed_episodes']} ({pct(s['upper_episode'])}) |")
    L += ["", "**A szűrő előnye** (szűrő mínusz többi, százalékpont, azonos epizódokon újramintázva; negatív = kevesebb bukó)", "", "| Minta | Különbség | 95%-os határ |", "|---|---|---|"]
    for name, z in samples:
        if z["filter"].any():
            d, (lo, hi) = rate_difference(z, z["filter"])
            L.append(f"| {name} | " + " | ".join([f"{100 * d:+.1f}".replace(".", ","), f"{100 * lo:+.1f} – {100 * hi:+.1f}".replace(".", ",")]) + " |")
    L += ["", "\\* 1998–2012-ben nincs fundamentális adat: a „nagy és erős” szűrő helyett napi 20 millió dolláros forgalom a feltétel. Az epizódok egybeolvadnak a hosszú válságokban.", "",
          "## Egyszerre egy cég", "", "A lista első cége minden jeles napon, amikor szabad a pénz (2013–2026). A felső korlát az ügyleteket függetlennek veszi, ezért inkább kedvező.", "",
          "| Csoport | Ügylet | Sikertelen | 95%-os felső korlát | Átlagos nettó eredmény | 2020 nélkül |", "|---|---|---|---|---|---|"]
    for group, z in (("3 éves szűrő", new[new["filter"]]), ("teljes nagy és erős lista", new)):
        t, w = one_at_a_time(z), one_at_a_time(without_year(z))
        k = int(t["failed"].sum())
        L.append(f"| {group} | {len(t)} | {k} | {pct(cp_upper(k, len(t), .95))} | {pct(t['net'].mean())} | {int(w['failed'].sum())} / {len(w)} |")
    L += ["", "**Kihagyott esetek**", "", "| Ok | 1998–2012 | 2013–2026 |", "|---|---|---|"] + [f"| {k} | {num(u2[k])} | {num(u1[k])} |" for k in u1] + [f"| összes vizsgált eset | {num(n2)} | {num(n1)} |", "",
          "## Amit ez nem bizonyít", "",
          "- **Nincs érintetlen múltbeli adat.** A 3 éves szűrőt a 2013–2026-os bukók átnézése után választottuk, az ott mért előny ezért szépített. Az 1998–2012-es minta azonos irányú, de a hibahatára átlóg a nullán, tehát önmagában nem igazolja. Igazán független próba csak a 2026. december 18. utáni döntésekből jöhet (`HOLDOUT_START`).",
          "- Csak ma is jegyzett cégek szerepelnek; a csődbe mentek hiánya szépít.",
          "- A felső korlátok mutatják, mekkora bukási arányt nem lehet kizárni. Ezek nem előrejelzések."]
    out = HERE / "reports" / "idorendi_validacio.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
