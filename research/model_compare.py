"""Gépi modellek a mostani szabály ellen, azonos ajánlásszámmal -> reports/modell_osszevetes.md
Előtte: python research/universe_cases.py --price-proxy és python -m data_pipeline.training data data/training-v1 (#33)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from data_pipeline.training import splits
from risk.models import SETTINGS, fit, load, save, score
from sim import HERE
from strategy.config import StrategyConfig
from validation.calibration import brier, platt
from validation.holdout import FROZEN, outcomes
from validation.metrics import failure_summary, one_at_a_time
from validation.splits import HOLDOUT_START, episodes

D, FIRST_YEAR = HERE / "data", 2016


def pool(folder):
    """Jeles napi, volatilis, likvid jelöltek a #33 mintájából, a szabályhoz szükséges 3 éves árváltozással és cégértékkel."""
    x, y = pd.read_parquet(folder / "features.parquet"), pd.read_parquet(folder / "labels.parquet")
    d = x.join(y[["deadline", "known", "status", "loss20"]])
    d = d[(d["vix"] >= FROZEN.min_vix) & (d["rv"] >= FROZEN.min_volatility) & (d["dv"] >= FROZEN.min_daily_turnover)].copy()
    d["ticker"] = d["ticker"].astype(str)
    ret = []
    for name, part in (("prices_9813", d["day"].dt.year < 2013), ("prices_all", d["day"].dt.year >= 2013)):
        c = pd.read_parquet(D / f"{name}.parquet", columns=None)["Close"].astype(float)
        c = c.loc[c.index < HOLDOUT_START]
        r = (c / c.shift(756) - 1).stack().rename("ret3y")
        ret.append(d[part].join(r, on=["day", "ticker"])["ret3y"])
    d["ret3y"] = pd.concat(ret)
    s = pd.read_parquet(D / "fund_scores.parquet").sort_values("date")
    m = pd.merge_asof(d[["day", "ticker"]].reset_index().sort_values("day").astype({"day": "datetime64[ns]"}), s[["date", "ticker", "mc"]].astype({"date": "datetime64[ns]"}),
                      left_on="day", right_on="date", by="ticker", tolerance=pd.Timedelta(days=40)).set_index("index")
    d["mc"] = m["mc"]
    d["rule"] = (d["rank"] >= FROZEN.min_fund_rank) & (d["mc"] >= FROZEN.min_market_cap) & (d["ret3y"] <= 0)
    d["strong"] = (d["rank"] >= FROZEN.min_fund_rank) & (d["mc"] >= FROZEN.min_market_cap)
    return d


def forecasts(d):
    """Évente, csak a tesztév előtt lezárult ismert esetekből tanítva; a kalibráló blokk Platt-skálázza a pontszámot."""
    p = pd.DataFrame(np.nan, d.index, list(SETTINGS))
    for year, train, cal, test in splits(d, FIRST_YEAR):
        test = ((d["day"].dt.year == year) & (d["deadline"] < HOLDOUT_START)).to_numpy()  # every finished candidate of the year, known or not: a choice may not depend on the outcome
        if not test.any():
            continue
        w = 1 / d.groupby("day")["ticker"].transform("size").to_numpy()
        for kind in SETTINGS:
            model = fit(kind, d[train], d.loc[train, "status"] == "target", w[train] / w[train].mean())
            p.loc[test, kind] = platt(score(model, d[cal]), d.loc[cal, "status"] == "target")(score(model, d[test]))
            last = model
    return p, last


def pick(d, order, allowed=None):
    """A nap első helyezettje a megadott sorrend szerint (holtverseny: ticker)."""
    z = d if allowed is None else d[allowed]
    return z.assign(o=order).sort_values(["day", "o", "ticker"], ascending=[True, False, True]).groupby("day").head(1)


def paired(a, b, reps=4000):
    """Sikertelen arány különbsége (a mínusz b) ugyanazokon a napokon, epizódonkénti bootstrap."""
    j = a[["day", "failed"]].merge(b[["day", "failed"]], on="day", suffixes=("_a", "_b"))
    g = j.assign(e=episodes(j["day"]), d=j["failed_a"].astype(float) - j["failed_b"].astype(float)).groupby("e")["d"].agg(["sum", "size"]).to_numpy(float)
    t = g[np.random.default_rng(0).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    return g[:, 0].sum() / g[:, 1].sum(), *np.quantile(t[:, 0] / t[:, 1], [.025, .975])


def sequence(o):
    """Egyszerre egy cég a teljes választott soron: az ismeretlen kimenetű vétel bukónak számít, és a határidejéig leköti a pénzt."""
    return one_at_a_time(o.assign(failed=o["failed"].astype(bool) | ~o["known"].astype(bool)))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pool(D / "training-v1")
    p, last = forecasts(d)
    t = d[p["logistic"].notna()].join(p)
    rule_days = set(t.loc[t["rule"], "day"])
    choices = {"mostani szabály (3 éves szűrő, legerősebb cég)": pick(t[t["rule"]], t.loc[t["rule"], "rank"]),
               "logisztikus regresszió a teljes körből": pick(t[t["day"].isin(rule_days)], t.loc[t["day"].isin(rule_days), "logistic"]),
               "döntési fák a teljes körből": pick(t[t["day"].isin(rule_days)], t.loc[t["day"].isin(rule_days), "trees"]),
               "logisztikus regresszió a nagy és erős cégek közül": pick(t[t["strong"] & t["day"].isin(rule_days)], t.loc[t["strong"] & t["day"].isin(rule_days), "logistic"]),
               "döntési fák a nagy és erős cégek közül": pick(t[t["strong"] & t["day"].isin(rule_days)], t.loc[t["strong"] & t["day"].isin(rule_days), "trees"])}
    prices = pd.read_parquet(D / "prices_all.parquet")
    prices = prices.loc[(prices.index < HOLDOUT_START) & prices["Close"]["SPY"].notna()]
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    L = ["# A nettó +10%-os cél: gépi modellek a mostani szabály ellen", "", "Készíti: `python research/model_compare.py`, a #33 tanítómintájából. Csak jeles napok (VIX ≥ 24,5), volatilitás ≥ 80%, forgalom ≥ 1M USD. "
         f"Tesztévek {FIRST_YEAR}–2026: minden év modellje csak a korábban lezárult esetekből tanul (`data_pipeline.training.splits`), a kalibráló blokk Platt-skálázással ad valószínűséget. A 2026-12-18 utáni időszakot nem érinti.", "",
         f"**Azonos ajánlásszám:** minden módszer ugyanazokon a napokon választ egy céget, amelyeken a mostani szabálynak volt jelöltje ({len(rule_days)} nap).", "",
         "| Módszer | Vétel | Ismeretlen | Elérte a célt | 95%-os határ | −20% előbb | Brier | Átlagos nettó | Bukós epizód (felső korlát) | Egyszerre egy cég: bukó, ismeretlennel / ügylet | Bukó-különbség a szabályhoz, azonos napokon (95%) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    pts = lambda v: f"{100 * v:+.1f}".replace(".", ",")
    base = None
    for name, c in choices.items():
        o = outcomes(c[["ticker", "rank", "ret3y", "day"]].assign(filter=True).reset_index(drop=True), prices, prices.index)
        k = o[o["known"].astype(bool)].astype({"failed": bool})
        s, q = failure_summary(k), sequence(o)
        prob = c["logistic" if "logisztikus" in name else "trees"].to_numpy()[o["known"].to_numpy(bool)] if "szabály" not in name else None
        L.append(f"| {name} | {len(o)} | {int((~o['known'].astype(bool)).sum())} | {pct(1 - s['rate'])} | {pct(1 - s['ci'][1])} – {pct(1 - s['ci'][0])} | {pct((k['first20'] == 'loss_first').mean())} | "
                 + ("–" if prob is None else f"{brier(prob, ~k['failed']):.3f}".replace(".", ",")) + f" | {pct(k['net'].mean())} | {s['failed_episodes']} / {s['episodes']} ({pct(s['upper_episode'])}) | {int(q['failed'].sum())} / {len(q)} | " + ("–" if base is None else "{} ({} – {})".format(*map(pts, paired(k, base)))) + " |")
        base = k if base is None else base
    known = t[t["known"]]
    pending = int(((d["day"].dt.year >= FIRST_YEAR) & (d["deadline"] >= HOLDOUT_START)).sum())
    L += ["", f"A még nyitott esetek ({pending:,}; határidejük 2026-12-18 utáni) kimaradnak. Az ismeretlen kimenetű választás a választáskor benne van; az egymás utáni sorban bukónak számít, és a határidejéig leköti a pénzt.".replace(",", " ", 1)]
    L += ["", "**Kalibráció a teljes tesztkörben** (minden jelölt, nem csak a választott):", "", "| Modell | Eset | Becsült átlag | Tényleges | Brier |", "|---|---|---|---|---|"]
    for kind, name in (("logistic", "logisztikus regresszió"), ("trees", "döntési fák")):
        L.append(f"| {name} | {len(known):,} | {pct(known[kind].mean())} | {pct((known['status'] == 'target').mean())} | ".replace(",", " ", 1) + f"{brier(known[kind], known['status'] == 'target'):.4f} |".replace(".", ","))
    L += ["", "**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)", "",
          "1. **Egyik modell sem jobb bizonyíthatóan a mostani szabálynál;** a legjobb (döntési fák a nagy és erős cégek közül) ugyanannyi vétellel 1 bukót adott 25 egymás utáni ügyletből, átlagosan 8,5%-ot a szabály 10,0%-ával szemben.",
          "2. **A szabály itt előnyben van:** a 3 éves szűrőt ugyanezekből az évekből, a bukók ismeretében választottuk, a modellek viszont évente csak a múltból tanultak. A független NYSE-próbán (#12) a szabály maga sem igazolódott.",
          "3. **A modellek valószínűsége közel kalibrált** (becsült 92–93%, tényleges 90%), de túl optimisták, és a különbségeket a jelöltek közt nem választják szét jobban, mint a fundamentális rangsor. A #41-ben ezért a kalibrációt külön kell kezelni.", ""]
    path = D / "model_compare_trees.joblib"
    save(last, path)
    assert np.allclose(score(load(path), t), score(last, t)), "the reloaded model must give the same answers"
    L += ["", f"**Futtatási beállítások:** {SETTINGS}. A mentett modell visszatöltése azonos becslést ad (ellenőrizve: `{path.name}`, a repóba nem kerül)."]
    out = HERE / "reports" / "modell_osszevetes.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
