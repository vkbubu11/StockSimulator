"""Fundamentális pontszám a SEC-nek beadott negyedéves számokból (build_fundamentals.py), csak a beadás napjától ismertként.

A pontszám 8 jel átlagos rangsora (0 = leggyengébb, 1 = legerősebb cég az adott napon). A jeleket a 2013–2020-as évek
választották ki 24 jelölt közül (fundamental_study.py), előjelüket a szakirodalom adja:
  bevételmeglepetés, bruttó nyereség / eszközök, negyedéves ROE, éves ROA, működési cash flow / eszközök, F-pontszám (+);
  részvényhígítás és készpénzégetés (−).
"""
import time

import numpy as np
import pandas as pd

from sim import HERE

FUND_FILE = HERE / "data" / "fundamentals.parquet"
SCORE = {"sue_rev": 1, "gp_a": 1, "roe_q": 1, "roa_t": 1, "cop": 1, "fscore": 1, "issue": -1, "burn": -1}
MIN_SIGNALS, MAX_AGE = 5, 220  # signals needed for a score; the quarter may have ended at most this many days ago
MIN_PRICE, MIN_DV = 1.0, 2e5  # the ranking universe of the study (actual price, median daily turnover in USD)
WEAK = 0.3  # the filter drops the weakest 30%
BIG_RANK, BIG_MC = 0.7, 2e9  # "large and strong": top 30% by score and at least 2bn USD market value (research/big_strong.py, chosen on 2013–2020)
VOLS, BANDS = (0.5, 0.8, 1.2), (0.3, 0.5, 0.7)  # volatility and score bands of the "similar stocks" table
FLOW = ("rev", "gp", "cogs", "opinc", "ni", "rd", "cfo", "capex")
EPOCH = pd.Timestamp("1970-01-01")
days = lambda x: (pd.DatetimeIndex(x) - EPOCH).days.to_numpy()


def quarters(g):
    """{negyedév vége: (érték, beadás napja)}: közvetlenül jelentett negyedév, vagy az év eleje óta halmozott számok különbsége."""
    q = {}
    s, e, v, f = (g[k].to_numpy() for k in ("s", "e", "val", "f"))
    ds = e - s
    for i in np.where((ds >= 75) & (ds <= 105))[0]:
        if e[i] not in q or f[i] < q[e[i]][1]:
            q[e[i]] = (v[i], f[i])
    for st in np.unique(s):
        m = np.where(s == st)[0]
        m = m[np.argsort(e[m])]
        for a, b in zip(m[:-1], m[1:]):
            if 75 <= e[b] - e[a] <= 105 and ds[a] >= 75:
                c = (v[b] - v[a], max(f[a], f[b]))
                if e[b] not in q or c[1] < q[e[b]][1]:
                    q[e[b]] = c
    return q


def look(q, e, t, tol=12):
    """A t napig beadott érték az e (± tol nap) végű negyedévre."""
    for x in (e, *[e + k for d in range(1, tol + 1) for k in (d, -d)]):
        if x in q and q[x][1] <= t:
            return q[x][0]
    return np.nan


def features(g, cum, since=0):
    """Egy cég jelei minden negyedévre, amelyet a since nap óta adott be. cum(nap) = a felaprózási arányok halmozott logaritmusa.
    e = a negyedév vége, t = az első beadás napja (1970 óta eltelt napokban)."""
    g = g.assign(e=days(g["end"]), f=days(g["filed"]), s=(g["start"] - EPOCH).dt.days)
    Q = {it: {} for it in FLOW + ("assets", "liab", "equity", "cash", "sti", "shares", "wshares")}
    for it, x in g.groupby("item"):
        if it in FLOW:
            Q[it] = quarters(x[x["s"].notna()])
        else:
            x = x[(x["e"] - x["s"]).between(75, 105)] if it == "wshares" else x
            Q[it] = {r.e: (r.val, r.f) for r in x.sort_values("f", ascending=False).itertuples()}
    ends = {}  # quarter end -> day of the first filing that reports it
    for it in ("ni", "assets", "cfo"):
        for e, (_, f) in Q[it].items():
            if 0 < f - e <= 200:
                ends[e] = min(ends.get(e, 10**9), f)
    if len(ends) < 5:
        return [], Q["shares"]
    out = []
    for e, t in sorted(ends.items(), key=lambda x: (x[1], x[0])):
        if t < since:
            continue
        L = lambda it, k=0: look(Q[it], e - round(91.25 * k), t)
        ttm = lambda it, k=0: sum(L(it, k + j) for j in range(4))

        def gp(k):
            x = L("gp", k)
            return x if np.isfinite(x) else L("rev", k) - L("cogs", k)
        over = lambda a, b: a / b if b > 0 else np.nan
        r = {"e": e, "t": t}
        ni, rev = [L("ni", k) for k in range(13)], [L("rev", k) for k in range(13)]
        for nm, z in (("ni", ni), ("rev", rev)):  # surprise: change on a year ago over its usual size
            dz = np.array([z[k] - z[k + 4] for k in range(9)])
            r["sue_" + nm] = over(dz[0], np.nanstd(dz[1:])) if np.isfinite(dz[1:]).sum() >= 4 else np.nan
        r["dni"] = ni[0] - ni[4]
        gr = lambda k: rev[k] / rev[k + 4] - 1 if rev[k + 4] > 1e6 and rev[k] >= 0 else np.nan
        r["rev_g"], r["rev_acc"] = gr(0), gr(0) - gr(1)
        as0, as4, g4 = L("assets"), L("assets", 4), [gp(k) for k in range(5)]
        r["ni_t"], r["rev_t"], r["cfo_t"], r["rd_t"], cap = (ttm(k) for k in ("ni", "rev", "cfo", "rd", "capex"))
        r["fcf_t"] = r["cfo_t"] - (cap if np.isfinite(cap) else 0)
        r["gp_a"], r["roe_q"] = over(sum(g4[:4]), as0), over(ni[0], L("equity", 1))
        r["roa_t"], r["cop"], r["accr"] = over(r["ni_t"], as0), over(r["cfo_t"], as0), over(r["ni_t"] - r["cfo_t"], as0)
        r["asset_g"], r["assets"] = over(as0, as4) - 1, as0
        big = rev[0] > 1e6 and rev[4] > 1e6
        r["gm_chg"] = g4[0] / rev[0] - g4[4] / rev[4] if big else np.nan
        r["opm_chg"] = L("opinc") / rev[0] - L("opinc", 4) / rev[4] if big else np.nan
        sti = L("sti")
        r["equity"], r["cash"] = L("equity"), L("cash") + (sti if np.isfinite(sti) else 0)
        r["lev"], r["burn"] = over(L("liab"), as0), over(-r["cfo_t"], r["cash"])
        w0, w4 = L("wshares"), L("wshares", 4)
        r["issue"] = np.log(w0 / w4) - (cum(t) - cum(t - 365)) if w0 > 0 and w4 > 0 else np.nan
        f = [r["roa_t"] > 0, r["cop"] > 0, r["roa_t"] > over(ttm("ni", 4), as4), r["accr"] < 0, r["issue"] <= 0.01,
             r["gm_chg"] > 0, r["lev"] < (L("liab", 4) / as4 if as4 > 0 else 0)]
        r["fscore"] = float(sum(map(bool, f))) if np.isfinite(r["roa_t"]) and np.isfinite(r["cop"]) else np.nan
        out.append(r)
    return out, Q["shares"]


def latest(feats, filed, day):
    """A day nap ELŐTT beadott legfrissebb negyedév jelei (filed: a feats beadási napjai növekvő sorrendben)."""
    k = np.searchsorted(filed, day, side="left") - 1
    if k < 0:
        return None
    r = max(feats[max(0, k - 3):k + 1], key=lambda x: x["e"])
    return r if day - r["e"] <= MAX_AGE else None


def split_cum(splits):
    """cum(nap): egy részvény felaprózási arányainak halmozott logaritmusa az adott napig (0 vagy hiány = nem volt)."""
    cs, di = np.log(splits.where(splits > 0, 1.0).astype(float)).cumsum().to_numpy(), days(splits.index)
    return lambda d: cs[min(max(np.searchsorted(di, d, side="right") - 1, 0), len(cs) - 1)]


def score(d, by):
    """Pontszám 0–1 között a by csoportokon (napokon) belül; üres, ha 5-nél kevesebb jel ismert."""
    r = {s: d.groupby(by)[s].rank(pct=True) for s in SCORE}
    z = pd.DataFrame({s: x if SCORE[s] > 0 else 1 - x for s, x in r.items()})
    return z.mean(axis=1).where(z.notna().sum(axis=1) >= MIN_SIGNALS).groupby(by).rank(pct=True)


def market_value(shares, cum, price, day):
    """Cégérték USD-ben a day nap ELŐTT beadott legfrissebb részvényszámból (400 napnál nem régebbi), a közben történt felaprózásokkal.
    shares: {a részvényszám napja: (darab, beadás napja)}, price: a day napon ténylegesen kereskedett ár."""
    known = [(e, f, v) for e, (v, f) in shares.items() if v > 0 and f < day and day - e < 400]
    if not known:
        return np.nan
    e, _, n = max(known)
    return price * n * np.exp(cum(day) - cum(e))


def live_scores(splits, universe, price):
    """Mai pontszám (fund) és cégérték (mc) tickerenként. splits: napi felaprózási arányok (oszlop = ticker); universe: a rangsorolt
    tickerek; price: mai ár tickerenként.
    Egy hétnél régebbi SEC-adatot előbb újratölt; ha az nem sikerül, a meglévővel számol."""
    if not FUND_FILE.exists() or time.time() - FUND_FILE.stat().st_mtime > 7 * 86400:
        try:
            import build_fundamentals
            build_fundamentals.main()
        except (Exception, SystemExit) as e:  # contact() exits without SEC_CONTACT; the scan must go on
            print(f"SEC-adatok frissítése kimaradt ({type(e).__name__}).")
    F, today, rows = pd.read_parquet(FUND_FILE), (pd.Timestamp.today().normalize() - EPOCH).days, {}
    for tk, g in F[F["ticker"].isin(set(universe))].groupby("ticker"):
        cum = split_cum(splits[tk]) if tk in splits else lambda d: 0.0
        feats, shares = features(g, cum, since=today - 500)
        r = latest(feats, np.array([x["t"] for x in feats]), today) if feats else None
        if r:
            rows[tk] = dict(r, mc=market_value(shares, cum, price[tk], today))
    if not rows:
        return pd.DataFrame(columns=["fund", "mc"], dtype=float)
    d = pd.DataFrame.from_dict(rows, orient="index")
    return pd.DataFrame({"fund": score(d, np.zeros(len(d))), "mc": d["mc"]})
