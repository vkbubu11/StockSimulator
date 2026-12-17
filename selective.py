"""Garantált hibakorlátú határozott válaszok.

1. Szelektív döntés garantált kockázattal (Geifman & El-Yaniv, NeurIPS 2017, "SGR"): a küszöb az a legkisebb
   (legtöbb kérdést lefedő) érték, amelynél a megválaszolt kérdések hibaarányának egyoldali Clopper–Pearson felső
   korlátja (1 − δ bizonyossággal, a vizsgált küszöbökre Bonferroni-korrigálva) legfeljebb α. Mivel az előrejelzések
   nem függetlenek (ugyanazon a napon sok részvény együtt mozog), a mintaméretet a dátum szerinti klaszterezésből
   becsült tervezési hatással (Kish-féle design effect) csökkentjük.
2. Adaptív konform igazítás (Gibbs & Candès 2021, ACI): a célhibát (α) havonta a már lezárult kimenetek alapján
   igazítja: α ← α + γ·(cél − mért hiba). Ha a határozott válaszok a valóságban gyakrabban tévednek, szigorít,
   ha ritkábban, enged; így rezsimváltás után is a céltól függ a hosszú távú találati arány.
"""
import numpy as np
import pandas as pd
from scipy.stats import beta as _beta

GRID = np.round(np.arange(0.50, 1.0, 0.01), 2)


def cp_upper(k, n, conf):
    """Egyoldali Clopper–Pearson felső korlát a hibaarányra (k hiba n esetből)."""
    if n <= 0:
        return 1.0
    return 1.0 if k >= n else float(_beta.ppf(conf, k + 1, n - k))


def design_effect(err, codes):
    """Kish-féle tervezési hatás: az egyazon napon hozott (együtt mozgó) előrejelzések hibaarányának szórása a
    független esethez képest. codes: egész klaszterkódok (pl. pd.factorize(dátum))."""
    n = len(err)
    p = err.mean() if n else 0.0
    if n < 2 or p in (0.0, 1.0):
        return 1.0
    s, c = np.bincount(codes, weights=err), np.bincount(codes)
    var_cl = float(((s - p * c) ** 2).sum()) / n**2
    return max(1.0, var_cl / (p * (1 - p) / n))


def sgr_threshold(p, y, side, alpha, delta=0.05, clusters=None, min_n=30):
    """A legtöbb kérdést lefedő küszöb, amelyre a hibaarány felső korlátja ≤ alpha (1 − delta bizonyossággal).
    side="yes": válasz ELÉRI, ha p ≥ küszöb (hiba: y = 0); side="no": NEM ÉRI EL, ha p ≤ 1 − küszöb (hiba: y = 1).
    Vissza: (küszöb vagy None, a korlát, a megválaszolt esetek száma)."""
    p, y = np.asarray(p, float), np.asarray(y, int)
    codes = np.zeros(len(p), int) if clusters is None else pd.factorize(np.asarray(clusters))[0]
    conf = 1 - delta / len(GRID)  # Bonferroni over the thresholds tried
    for t in GRID:  # ascending: the first that passes covers the most questions
        m = p >= t if side == "yes" else p <= 1 - t
        n = int(m.sum())
        if n < min_n:
            continue
        err = (y[m] == 0) if side == "yes" else (y[m] == 1)
        n_eff = n / design_effect(err.astype(float), codes[m])
        bound = cp_upper(err.mean() * n_eff, n_eff, conf)
        if bound <= alpha:
            return (float(t) if side == "yes" else round(float(1 - t), 2)), bound, n
    return None, None, 0


def cell_thresholds(d, pcol, ycol, keys, alpha, delta=0.05):
    """Csoportonkénti (keys) SGR-küszöbök: {kulcs: {"yes_from", "no_until", "yes_bound", "no_bound"}}."""
    out = {}
    for k, g in d.groupby(keys):
        c = {}
        for side, key in (("yes", "yes_from"), ("no", "no_until")):
            t, b, n = sgr_threshold(g[pcol], g[ycol], side, alpha, delta, g["date"].to_numpy())
            c[key], c[f"{side}_bound"], c[f"{side}_n"] = t, b, n
        out["|".join(str(int(x)) for x in (k if isinstance(k, tuple) else (k,)))] = c
    return out


def answer(p, c):
    """1 = ELÉRI, 0 = NEM ÉRI EL, -1 = nem dönthető el."""
    if c.get("yes_from") is not None and p >= c["yes_from"]:
        return 1
    if c.get("no_until") is not None and p <= c["no_until"]:
        return 0
    return -1


def aci_walk(d, pcol, ycol, keys, start, target=0.10, gammas=(0.0, 0.005, 0.02), delta=0.05):
    """Hónapról hónapra előre haladó kiértékelés `start`-tól: minden hónap küszöbeit csak az addig lezárult
    kimenetekből számolja (SGR), az ACI pedig a célhibát a már lezárult határozott válaszok hibája szerint igazítja.
    Vissza: γ-nként a megválaszolt arány, a helyes arány és a célhiba-pálya."""
    months = pd.period_range(start, d["date"].max(), freq="Q")  # thresholds refreshed quarterly
    res = {}
    for gamma in gammas:
        alpha, path, given = target, [], []
        for m in months:
            t0 = m.start_time
            known = d[d["resolved"] < t0]
            cells = cell_thresholds(known, pcol, ycol, keys, alpha, delta)
            now = d[(d["date"] >= t0) & (d["date"] < m.end_time)]
            key = now[keys].astype(int).astype(str).agg("|".join, axis=1) if len(now) else []
            ans = np.array([answer(p, cells.get(k, {})) for p, k in zip(now[pcol], key)]) if len(now) else np.array([])
            given.append(now.assign(_ans=ans, _month=str(m)))
            # feedback: definite answers already resolved by the start of next month
            done = pd.concat(given)
            done = done[(done["_ans"] >= 0) & (done["resolved"] < m.end_time)]
            err = float((done["_ans"] != done[ycol]).mean()) if len(done) else target
            alpha = float(np.clip(alpha + gamma * (target - err), 0.01, 0.2)) if gamma else alpha
            path.append(alpha)
        g = pd.concat(given)
        a = g[g["_ans"] >= 0]
        res[str(gamma)] = {"coverage": float(len(a) / len(g)) if len(g) else 0.0,
                           "correct": float((a["_ans"] == a[ycol]).mean()) if len(a) else None,
                           "alpha_end": path[-1] if path else target, "n": int(len(g)), "answered": a}
    return res
