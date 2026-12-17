"""Melyik céget vegyük, és mikor ne vegyünk semmit? -> reports/rangsor_es_kihagyas.md
Előtte: python research/downside_cases.py és python research/ranking_sim.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from risk.ranking import choose_threshold, group, group_rate, logistic
from sim import HERE
from strategy.config import StrategyConfig
from strategy.execution import trade_dates
from validation.calibration import brier, day_picks, judge, platt, reliability
from validation.splits import HOLDOUT_START, episodes, walk_forward

D, FIRST_YEAR, GRID = HERE / "data", 2017, (.8, .85, .9, .95)
SIMULATED = ("garch", "tfm")  # exploratory: weights.json was calibrated on the whole past
NAMES = {"group": "csoportgyakoriság", "logistic": "logisztikus regresszió", "garch": "szimuláció (GARCH)", "tfm": "szimuláció (TimesFM)"}


def signal_days(vix):
    """Minden jeles nap a tesztévekben, amelynek a teljes ablaka a holdout előtt véget ér; független a jelöltektől és a kimenetüktől."""
    full = vix.index.union(pd.bdate_range(vix.index[-1] + pd.Timedelta(days=1), periods=200))
    days = vix.index[(vix >= StrategyConfig().min_vix) & (vix.index >= pd.Timestamp(FIRST_YEAR, 1, 1))]
    return pd.DatetimeIndex([x for x in days if trade_dates(x, full, StrategyConfig())[1] < HOLDOUT_START])


def predictions(d):
    """Minden tesztév esélyei; minden lépés csak a tesztév előtt lezárult, ismert kimenetű eseteket látja."""
    p = pd.DataFrame(np.nan, d.index, list(NAMES))
    known = d["known"].to_numpy()
    for year, train, cal, test in walk_forward(d["day"], d["deadline"], FIRST_YEAR):
        past, new = (train | cal) & known, test & d["strong"].to_numpy()
        if not new.any():
            continue
        p.loc[new, "group"] = group_rate(d[past], d[new])
        p.loc[new, "logistic"] = logistic(d[train & known], d[cal & known], d[new])
        for k in SIMULATED:
            c, t = past & d[k].notna().to_numpy(), new & d[k].notna().to_numpy()
            p.loc[t, k] = platt(d.loc[c, k], ~d.loc[c, "failed"])(d.loc[t, k])
    return p


def paired(d, a, b, reps=4000):
    """Brier(a) − Brier(b), epizódonkénti bootstrap."""
    y = (~d["failed"]).astype(float)
    g = pd.DataFrame({"e": episodes(d["day"]), "v": (a - y) ** 2 - (b - y) ** 2, "n": 1.}).groupby("e").sum().to_numpy()
    t = g[np.random.default_rng(0).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    return g[:, 0].sum() / g[:, 1].sum(), *np.quantile(t[:, 0] / t[:, 1], [.025, .975])


def walk_threshold(c, p):
    """Évente választott küszöb: csak a tesztév előtt lezárult saját előrejelzésekből."""
    keep, used = [], {}
    for year in sorted(set(c["day"].dt.year)):
        start = pd.Timestamp(year, 1, 1)
        past = c[c["deadline"] < start]
        t = choose_threshold(past, p[past.index])
        now = c[c["day"].dt.year == year]
        used[year] = t
        keep.append(day_picks(now, p[now.index], t))
    return pd.concat(keep), used


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_parquet(D / "downside_cases.parquet")
    d = d[d["signal"]].reset_index(drop=True)
    vix = pd.read_parquet(D / "macro.parquet")["^VIX"].dropna()
    d["vix"] = d["day"].map(vix)
    d = d.merge(pd.read_parquet(D / "ranking_sim.parquet"), on=["day", "ticker"], how="left")
    p = predictions(d)
    c = d[p["group"].notna()]
    p = p.loc[c.index]
    days = signal_days(vix)
    blind = {k: int(p[k].isna().sum()) for k in SIMULATED}
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    num = lambda v, k=4: f"{v:+.{k}f}".replace(".", ",")
    both = c[c["known"] & p[list(NAMES)].notna().all(axis=1)]
    L = ["# Melyik céget vegyük, és mikor ne vegyünk semmit?", "", "Készíti: `python research/downside_cases.py`, `python research/ranking_sim.py`, `python research/ranking_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md).", "",
         f"Jeles napok, nagy és erős cégek, nettó +10% 6 naptári hónap alatt. Tesztévek {FIRST_YEAR}–2026, {len(days)} jeles nap; minden becslés és küszöb csak korábban lezárult esetekből készült.", "",
         "**Következtetés** (kézzel írt, a 2026-12-17-i futás alapján)", "",
         "1. **A mostani szabály marad:** a 3 éves szűrőn átmenő legerősebb cég, és ha nincs ilyen, nincs vétel. A jeles napok kb. 60%-án volt mit venni; egyszerre egy céggel 19 ügyletből 0 bukott.",
         "2. **Egyik modell küszöbe sem ad nála jobbat.** A szimulációnál és a logisztikus regressziónál a magasabb becsült esély nem jelentett biztosabb céget. A szimuláció eredménye csak feltáró, mert a súlyait a teljes múlton kalibráltuk.",
         "3. **A TimesFM többletértéke hat hónapon nem bizonyított:** a javulás kicsi, és a hibahatára átlóg a nullán. Ez is feltáró eredmény.",
         "4. **Korlát:** a 3 éves szűrőt utólag, a bukók ismeretében választottuk. Amikor a program évente, csak a múltból választhatott küszöböt, 21 ügyletből 3 bukott. A jövőbeli bukási arányt ezekből nem tudjuk megmondani; 19 ügyletnél a 95%-os felső korlát 14,6%.", "",
         "## Melyik becslés a pontosabb?", "", f"Ugyanaz az {len(both):,} eset ({both['ticker'].nunique()} cég, {len(set(episodes(both['day'])))} epizód), tényleges célárelérés {pct(1 - both['failed'].mean())}.".replace(",", " ", 1), "",
         "| Becslés | Átlagos becsült esély | Brier | Különbség a csoportgyakorisághoz (95%) |", "|---|---|---|---|"]
    for k, name in NAMES.items():
        name += " †" if k in SIMULATED else ""
        q = p.loc[both.index, k]
        diff = "–" if k == "group" else "{} ({} – {})".format(*map(num, paired(both, q, p.loc[both.index, "group"])))
        L.append(f"| {name} | {pct(q.mean())} | {brier(q, ~both['failed']):.4f} | ".replace(".", ",") + f"{diff} |")
    t = paired(both, p.loc[both.index, "tfm"], p.loc[both.index, "garch"])
    late = both[both["day"] >= "2023"]
    t2 = paired(late, p.loc[late.index, "tfm"], p.loc[late.index, "garch"])
    L += ["", "† Feltáró eredmény, nem tisztán időrendi: a szimuláció súlyait (`weights.json`) a teljes múlton, a tesztéveket is látva kalibráltuk. Ez a szimulációnak kedvez; jobb eredményt ezekből nem szabad bizonyítéknak venni.", "",
          "**A TimesFM többletértéke a hat hónapos célon** (Brier TimesFM mínusz GARCH; negatív = a TimesFM jobb): " + "{} ({} – {})".format(*map(num, t)) + f"; csak 2023 óta, {len(late)} eset: " + "{} ({} – {})".format(*map(num, t2)) + ".", "",
          "### Becsült és tényleges arány", "", "| Becslés | Sáv | Eset | Becsült | Tényleges |", "|---|---|---|---|---|"]
    for k, name in NAMES.items():
        for band, r in reliability(p.loc[both.index, k], ~both["failed"]).iterrows():
            L.append(f"| {name} | {pct(band.left)} – {pct(min(band.right, 1))} | {int(r['n'])} | {pct(r['predicted'])} | {pct(r['actual'])} |")
    head = ["| Szabály | Küszöb | Jeles napok, amikor van vétel | Ismeretlen kimenet | Cég / epizód | Elérte a célt (95%) | Brier | Átlagos nettó | Egymás utáni ügylet: bukó / összes | Átlagos nettó / ügylet | Legnagyobb közbenső esés |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    L += ["", "## Mi történik, ha csak a küszöb felett veszünk?", "", "Naponta egy cég: a legnagyobb esélyű, ha eléri a küszöböt; különben nincs vétel. Az „egymás utáni ügylet” az egyszerre egy céges használat.", "",
          *head]

    def row(name, threshold, picks, scored=True):
        r = judge(picks, days)
        if "hit" not in r:
            L.append(f"| {name} | {threshold} | {pct(r['coverage'])} | {r['unknown']} | – | nincs vétel | – | – | – | – | – |")
            return
        L.append(f"| {name} | {threshold} | {pct(r['coverage'])} | {r['unknown']} | {r['companies']} / {r['episodes']} | {pct(r['hit'])} ({pct(r['ci'][0])} – {pct(r['ci'][1])}) | " + (f"{r['brier']:.3f}".replace(".", ",") if scored else "–")
                 + f" | {pct(r['net'])} | {r['trades_failed']} / {r['trades']} | {pct(r['trade_net'])} | {pct(r['worst_drop'])} |")
    ones = pd.Series(1., c.index)
    row("a lista első cége, 3 éves szűrő nélkül", "–", day_picks(c, ones, .5), False)
    row("**mostani szabály** (3 éves szűrő, legerősebb cég)", "–", day_picks(c, ones.where(group(c) == 2, 0.), .5), False)
    for k, name in NAMES.items():
        if k == SIMULATED[0]:
            L += ["", "### Feltáró: ugyanez a szimulációval †", "", *head]
        for x in GRID:
            row(name, pct(x), day_picks(c, p[k], x))
        picks, used = walk_threshold(c, p[k])
        row(name, "évente, múltból választva*", picks)
    L += ["", f"Szimuláció nélküli jelölt (túl rövid ármúlt): {blind['garch']} GARCH, {blind['tfm']} TimesFM; ezeket a szimulációs szabály nem választhatja.", "", "\\* A legkisebb küszöb, amelynél a korábban lezárult napi választások legalább 95%-a célba ért, legalább 20 napból; ha nincs ilyen, abban az évben nincs vétel."]
    text = "\n".join(L)
    out = HERE / "reports" / "rangsor_es_kihagyas.md"
    out.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
