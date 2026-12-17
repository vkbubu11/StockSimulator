"""Összevetés egyszerű alapmodellekkel (publikációhoz). Futtatás: python benchmark.py (a backtest.py és stack.py után; kb. 20 perc)

Ugyanazokon a visszamérési eseteken (815 NASDAQ-részvény, 2013–2026, 6 horizont × 10 célár) és ugyanazzal az
előre haladó kiértékeléssel (2018-tól minden év csak az addig lezárult kimenetekből kalibrálva), mint a modell:
  - Modell (végső): a TimesFM-es szimuláció + az élesben használt végső kalibráció (weights.json "final_prob" módszere)
  - Modell (nyers), Modell GARCH-csal (TimesFM nélkül, végső kalibrációval): ablációk
  - Képlet: zárt képlet geometriai Brown-mozgásra, a forecast napi 63 napos múltbeli volatilitással, drift nélkül
    (martingál); napon belüli elérés = folytonos korlát, záróáras elérés = Broadie–Glasserman–Kou diszkrét korrekció
  - Saját gyakoriság: a részvény saját múltjában milyen gyakran ért el ekkora emelkedést ennyi nap alatt
  - Klimatológia: az adott horizont × célár átlagos gyakorisága a korábbi években
Az alapmodellek ugyanazt a kalibrációt kapják (Platt horizont × volatilitás-csoportonként), hogy a verseny igazságos legyen.
Mutatók: Brier, log-veszteség, Brier-skill a klimatológiához, kalibrációs hiba (ECE), AUC; páros különbség a modellhez
hónapok szerinti blokkos bootstrap hibahatárral és Diebold–Mariano-teszttel (Newey–West, 12 hónapos késleltetés, mert a
legfeljebb 1 éves horizontok átfednek); a 90%-os garantált döntési szabály (SGR+ACI) mindegyik valószínűségen.
Kimenet: data/benchmark.json, benchmark_report.md, data/benchmark_calibration.png.
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.metrics import roc_auc_score

from backtest import KINDS, RESULTS, WF_FROM, brier
from sim import HERE, load_weights
from stack import apply_spec, fit_spec, guaranteed_verdicts, with_state

OUT, REPORT, PLOT = HERE / "data" / "benchmark.json", HERE / "benchmark_report.md", HERE / "data" / "benchmark_calibration.png"
BGK = 0.5826  # Broadie–Glasserman–Kou: a napi (diszkrét) figyelés hatása = a korlát eltolása 0,5826·σ·√(1 nap)-pal
NAMES = {"model": "Modell (végső)", "model_raw": "Modell (nyers)", "garch": "Modell GARCH-csal (TimesFM nélkül)",
         "formula": "Képlet (múltbeli vol.)", "formula_raw": "Képlet, kalibrálatlan", "emp": "Saját múltbeli gyakoriság",
         "clim": "Klimatológia"}


def formula_prob(m, sigma, h, kind):
    """P(a célár elérése) drift nélküli (martingál) geometriai Brown-mozgásnál: b = ln(m), ν = −σ²/2.
    Végén: Φ((−b+νt)/(σ√t)); elérés (tükrözési elv): Φ((−b+νt)/(σ√t)) + e^{2νb/σ²}·Φ((−b−νt)/(σ√t)), ahol e^{2νb/σ²} = 1/m."""
    m, sigma, t = np.asarray(m, float), np.maximum(np.asarray(sigma, float), 1e-4), np.asarray(h, float) / 252
    b, nu, s = np.log(m), -sigma ** 2 / 2, sigma * np.sqrt(t)
    if kind == "end":
        return norm.cdf((-b + nu * t) / s)
    if kind == "touch_close":
        b = b + BGK * sigma * np.sqrt(1 / 252)
    return np.clip(norm.cdf((-b + nu * t) / s) + np.exp(-b) * norm.cdf((-b - nu * t) / s), 0, 1)


def logloss(p, y):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def ece(p, y, bins=10):
    idx = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(p[idx == k].mean() - y[idx == k].mean()) * (idx == k).mean() for k in range(bins) if (idx == k).any()))


def metrics(p, y, clim):
    b = brier(p, y)
    return {"brier": b, "logloss": float(logloss(p, y).mean()), "bss": 1 - b / brier(clim, y), "ece": ece(p, y),
            "auc": float(roc_auc_score(y, p)) if 0 < y.mean() < 1 else None, "n": int(len(y))}


def rel_curve(p, y, bins=10, min_n=200):
    b = np.minimum((p * bins).astype(int), bins - 1)
    return [(float(p[b == k].mean()), float(y[b == k].mean()), int((b == k).sum())) for k in range(bins) if (b == k).sum() >= min_n]


def newey_west_t(x, lag=12):
    x = np.asarray(x, float) - np.mean(x)
    n, v = len(x), np.mean(x ** 2)
    for k in range(1, min(lag, n - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * np.sum(x[k:] * x[:-k]) / n  # 1/n, not 1/(n-k): keeps the estimate non-negative
    return np.sqrt(v / n)


def paired(loss_base, loss_model, months, reps=2000, block=12, seed=0):
    """Átlagos veszteség-különbség (alapmodell − modell; pozitív = a modell jobb), havi blokkos bootstrap 95%-os
    hibahatárral és Diebold–Mariano-teszttel a havi átlagokon (Newey–West)."""
    diff = pd.Series(loss_base - loss_model).groupby(np.asarray(months)).agg(["sum", "size"])
    mean = float(diff["sum"].sum() / diff["size"].sum())
    monthly = (diff["sum"] / diff["size"]).to_numpy()
    se = newey_west_t(monthly)
    t = float(monthly.mean() / se) if se > 0 else np.inf
    rng, n = np.random.default_rng(seed), len(diff)
    s, z = diff["sum"].to_numpy(), diff["size"].to_numpy()
    boots = []
    for _ in range(reps):  # moving blocks of 12 months keep the overlap of long horizons together
        starts = rng.integers(0, n - block + 1, int(np.ceil(n / block)))
        ix = np.concatenate([np.arange(a, a + block) for a in starts])[:n]
        boots.append(s[ix].sum() / z[ix].sum())
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return {"diff": mean, "ci": [float(lo), float(hi)], "dm_t": t, "p": float(2 * norm.sf(abs(t))), "months": int(n)}


def main(limit=None):
    W = load_weights()
    res = pd.read_csv(RESULTS, parse_dates=["date"], keep_default_na=False, na_values=[""])
    key = ["ticker", "date", "h", "mult"]
    garch = res[res["variant"] == "A"][key + [f"p_{k}" for k in KINDS]].rename(columns={f"p_{k}": f"g_{k}" for k in KINDS})
    T = res[res["variant"] == "T"].merge(garch, on=key, how="inner")
    if limit:  # quick check on the first `limit` tickers
        T = T[T["ticker"].isin(sorted(T["ticker"].unique())[:limit])]
    print(f"{len(T)} eset, adatállapot számítása (letöltés + saját gyakoriság)...", flush=True)
    A = with_state(T)
    A["resolved"] = A["date"] + pd.to_timedelta(A["h"] * 7 / 5 + 4, unit="D")
    out, rel = {"created": str(pd.Timestamp.now())[:16], "test_from": f"{WF_FROM}-01-01", "kinds": {}}, {}
    for kind in KINDS:
        pk, yk = f"p_{kind}", f"y_{kind}"
        Ak = A.dropna(subset=[f"emp_{kind}", "rv"]).copy()
        Ak["f_" + kind] = formula_prob(Ak["mult"], Ak["rv"], Ak["h"], kind)
        method = W.get("final_prob", {}).get(kind, {}).get("method", "group")
        preds = []
        for year in range(WF_FROM, int(Ak["date"].dt.year.max()) + 1):
            start = pd.Timestamp(year, 1, 1)
            train, test = Ak[Ak["resolved"] < start], Ak[(Ak["date"] >= start) & (Ak["date"] < pd.Timestamp(year + 1, 1, 1))]
            if len(train) < 5000 or not len(test):
                continue
            cal = lambda col, meth="group": apply_spec(test.assign(**{pk: test[col]}), kind,
                                                       fit_spec(train.assign(**{pk: train[col]}), kind, meth))
            clim = train.groupby(["h", "mult"])[yk].mean()
            preds.append(test.assign(
                p_model=apply_spec(test, kind, fit_spec(train, kind, method)) if method in ("group", "blend") else test[pk],
                p_model_raw=test[pk], p_garch=cal(f"g_{kind}", method if method in ("group", "blend") else "group"),
                p_formula=cal("f_" + kind), p_formula_raw=test["f_" + kind], p_emp=cal(f"emp_{kind}"),
                p_clim=clim.reindex(pd.MultiIndex.from_frame(test[["h", "mult"]])).to_numpy()))
        wf = pd.concat(preds).dropna(subset=["p_clim"])
        y = wf[yk].to_numpy(float)
        months = wf["date"].dt.to_period("M").astype(str).to_numpy()
        periods = {"2018–2026": np.ones(len(wf), bool), "2018–2020": (wf["date"] < "2021").to_numpy(),
                   "2021–2026": (wf["date"] >= "2021").to_numpy()}
        k_out = {"method": method, "n": int(len(wf)), "metrics": {}, "by_h": {}, "paired": {}, "selective": {}}
        for per, m in periods.items():
            k_out["metrics"][per] = {name: metrics(wf[f"p_{name}"].to_numpy()[m], y[m], wf["p_clim"].to_numpy()[m]) for name in NAMES}
        for h, g in wf.groupby("h"):
            k_out["by_h"][str(h)] = {name: brier(g[f"p_{name}"].to_numpy(), g[yk].to_numpy()) for name in NAMES}
        lm = (wf["p_model"].to_numpy() - y) ** 2
        for name in NAMES:
            if name != "model":
                k_out["paired"][name] = {per: paired(((wf[f"p_{name}"].to_numpy() - y) ** 2)[m], lm[m], months[m])
                                         for per, m in periods.items()}
        for name in ("model", "formula", "emp"):  # the same certified 90% decision rule on each probability
            v = guaranteed_verdicts(wf.assign(p_final=wf[f"p_{name}"]), "p_final", yk)
            k_out["selective"][name] = {"coverage": v["val_coverage"], "correct": v["val_correct"], "n": v["val_n"],
                                        "by_size": v["val_correct_by_size"]}
            print(kind, name, "90%-os szabály:", round(v["val_coverage"], 3), round(v["val_correct"] or 0, 3), flush=True)
        rel[kind] = {name: rel_curve(wf[f"p_{name}"].to_numpy(), y) for name in ("model", "formula", "emp", "model_raw")}
        out["kinds"][kind] = k_out
        print(kind, json.dumps({n: round(x["brier"], 5) for n, x in k_out["metrics"]["2018–2026"].items()}), flush=True)
    out["reliability"] = rel
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    write_report(out)
    plot(rel)


def write_report(out):
    L = [f"# Összevetés alapmodellekkel\n\nKészült: {out['created']}. Tesztidőszak: {out['test_from']}-tól, előre haladó "
         "kiértékelés (minden év csak a korábban lezárult kimenetekből kalibrálva). 815 NASDAQ-részvény, 6 horizont × 10 célár.\n"]
    for kind, k in out["kinds"].items():
        L.append(f"\n## {KINDS[kind]} (végső kalibráció: {k['method']}, {k['n']:,} eset)\n")
        for per, ms in k["metrics"].items():
            L.append(f"\n**{per}**\n\n| Módszer | Brier | Log-veszteség | Brier-skill | ECE | AUC |\n|---|---|---|---|---|---|")
            for name, x in ms.items():
                L.append(f"| {NAMES[name]} | {x['brier']:.5f} | {x['logloss']:.4f} | {x['bss']:+.3f} | {x['ece']:.4f} | "
                         f"{x['auc']:.3f} |" if x["auc"] is not None else "| — |")
        L.append("\n**A modell előnye (alapmodell Brier − modell Brier; pozitív = a modell jobb)**\n\n"
                 "| Alapmodell | Időszak | Különbség | 95%-os hibahatár | DM t | p |\n|---|---|---|---|---|---|")
        for name, pers in k["paired"].items():
            for per, x in pers.items():
                L.append(f"| {NAMES[name]} | {per} | {x['diff']:+.5f} | [{x['ci'][0]:+.5f}, {x['ci'][1]:+.5f}] | {x['dm_t']:.2f} | {x['p']:.3g} |")
        L.append("\n**Brier horizontonként (2018–2026)**\n\n| Horizont (nap) | " + " | ".join(NAMES.values()) + " |\n|" + "---|" * (len(NAMES) + 1))
        for h, x in k["by_h"].items():
            L.append(f"| {h} | " + " | ".join(f"{x[n]:.5f}" for n in NAMES) + " |")
        L.append("\n**90%-os garantált döntési szabály (SGR+ACI, 2023-tól negyedévente előre haladva)**\n\n"
                 "| Valószínűség | Megválaszolt | Helyes | Esetek |\n|---|---|---|---|")
        for name, x in k["selective"].items():
            L.append(f"| {NAMES[name]} | {x['coverage']:.1%} | {(x['correct'] or 0):.1%} | {x['n']:,} |")
    L.append("\nKorlátok: csak ma is jegyzett cégek (túlélési torzítás); a modell fejlesztése közben a teljes időszakot "
             "többször megnéztük; a kalibrált jelzés-súlyok a teljes mintán készültek (enyhe előretekintés a driftben).\n")
    REPORT.write_text("\n".join(L), encoding="utf-8")


def plot(rel):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(rel), figsize=(5 * len(rel), 4.6), sharey=True)
    for ax, (kind, d) in zip(np.atleast_1d(axes), rel.items()):
        ax.plot([0, 1], [0, 1], color="#999", lw=1, ls="--")
        for name, color in (("model", "#d62728"), ("formula", "#1f77b4"), ("emp", "#2ca02c"), ("model_raw", "#ff7f0e")):
            pts = np.array(d[name])
            ax.plot(pts[:, 0], pts[:, 1], marker="o", ms=4, color=color, label=NAMES[name])
        ax.set_title(KINDS[kind])
        ax.set_xlabel("Becsült valószínűség")
    np.atleast_1d(axes)[0].set_ylabel("Tényleges gyakoriság")
    np.atleast_1d(axes)[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOT, dpi=130)


if __name__ == "__main__":
    import sys
    main(int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None)
