"""A vétel kihagyásának végső vizsgálata (#42), a #42-ben előre rögzített feltételekkel -> reports/vegso_szabaly.md
Előtte: a #33 tanítómintája (data/training-v1) és python research/event_data.py (#40)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from data_pipeline.regimes import indicators, states
from model_compare import pick, pool, sequence
from risk.events import features
from sim import HERE
from validation.holdout import FROZEN_ID, lower_bound, outcomes
from validation.splits import HOLDOUT_START, episodes

D = HERE / "data"
MAX_LOST_DAYS = .2
CANDIDATES = {"K1": ("visszavont beszámoló (4.02), 252 nap", lambda E, r: E["non_reliance_252"] > 0),
              "K2": ("részvénykibocsátási dokumentum, 63 nap", lambda E, r: E["offering_63"] > 0),
              "K3": ("„weak” piaci állapot (#37)", lambda E, r: r == "weak")}


def failed(d):
    """Not the net target within 6 months; an unknown outcome counts as a failure."""
    return ~(d["known"].astype(bool) & (d["status"] == "target"))


def kept_vs_all(d, excluded, reps=4000):
    """Failure rate of the kept candidates minus that of all candidates, with a whole-episode bootstrap."""
    f = failed(d).astype(float)
    g = pd.DataFrame({"e": episodes(d["day"]), "fk": f * ~excluded, "nk": (~excluded).astype(float), "fa": f, "na": 1.}).groupby("e").sum().to_numpy()
    t = g[np.random.default_rng(42).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    def diff(s):  # NaN when a draw keeps no candidate: too little data for a bound
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(s[..., 1] > 0, s[..., 0] / s[..., 1], np.nan) - s[..., 2] / s[..., 3]
    v = diff(t)
    return float(diff(g.sum(axis=0))), *((np.nan, np.nan) if np.isnan(v).any() else np.quantile(v, [.025, .975]))


def lost_days(d, excluded):
    """Share of the rule's recommendation days on which no rule candidate is left."""
    r = d["rule"].astype(bool)
    return 1 - d.loc[r & ~excluded, "day"].nunique() / d.loc[r, "day"].nunique()


def adopt(diff, high, lost, added_failures):
    """NaN (too little data) never adopts."""
    return bool(diff < 0 and high < 0 and lost <= MAX_LOST_DAYS and added_failures <= 0)


def trades(c, prices):
    """The rule's one-company sequence; each era with its own price file."""
    if c.empty:
        return pd.DataFrame(columns=["day", "ticker", "rank", "known", "failed", "net", "exit_day"])
    parts = [outcomes(z[["ticker", "rank", "day"]].reset_index(drop=True), p, p.index) for z, p in ((c[c["day"].dt.year < 2013], prices[0]), (c[c["day"].dt.year >= 2013], prices[1])) if len(z)]
    return sequence(pd.concat(parts, ignore_index=True))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pool(D / "training-v1")
    index = pd.read_parquet(D / "macro.parquet")["^GSPC"].dropna()
    d = d[(d["deadline"] < HOLDOUT_START) & d["day"].isin(index.index)].copy()
    E = features(d, pd.read_parquet(D / "sec_events.parquet"), pd.DataFrame(columns=["date", "ticker", "n", "sent_sum"]), index.index)
    prices = [pd.read_parquet(D / "prices_9813.parquet"), pd.read_parquet(D / "prices_all.parquet")]
    prices[1] = prices[1].loc[prices[1].index < HOLDOUT_START]
    values = pd.concat([indicators(index, p["Close"][[s for s in p["Close"] if not s.startswith("^") and s not in ("SPY", "IWM")]]).pipe(lambda v, e=e: v[(v.index.year < 2013) == e])
                        for p, e in ((prices[0], True), (prices[1], False))])
    labels = pd.read_parquet(D / "training-v1" / "labels.parquet")
    regime = d["day"].map(states(values, labels)).fillna("unknown")
    s = d["strong"].astype(bool)
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    pts = lambda v: f"{100 * v:+.1f}".replace(".", ",")
    base = trades(pick(d[d["rule"]], d.loc[d["rule"], "rank"]), prices)
    L = ["# A végleges vételi szabály (#42)", "", "Készíti: `python research/final_rule.py`. A vizsgált jelölteket és az elfogadás feltételét a mérés előtt rögzítettük a #42-ben. "
         f"Fejlesztési minta: a 2026-12-18 előtt lezárult jeles napi esetek ({d['day'].min():%Y}–{d['day'].max():%Y}). Az ismeretlen kimenet sikertelennek számít.", "",
         "**(a) Nagy és erős jelöltek** (rang ≥ 0,7, cégérték ≥ 2 Mrd USD): " + f"{s.sum():,}".replace(",", " ") + f" eset, sikertelen {pct(failed(d[s]).mean())}.", "",
         "| Jelölt | Kizárt eset | Kizártak sikertelen | Megtartottak sikertelen | Különbség a mostanihoz (95%) | Elvesztett ajánlási nap | Egyszerre egy cég: ügylet, bukó, átlagos nettó | Elfogadva |", "|---|---|---|---|---|---|---|---|",
         f"| nincs kizárás (`FROZEN`) | 0 | – | {pct(failed(d[s]).mean())} | – | – | {len(base)}, {int(base['failed'].sum())}, {pct(base['net'].mean())} | – |"]
    chosen = []
    for key, (name, rule) in CANDIDATES.items():
        x = rule(E, regime).fillna(False).astype(bool)
        v, lo, hi = kept_vs_all(d[s], x[s])
        lost = lost_days(d, x)
        q = trades(pick(d[d["rule"] & ~x], d.loc[d["rule"] & ~x, "rank"]), prices)
        ok = adopt(v, hi, lost, int(q["failed"].sum()) - int(base["failed"].sum()))
        chosen += [key] if ok else []
        L.append(f"| {key}: {name} | {int(x[s].sum())} | {pct(failed(d[s & x]).mean()) if (s & x).any() else '–'} | {pct(failed(d[s & ~x]).mean())} | {pts(v)} ({pts(lo)} – {pts(hi)}) | {pct(lost)} | {len(q)}, {int(q['failed'].sum())}, {pct(q['net'].mean())} | {'igen' if ok else 'nem'} |")
    L += ["", f"Elfogadás: a különbség és a 95%-os felső határa is 0 alatt, legfeljebb {pct(MAX_LOST_DAYS)} elvesztett ajánlási nap, és nem nő a bukók száma az egymás utáni sorban.", "",
          "## Döntés", "", (f"**Elfogadott kizárás: {', '.join(chosen)}.** Mielőtt a program más céget venne, a felhasználó dönt róla." if chosen else
          f"**Egyik jelölt sem felelt meg, ezért a végleges szabály a `FROZEN` változatlanul** (azonosító `{FROZEN_ID[:12]}…`). A modellbecslés nem választ: a #41 szerint a célár-becslés nem rangsorol, a veszteségbecslés sem. A #44 ezzel a szabállyal indul."), "",
          "**Kalibráció:** a végleges szabály nem ad modellbecslést, csak választ. A választásai a fejlesztési mintán mind elérték a célt, de ez torzított, mert a 3 éves szűrőt ezen a mintán választottuk. "
          f"Az egyetlen független adat a #12 NYSE-próbája: 12/14 ügylet érte el a célt, a 95%-os alsó határ {pct(lower_bound(12, 14))}, vagyis a 90%-os cél nem igazolt. Ezt a programnak továbbra is ki kell írnia.", "",
          "**Rögzítés a végső teszt előtt:** a szabály beállításai a `validation.holdout.FROZEN`-ben vannak, azonosítójuk `FROZEN_ID`. A napi futás (`paper.runner`) ettől eltérő beállítással nem indul. "
          "A #44 előretekintő ablakát a #42 beolvasztó commitjára kell kiszámítani (`validation.prospective.freeze(sha, időpont)`).", ""]
    out = HERE / "reports" / "vegso_szabaly.md"
    out.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
