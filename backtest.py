"""A célár-valószínűségek visszamérése és korrekciója. Futtatás: python backtest.py (kb. 10 perc)

Véletlenszerűen kiválasztott NASDAQ-részvényeken (plusz a saját VIX-indexszel rendelkező NASDAQ-cégeken) 2013 óta negyedévente
lefuttatja ugyanazt a modellt, amit az élő alkalmazás (sim.py függvényei), csak az akkor ismert adatokkal: árfolyamok,
VIX-görbe, kincstárjegy-hozam, Damodaran-prémium, elemzői előzmények, gyorsjelentés- és makronaptár. Minden esetre
6 horizont (1 héttől 1 évig) × 10 felfelé mutató célár (long) becsült esélyét veti össze azzal, ami ténylegesen történt.

Elérés kétféle definícióval: napon belüli csúcs/mélypont (alapértelmezett) és csak záróár.
Korrekció: Platt (logit(p') = a + b·logit(p)), évről évre előre haladva illesztve (2018-tól minden évet csak az addig
lezárult előrejelzésekből korrigálva); több illesztési ablakot összevet, és a legkisebb hibájút választja.
Volatilitás-forrás: GARCH (záróárakból), illetve a saját VIX-indexszel rendelkező részvényeken opciós implikált
volatilitás; élesben a visszamérésben jobb fut. (A HAR-modell egy korábbi visszamérésben nem javított, kimaradt.)
A korrekció nélküli modell is versenyez; ha az a legjobb, élesben nincs korrekció.
`python backtest.py --evaluate`: csak az elmentett eredmények újraértékelése, szimuláció nélkül.
Kimenet: Brier-pontszám, megbízhatósági táblázat, horizontonkénti torzítás, döntés a saját implikált volatilitásról.
Korlát: a kalibrált jelzés-súlyok a teljes mintán készültek (enyhe előretekintés a driftben); hírhangulat nincs.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import yfinance as yf

import tfm_bridge
from calibrate import STOCK_VIX, fetch_extras, fetch_sectors, intraday_measure, nasdaq_sample
from sim import (EVENT_COLS, tfm_curve, HERE, MKT_TENORS, SECTOR_ETF, WEIGHTS_FILE, daily_variance, damodaran_erp_history, drift_parts,
                 earnings_rows, factor_fit, fit_garch, load_weights, macro_events, market_curve, scale_vols, simulate_full,
                 yf_download, load_alt_data)

HORIZONS = [5, 10, 21, 63, 126, 252]  # 1 and 2 weeks, 1, 3, 6 and 12 months
MULTS = [1.01, 1.02, 1.03, 1.05, 1.1, 1.15, 1.2, 1.3, 1.5, 2.0]  # long only: targets above today's price
STEP, N_TICKERS, N_PATHS, WF_FROM = 63, 1000, 2000, 2018
FORECAST_FROM, DATA_FROM = pd.Timestamp("2013-01-01"), "2005-01-01"  # older data only trains the HAR volatility model
RESULTS = HERE / "data" / "backtest_results.csv"
KINDS = {"touch": "elérés napon belül", "touch_close": "elérés záróáron", "end": "a dátumkor a célár túloldalán"}
COLS = ["ticker", "date", "variant", "h", "mult", "rv"] + [f"p_{k}" for k in KINDS] + [f"y_{k}" for k in KINDS]
# illesztési ablakok: None = minden korábbi év, n > 0 = utolsó n év, n < 0 = |n| éves felezési idejű súlyozás
SCHEMES = {"minden korábbi év": None, "utolsó 3 év": 3, "utolsó 5 év": 5, "2 éves felezési idő": -2, "4 éves felezési idő": -4}


def ticker_cases(args):
    try:
        return _ticker_cases(args)
    except Exception as e:  # one broken ticker must not stop a multi-hour run
        print(f"{args[0]}: kihagyva ({type(e).__name__}: {e})", flush=True)
        return []


def _ticker_cases(args):
    tk, etf, df, ud, ed, erp, W, iv_sym, tfm, si, ins = args
    close = df[tk].dropna()
    rets_all = np.log(df[[c for c in (tk, "SPY", etf) if c]]).diff()
    ed_idx = ed.index if ed is not None and len(ed) else pd.DatetimeIndex([])
    rows = []
    for d in [x for x in close.index[504::STEP] if x >= FORECAST_FROM]:  # two years of history before the first forecast
        pos = close.index.get_loc(d)
        fut = close.iloc[pos + 1: pos + 1 + max(HORIZONS)]
        if len(fut) < HORIZONS[0]:
            break
        N, dates, price = len(fut), fut.index, float(close[d])
        rets = rets_all.loc[:d].iloc[-1260:]
        b_m, _, ssd, resid = factor_fit(rets, tk, etf)
        g_m, g_i = fit_garch(rets["SPY"]), fit_garch(resid)
        lr = rets[tk].dropna()
        rv = float(lr.iloc[-63:].std() * np.sqrt(252))  # volatility regime at forecast time, for grouping
        ev = pd.DataFrame(earnings_rows(ed_idx, lr, float(lr.iloc[-126:].std()), d, dates[-1]), columns=EVENT_COLS)
        ev = pd.concat([x for x in (ev, macro_events(d, dates[-1], W.get("macro", {}))) if len(x)] or [ev])
        ev = ev.reset_index(drop=True).astype({"Piaci": bool})
        ev["Nap"] = np.minimum(dates.searchsorted(ev["Dátum"]), N - 1)
        row = df.loc[:d].ffill().iloc[-1]
        e = float(erp.asof(d)) if d >= erp.index[0] else float(erp.iloc[0])
        mu, *_ = drift_parts(float(row["^IRX"]) / 100, e, b_m, close.loc[:d], ud, ed, d, W["weights"], 0.0, 0.0, N, si=si, ins=ins)
        evl = list(zip(ev["Nap"], ev["Ugrás átlag"], ev["Ugrás szórás"], ev["Piaci"]))
        variants = {"A": []}  # A: GARCH; T: TimesFM 3 volatility forecast; B: the stock's own implied volatility
        if tfm is not None and d in tfm:
            variants["T"] = tfm_curve(tfm[d], W["tfm"]["level"])
        if iv_sym and np.isfinite(row.get(iv_sym, np.nan)):
            variants["B"] = [(21, float(row[iv_sym]) / 100)]  # the stock's own 30-day implied volatility
        fut_v = fut.to_numpy()
        fut_h = df[f"{tk}_H"].reindex(dates).fillna(fut).to_numpy()
        fut_l = df[f"{tk}_L"].reindex(dates).fillna(fut).to_numpy()
        acc = lambda a, up: (np.maximum if up else np.minimum).accumulate(a, axis=-1)
        for v, stock_curve in variants.items():
            gm, gi = dict(g_m), dict(g_i)
            vrp = W.get("vrp", {}) if v == "B" else {**W.get("vrp", {}), "stock": 1.0}  # T forecasts realized variance
            scale_vols(gm, gi, ev, N, market_curve(row), stock_curve, vrp, b_m, ssd)
            sim = simulate_full(price, N, mu, gi, evl, N_PATHS, seed=int(d.value // 86_400_000_000_000) % 2**31,
                                market=gm, beta=b_m, sector_sd=ssd, intraday=W["intraday"])
            cl = sim["close"]
            ext = {True: (acc(sim["high"], True), acc(cl, True), acc(fut_h, True), acc(fut_v, True)),
                   False: (acc(sim["low"], False), acc(cl, False), acc(fut_l, False), acc(fut_v, False))}
            for h in HORIZONS:
                if h > N:
                    continue
                for m in MULTS:
                    tg, up = price * m, m > 1
                    hit = lambda a: (a >= tg) if up else (a <= tg)
                    e_i, e_c, f_i, f_c = (x[..., h - 1] for x in ext[up])
                    rows.append((tk, d, v, h, m, rv, float(hit(e_i).mean()), float(hit(e_c).mean()), float(hit(cl[:, h - 1]).mean()),
                                 int(hit(f_i)), int(hit(f_c)), int(hit(fut_v[h - 1]))))
    return rows


def logit(p):
    p = np.clip(p, 0.002, 0.998)
    return np.log(p / (1 - p))


def platt_fit(p, y, weight=None):
    """(Súlyozott) logisztikus regresszió logit(p)-re (Newton-módszer): a, b."""
    X = np.column_stack([np.ones(len(p)), logit(np.asarray(p))])
    y = np.asarray(y, float)
    sw = np.ones(len(y)) if weight is None else np.asarray(weight, float)
    w = np.array([0.0, 1.0])
    for _ in range(50):
        q = 1 / (1 + np.exp(-X @ w))
        H = X.T @ (X * (sw * q * (1 - q))[:, None]) + 1e-6 * np.eye(2)
        step = np.linalg.solve(H, X.T @ (sw * (y - q)))
        w += step
        if np.abs(step).max() < 1e-9:
            break
    return {"a": float(w[0]), "b": float(w[1])}


def apply(p, c):
    return 1 / (1 + np.exp(-(c["a"] + c["b"] * logit(p))))


def brier(p, y):
    return float(np.mean((p - y) ** 2))


def reliability(p, y, edges=(0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0001)):
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = (p >= lo) & (p < hi)
        if sel.sum() >= 20:
            out.append({"lo": lo, "hi": min(hi, 1.0), "pred": float(p[sel].mean()), "actual": float(y[sel].mean()), "n": int(sel.sum())})
    return out


def scheme_weights(dates, ref, scheme):
    age = (ref - pd.DatetimeIndex(dates)).days.to_numpy() / 365.25
    if scheme is None:
        return np.ones(len(age))
    return (age <= scheme).astype(float) if scheme > 0 else 0.5 ** (age / -scheme)


def walk_forward(A, kind, scheme):
    """Minden évet (WF_FROM-tól) csak az év eleje előtt már lezárult előrejelzésekből illesztett korrekcióval becsül."""
    out = []
    for year in range(WF_FROM, A["date"].dt.year.max() + 1):
        start = pd.Timestamp(year, 1, 1)
        test = A[(A["date"] >= start) & (A["date"] < pd.Timestamp(year + 1, 1, 1))]
        train = A[A["resolved"] < start]
        if not len(test) or len(train) < 1000:
            continue
        c = platt_fit(train[f"p_{kind}"], train[f"y_{kind}"], scheme_weights(train["date"], start, scheme))
        out.append(test.assign(p_cal=apply(test[f"p_{kind}"].to_numpy(), c), clim=train[f"y_{kind}"].mean()))
    return pd.concat(out)


def evaluate(res):
    keys = ["ticker", "date", "h", "mult"]
    ga, alt = res[res["variant"] == "A"], next((v for v in ("T", "H") if (res["variant"] == v).any()), None)
    gh = ga.merge(res[res["variant"] == alt], on=keys, suffixes=("_a", "_h")) if alt else ga.iloc[:0]
    vol_test = {"n": int(len(gh)), "alternative": {"T": "TimesFM 3", "H": "HAR"}.get(alt),
                "garch": brier(gh["p_touch_a"], gh["y_touch_a"]) if len(gh) else None,
                "har": brier(gh["p_touch_h"], gh["y_touch_h"]) if len(gh) else None}
    if len(gh):  # also per kind and after 2023 (the years the 90% answers are checked on)
        late = gh["date"] >= pd.Timestamp("2023-01-01")
        vol_test["by_kind"] = {k: {"garch": brier(gh[f"p_{k}_a"], gh[f"y_{k}_a"]), "alt": brier(gh[f"p_{k}_h"], gh[f"y_{k}_h"]),
                                   "garch_2023": brier(gh.loc[late, f"p_{k}_a"], gh.loc[late, f"y_{k}_a"]),
                                   "alt_2023": brier(gh.loc[late, f"p_{k}_h"], gh.loc[late, f"y_{k}_h"])} for k in KINDS}
    main = alt if len(gh) and vol_test["har"] < vol_test["garch"] else "A"
    A = res[res["variant"] == main].copy()
    A["resolved"] = A["date"] + pd.to_timedelta(A["h"] * 7 / 5 + 4, unit="D")  # outcome known after h trading days
    cal, schemes, chosen, scores, rel, bias = {}, {}, {}, {}, {}, {}
    for kind in KINDS:
        runs = {name: walk_forward(A, kind, sc) for name, sc in SCHEMES.items()}
        any_run = next(iter(runs.values()))
        schemes[kind] = {"nincs korrekció": brier(any_run[f"p_{kind}"], any_run[f"y_{kind}"])} | {
            name: brier(r["p_cal"], r[f"y_{kind}"]) for name, r in runs.items()}
        best = min(schemes[kind], key=schemes[kind].get)  # "nincs korrekció" competes too
        chosen[kind] = best
        wf = runs.get(best, any_run.assign(p_cal=any_run[f"p_{kind}"]))
        p_raw, p_cal, y = wf[f"p_{kind}"].to_numpy(), wf["p_cal"].to_numpy(), wf[f"y_{kind}"].to_numpy()
        base = brier(wf["clim"].to_numpy(), y)  # always predicting the hit rate known at the time
        scores[kind] = {"raw": brier(p_raw, y), "calibrated": brier(p_cal, y), "climatology": base,
                        "skill_raw": 1 - brier(p_raw, y) / base, "skill_calibrated": 1 - brier(p_cal, y) / base}
        rel[kind] = {"raw": reliability(p_raw, y), "calibrated": reliability(p_cal, y)}
        bias[kind] = {str(h): {"raw": float(g[f"p_{kind}"].mean() - g[f"y_{kind}"].mean()),
                               "calibrated": float(g["p_cal"].mean() - g[f"y_{kind}"].mean()), "n": int(len(g))}
                      for h, g in wf.groupby("h")}
        now = pd.Timestamp.today().normalize()
        done = A[A["resolved"] < now]
        cal[kind] = ({"a": 0.0, "b": 1.0} if best not in SCHEMES else
                     platt_fit(done[f"p_{kind}"], done[f"y_{kind}"], scheme_weights(done["date"], now, SCHEMES[best]))) | {"scheme": best}
    # does the stock's own implied volatility help? same cases, with and without it
    B = res[res["variant"] == "B"]
    both = A.merge(B, on=keys, suffixes=("_a", "_b"))
    iv = {"n": int(len(both)), "touch_without": brier(both["p_touch_a"], both["y_touch_a"]) if len(both) else None,
          "touch_with": brier(both["p_touch_b"], both["y_touch_b"]) if len(both) else None}
    use_iv = bool(len(both) and iv["touch_with"] <= iv["touch_without"])
    summary = {"cases": int(A[["ticker", "date"]].drop_duplicates().shape[0]), "forecasts": int(len(A)),
               "tickers": int(A["ticker"].nunique()), "period": f"{A['date'].min():%Y-%m}–{A['date'].max():%Y-%m}",
               "test_from": f"{WF_FROM}-01-01", "kinds": KINDS, "schemes": schemes, "chosen": chosen, "brier": scores,
               "reliability": rel, "bias_by_h": bias, "iv_test": iv, "use_stock_iv": use_iv, "horizons": HORIZONS,
               "vol_test": vol_test, "use_har": main == "H", "use_tfm": main == "T",
               "targets": MULTS}
    return cal, summary


def save(cal, summary, intraday=None, har=None):
    W = load_weights()  # re-read: calibrate.py may have run meanwhile
    W["prob_calibration"], W["backtest"] = cal, summary
    if intraday:
        W["intraday"] = intraday
    if har:
        W["har"] = har
    WEIGHTS_FILE.write_text(json.dumps(W, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"prob_calibration": cal, "schemes": summary["schemes"], "brier": summary["brier"],
                      "bias_by_h": summary["bias_by_h"], "iv_test": summary["iv_test"], "vol_test": summary["vol_test"],
                      "intraday": W.get("intraday")},
                     indent=2, ensure_ascii=False))


def forecast_dates(close):
    """Ugyanazok a kiinduló napok, mint a ticker_cases-ben."""
    return [x for x in close.index[504::STEP] if x >= FORECAST_FROM and close.index.get_loc(x) + HORIZONS[0] < len(close)]


def tfm_forecasts(raw, tickers):
    """TimesFM 3 kumulált variancia-előrejelzés minden visszamérési esetre, csak az addig ismert adatokból."""
    vix = (raw["Close"]["^VIX"] / 100) ** 2 / 252
    spy_v = daily_variance(*(raw[f]["SPY"] for f in ("Open", "High", "Low", "Close")))
    keys, ctx, vx, sp = [], [], [], []
    for tk in tickers:
        if tk not in raw["Close"]:
            continue
        c = raw["Close"][tk].dropna()
        v = daily_variance(*(raw[f][tk].reindex(c.index) for f in ("Open", "High", "Low")), c)
        vi, sv = vix.reindex(c.index).ffill().bfill(), spy_v.reindex(c.index).ffill().bfill()
        for d in forecast_dates(c):
            i = c.index.get_loc(d)
            if i + 1 < tfm_bridge.CTX:
                continue
            a, b, e = tfm_bridge.build_context(v.iloc[:i + 1].to_numpy(), vi.iloc[:i + 1].to_numpy(), sv.iloc[:i + 1].to_numpy())
            keys.append((tk, d)); ctx.append(a); vx.append(b); sp.append(e)
    cache = HERE / "data" / "tfm_backtest_cache.npz"  # forecasts are slow (~40 min); reuse them after a failed run
    ids = np.array([f"{tk}|{d.date()}" for tk, d in keys])
    old = dict(zip(*(np.load(cache)[k] for k in ("ids", "cum")))) if cache.exists() else {}
    todo = [i for i, x in enumerate(ids) if x not in old]
    print(f"TimesFM: {len(keys)} eset, ebből {len(todo)} új előrejelzés...", flush=True)
    if todo:
        new = np.cumsum(tfm_bridge.forecast([ctx[i] for i in todo], [vx[i] for i in todo], [sp[i] for i in todo],
                                            timeout=4 * 3600), axis=1)
        old |= dict(zip(ids[todo], new))
        np.savez(cache, ids=np.array(list(old)), cum=np.stack(list(old.values())))
    cum = np.stack([old[x] for x in ids])
    out = {}
    for (tk, d), row in zip(keys, cum):
        out.setdefault(tk, {})[d] = row
    return out


def main():
    if "--evaluate" in sys.argv:  # re-score saved results without re-simulating
        # keep_default_na=False: "NA" is a real ticker
        save(*evaluate(pd.read_csv(RESULTS, parse_dates=["date"], keep_default_na=False, na_values=[""])))
        return
    W = load_weights()
    tickers = list(dict.fromkeys(nasdaq_sample(N_TICKERS) + ["AAPL", "AMZN", "GOOGL"]))  # + NASDAQ names with stock VIX
    etf_of = {tk: SECTOR_ETF.get(sec) for tk, sec in fetch_sectors(tickers).items()}
    iv_of = {v: k for k, v in STOCK_VIX.items()}
    raw = yf_download(tickers + ["SPY", *SECTOR_ETF.values(), *MKT_TENORS, "^IRX", *STOCK_VIX], start=DATA_FROM)
    px = raw["Close"]
    sel = [t for t in tickers if t in px]
    W["intraday"] = intraday_measure(raw["Open"][sel], raw["High"][sel], raw["Low"][sel], px[sel])
    extras = fetch_extras(tickers)
    erp = damodaran_erp_history()
    tfm_by = tfm_forecasts(raw, tickers) if "--tfm" in sys.argv and tfm_bridge.available() and "tfm" in W else {}
    si_all, ins_all = load_alt_data()
    tasks = []
    for tk in tickers:
        if tk not in px or px[tk].notna().sum() < 800:
            continue
        etf = etf_of.get(tk) if etf_of.get(tk) in px else None
        cols = [c for c in dict.fromkeys([tk, "SPY", etf, *MKT_TENORS, "^IRX", iv_of.get(tk)]) if c and c in px]
        df = px[cols].assign(**{f"{tk}_H": raw["High"][tk], f"{tk}_L": raw["Low"][tk]})
        tasks.append((tk, etf, df, *extras[tk], erp, W, iv_of.get(tk), tfm_by.get(tk), si_all.get(tk), ins_all.get(tk)))
    with ProcessPoolExecutor(6) as ex:
        rows = [r for rs in ex.map(ticker_cases, tasks) for r in rs]
    res = pd.DataFrame(rows, columns=COLS)
    if res.empty or res["ticker"].nunique() < len(tasks) // 2:  # never overwrite good results with a broken run
        raise RuntimeError(f"Hibás futás: {res['ticker'].nunique()} / {len(tasks)} részvény adott eredményt; a régi eredmény megmaradt.")
    res.to_csv(RESULTS, index=False)
    save(*evaluate(res), W["intraday"])


if __name__ == "__main__":
    main()
