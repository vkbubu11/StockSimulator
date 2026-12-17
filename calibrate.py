"""Súlyok kalibrálása múltbeli, ingyenes adatokon. Futtatás: python calibrate.py

1. Technikai + elemzői + EPS-meglepetés jelzések: S&P 500 + NASDAQ-minta 10 évén havi (21 napos, át nem fedő)
   mintákkal regresszió a következő havi, S&P 500-hoz mért egyszerű (nem logaritmikus) többlethozamra (pooled OLS, dátum szerint klaszterezett
   hibával). Elemzői adatok: Yahoo upgrades_downgrades (célárak 2012 óta); EPS: Yahoo earnings dates (2002 óta).
   A súlyokat a t-érték alapján zsugorítjuk, és időbeli szétválasztással (70/30) mérjük a mintán kívüli IC-t.
2. Hírhangulat: FNSPID-hírek (2018-2023, build_news_history.py) VADER-pontszáma vs. a következő 10 nap többlethozama,
   valamint a gyorsjelentés előtti 7 nap hangulata vs. a gyorsjelentés-reakció.
3. Makroesemények: az S&P 500 napi hozamának többletszórása FOMC-, CPI- és NFP-napokon a sima napokhoz képest.
4. Kockázati prémium: Damodaran havi implikált ERP-je.
"""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests

import numpy as np
import pandas as pd
import yfinance as yf

from sim import (FEATURES, HERE, MACRO_FILE, MKT_TENORS, WEIGHTS_FILE, analyst_at, damodaran_erp, signal_frame,
                 surprise_at, ticker_extras, yf_download, alt_values, load_alt_data)

UNIVERSE = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "BAC", "WFC", "GS", "JNJ", "PFE", "MRK", "UNH",
            "ABBV", "XOM", "CVX", "COP", "HD", "MCD", "NKE", "SBUX", "PG", "KO", "PEP", "WMT", "COST", "CAT", "BA",
            "HON", "GE", "UNP", "LIN", "NEE", "DUK", "SO", "AMT", "PLD", "T", "VZ", "DIS", "NFLX", "CSCO", "INTC",
            "ORCL", "IBM", "ADBE", "CRM", "TXN", "QCOM"]
HORIZON = 21
NEWS_HORIZON = 10
COLS = list(FEATURES)
NEWS_FILE = HERE / "data" / "news_daily.csv"
SP500_FILE = HERE / "data" / "sp500.csv"
GICS_ETF = {"Information Technology": "XLK", "Health Care": "XLV", "Financials": "XLF", "Consumer Discretionary": "XLY",
            "Consumer Staples": "XLP", "Energy": "XLE", "Industrials": "XLI", "Materials": "XLB", "Real Estate": "XLRE",
            "Utilities": "XLU", "Communication Services": "XLC"}
STOCK_VIX = {"^VXAPL": "AAPL", "^VXAZN": "AMZN", "^VXGOG": "GOOGL", "^VXGS": "GS", "^VXIBM": "IBM"}


def sp500():
    """Az S&P 500 aktuális tagjai GICS-szektorral (Wikipedia); hálózati hiba esetén a legutóbb mentett lista."""
    try:
        html = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                            headers={"User-Agent": "StockSimulator research script"}, timeout=30).text
        df = pd.read_html(io.StringIO(html))[0][["Symbol", "GICS Sector"]]
        df["Symbol"] = df["Symbol"].str.replace(".", "-", regex=False)  # Yahoo spelling: BRK.B -> BRK-B
        SP500_FILE.parent.mkdir(exist_ok=True)
        df.to_csv(SP500_FILE, index=False)
        return df
    except Exception:
        return pd.read_csv(SP500_FILE)


NASDAQ_FILE = HERE / "data" / "nasdaq.csv"
NOT_COMMON = r"\b(?:Warrants?|Units?|Rights?|Preferred|Preference|Notes?|Debentures?|Subordinated)\b"  # whole words: United, Community, Bright are companies


def nasdaq_list():
    """NASDAQ-on jegyzett részvények (nasdaqtrader.com hivatalos listája): ETF-ek, tesztkódok, warrantok, unitok,
    jogok és elsőbbségi papírok nélkül. Hálózati hiba esetén a legutóbb mentett lista."""
    try:
        txt = requests.get("https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt", timeout=30,
                           headers={"User-Agent": "StockSimulator research script"}).text
        df = pd.read_csv(io.StringIO(txt), sep="|", keep_default_na=False, na_values={"Security Name": [""]})  # "NA" is a ticker
        df = df[(df["ETF"] == "N") & (df["Test Issue"] == "N") & df["Security Name"].notna()]
        df = df[~df["Security Name"].str.contains(NOT_COMMON, case=False)]
        df = df.rename(columns={"Security Name": "Name", "Market Category": "Tier"})[["Symbol", "Name", "Tier"]]
        df["Symbol"] = df["Symbol"].str.replace(".", "-", regex=False)
        NASDAQ_FILE.parent.mkdir(exist_ok=True)
        df.to_csv(NASDAQ_FILE, index=False)
        return df
    except Exception:
        return pd.read_csv(NASDAQ_FILE, keep_default_na=False)


def nasdaq_sample(n, seed=7):
    """Véletlen NASDAQ-részvényminta a kalibrációhoz és a visszaméréshez; SPAC-ok nélkül (azok ára a
    vagyonkezelői pénz miatt alig mozog, nem jellemző részvényviselkedés)."""
    df = nasdaq_list()
    df = df[~df["Name"].str.contains("Acquisition", case=False)]
    return list(np.random.default_rng(seed).choice(df["Symbol"].to_numpy(), min(n, len(df)), replace=False))


def _fetch_retry(fn, tickers, failed, workers=4, tries=3):
    """Párhuzamos lekérés kevés szálon; ami üres (jellemzően a Yahoo túlterhelés-védelme miatt), azt várakozás
    után újrapróbálja."""
    import time
    out, todo = {}, list(tickers)
    for attempt in range(tries):
        with ThreadPoolExecutor(workers) as ex:
            out |= dict(zip(todo, ex.map(fn, todo)))
        todo = [tk for tk in todo if failed(out[tk])]
        if not todo or attempt == tries - 1:
            break
        time.sleep(60 * 2 ** attempt)
    return out


CACHE = HERE / "data" / "yahoo_cache.joblib"  # saves repeat requests between calibrate.py, backtest.py and stack.py


def _cached(kind, tickers, fetch, failed, max_age_days):
    import joblib
    cache = joblib.load(CACHE) if CACHE.exists() else {}
    now = pd.Timestamp.today().normalize()
    fresh = {tk: v for tk in tickers if (k := (kind, tk)) in cache and (now - cache[k][0]).days <= max_age_days
             for v in [cache[k][1]]}
    got = _fetch_retry(fetch, [tk for tk in tickers if tk not in fresh], failed) if len(fresh) < len(tickers) else {}
    cache.update({(kind, tk): (now, v) for tk, v in got.items() if not failed(v)})
    CACHE.parent.mkdir(exist_ok=True)
    joblib.dump(cache, CACHE)
    return fresh | got


def fetch_sectors(tickers):
    sec = _cached("sector", tickers, lambda tk: (_try_info(tk) or {}).get("sector"), lambda x: x is None, 90)
    return {tk: sec.get(tk) for tk in tickers}


def _try_info(tk):
    try:
        return yf.Ticker(tk).info
    except Exception:
        return None


def fetch_extras(tickers):
    # a missing analyst history is usually Yahoo's rate limit, so it is retried (and never cached)
    return _cached("extras", tickers, lambda tk: ticker_extras(yf.Ticker(tk)), lambda x: x[0] is None, 1)


def intraday_measure(o, h, l, c):
    """Varianciahányadok napi OHLC-ből (sok részvényre összegezve), a záró-záró hozam varianciájához mérve:
    overnight = a nyitó rés (előző záró -> nyitó) része; bridge = a napközbeni sáv Parkinson-varianciája, ami
    Brown-mozgásnál E[ln(H/L)^2] / (4 ln 2)."""
    r2 = np.log(c).diff() ** 2
    gap2 = np.log(o / c.shift(1)) ** 2
    park = np.log(h / l) ** 2 / (4 * np.log(2))
    ok = r2.notna() & gap2.notna() & park.notna() & (h >= l) & (l > 0)
    tot = float(r2[ok].sum().sum())
    return {"overnight": float(gap2[ok].sum().sum()) / tot, "bridge": float(park[ok].sum().sum()) / tot,
            "stock_days": int(ok.sum().sum())}


def vrp_measure(px):
    """Tényleges / implikált variancia aránya: S&P 500 a VIX-görbe lejárataira, részvények a saját VIX-indexükre."""
    r2 = np.log(px["SPY"]).diff() ** 2
    market = {}
    for sym, T in MKT_TENORS.items():
        if sym not in px:
            continue
        realized = r2[::-1].rolling(T).sum()[::-1].shift(-1)  # sum of the next T squared returns
        implied = (px[sym] / 100) ** 2 * T / 252
        ok = realized.notna() & implied.notna()
        if ok.sum() > 250:
            market[str(T)] = float(realized[ok].mean() / implied[ok].mean())
    by = {}
    for sym, tk in STOCK_VIX.items():
        if sym in px and tk in px:
            realized = (np.log(px[tk]).diff() ** 2)[::-1].rolling(21).sum()[::-1].shift(-1)
            implied = (px[sym] / 100) ** 2 * 21 / 252
            ok = realized.notna() & implied.notna()
            if ok.sum() > 250:
                by[tk] = (float(realized[ok].mean()), float(implied[ok].mean()))
    stock = sum(r for r, _ in by.values()) / sum(i for _, i in by.values()) if by else 1.0
    return {"market": market, "stock": float(stock), "stock_by": {k: r / i for k, (r, i) in by.items()}}


def panel(px, extras, tickers, horizon=HORIZON, alt=None):
    """(dátum, ticker) indexű minta: jelzések + következő időszak évesített többlethozama."""
    # simple (not log) returns: the simulation subtracts the volatility drag itself, so log returns would count it twice
    spy_fwd = px["SPY"].shift(-horizon) / px["SPY"] - 1
    grid = px["SPY"].dropna().index[252::horizon]  # one common calendar, so each date is a full cross-section
    frames = []
    for tk in tickers:
        c = px[tk].dropna() if tk in px else pd.Series(dtype=float)
        if len(c) < 300:
            continue
        ud, ed = extras.get(tk, (None, None))
        if ud is None or ed is None:  # failed download: leave the stock out rather than feed zeros
            continue
        idx = grid[grid >= c.index[min(252, len(c) - 1)]].intersection(c.index)  # after the stock's warm-up year
        si, ins = alt.get("si", {}).get(tk), alt.get("ins", {}).get(tk)
        fund = pd.DataFrame([analyst_at(ud, d, c[d]) | {"surprise": surprise_at(ed, d)} | alt_values(si, ins, d)
                             for d in idx], index=idx)
        y = (c.shift(-horizon) / c - 1 - spy_fwd.reindex(c.index)) * 252 / horizon
        df = signal_frame(c).loc[idx].join(fund).assign(y=y.loc[idx]).dropna()
        frames.append(df.assign(ticker=tk).set_index("ticker", append=True))
    return pd.concat(frames).sort_index()


def pooled_ols(data, cols=None):
    """OLS konstanssal; standard hiba dátum szerint klaszterezve (egy hónap részvényei együtt mozognak)."""
    cols = cols or COLS
    X = np.column_stack([np.ones(len(data)), data[cols].to_numpy()])
    y = data["y"].to_numpy()
    inv = np.linalg.pinv(X.T @ X)
    b = inv @ X.T @ y
    scores = pd.DataFrame(X * (y - X @ b)[:, None], index=data.index.get_level_values(0)).groupby(level=0).sum().to_numpy()
    se = np.sqrt(np.diag(inv @ (scores.T @ scores) @ inv))
    return b[1:], b[1:] / np.where(se[1:] > 0, se[1:], np.inf)


def shrink(b, t):
    # positive-part James-Stein style: |t|<=1 -> 0, |t|=2 -> 75%, |t|=3 -> 89% of the estimate
    return b * np.maximum(0, 1 - 1 / np.maximum(t**2, 1e-12)) + 0.0  # +0.0 turns -0.0 into 0.0


def out_of_sample(data, split=0.7):
    dts = data.index.get_level_values(0).unique()
    cut = dts[int(len(dts) * split)]
    train = data[data.index.get_level_values(0) < cut]
    test = data[data.index.get_level_values(0) >= cut]
    w = shrink(*pooled_ols(train))
    t2 = test.assign(pred=test[COLS].to_numpy() @ w)
    ic = t2.groupby(level=0).apply(lambda g: g["pred"].corr(g["y"], method="spearman")).dropna()
    return {"ic_mean": float(ic.mean()) if len(ic) else 0.0,
            "ic_t": float(ic.mean() / ic.std(ddof=1) * np.sqrt(len(ic))) if len(ic) > 1 and ic.std() > 0 else 0.0,
            "ic_hit": float((ic > 0).mean()) if len(ic) else 0.0, "test_from": str(cut.date()), "test_months": int(len(ic))}


def news_at(g, d, window=30):
    """Frissességgel (7 napos lecsengés) súlyozott hangulat a d nap előtti `window` napból, mint élesben."""
    w = g[(g.index < d) & (g.index >= d - pd.Timedelta(days=window))]
    if not len(w):
        return np.nan
    k = np.exp(-(d - w.index).days.to_numpy() / 7)
    return float((k * w["sent_sum"]).sum() / (k * w["n"]).sum())


def news_calibration(px, extras):
    if not NEWS_FILE.exists():
        return None
    daily = pd.read_csv(NEWS_FILE, parse_dates=["date"]).set_index("date")
    spy = px["SPY"]
    spy_fwd = np.log(spy.shift(-NEWS_HORIZON) / spy)
    rows, earn = [], []
    for tk, g in daily.groupby("ticker"):
        if tk not in px:
            continue
        g, c = g.sort_index(), px[tk].dropna()
        fwd = np.log(c.shift(-NEWS_HORIZON) / c) - spy_fwd.reindex(c.index)
        for d in c.index[(c.index > g.index.min() + pd.Timedelta(days=30)) & (c.index <= g.index.max())][::NEWS_HORIZON]:
            x = news_at(g, d)
            if np.isfinite(x) and np.isfinite(fwd[d]):
                rows.append((d, tk, x, fwd[d]))
        ed = extras.get(tk, (None, None))[1]
        if ed is None or not len(ed):
            continue
        ex = (np.log(c).diff() - np.log(spy).diff().reindex(c.index)).dropna()
        reacts = []
        for d in ed[ed["Reported EPS"].notna()].index:
            if not g.index.min() + pd.Timedelta(days=7) < d <= g.index.max():
                continue
            w = ex.loc[d:].iloc[:2]  # after-close reports react the next day
            pre = news_at(g, d, window=7)
            if len(w) and np.isfinite(pre):
                reacts.append((pre, float(w.loc[w.abs().idxmax()])))
        if len(reacts) >= 4:
            r = np.array(reacts)
            earn += [(p, x / np.sqrt(np.mean(r[:, 1] ** 2))) for p, x in r]  # reaction in this stock's jump-std units
    news = pd.DataFrame(rows, columns=["date", "ticker", "news", "y"]).set_index(["date", "ticker"]).sort_index()
    b, t = pooled_ols(news, ["news"])
    e = np.array(earn)
    X = np.column_stack([np.ones(len(e)), e[:, 0]])
    be = np.linalg.lstsq(X, e[:, 1], rcond=None)[0]
    resid = e[:, 1] - X @ be
    se = np.sqrt(np.diag(np.linalg.pinv(X.T @ X)) * resid.var(ddof=2))
    return {"move": float(shrink(b, t)[0]), "move_raw": float(b[0]), "move_t": float(t[0]), "n_obs": int(len(news)),
            "earn_tilt": float(shrink(be[1:], be[1:] / se[1:])[0]), "earn_raw": float(be[1]), "earn_t": float(be[1] / se[1]),
            "n_earn": int(len(e)), "tickers": int(news.index.get_level_values(1).nunique()),
            "period": f"{daily.index.min():%Y-%m}–{daily.index.max():%Y-%m}", "horizon_days": NEWS_HORIZON}


def macro_reactions(spy_ret):
    cal = pd.read_csv(MACRO_FILE, comment="#", parse_dates=["date"])
    base = float((spy_ret[~spy_ret.index.isin(cal["date"])] ** 2).mean())
    out, counts = {}, {}
    for e, g in cal.groupby("event"):
        r = spy_ret.reindex(g["date"]).dropna()  # all three are released before or during the US session: same-day reaction
        if len(r) >= 8:
            out[e] = float(np.sqrt(max(float((r**2).mean()) - base, 0.0)))
            counts[e] = int(len(r))
    return out, counts


def run(years=10):
    tickers = list(dict.fromkeys(sp500()["Symbol"].tolist() + nasdaq_sample(1000) + UNIVERSE))  # large + small caps
    px = yf_download(tickers + ["SPY"], period=f"{years}y")["Close"]
    extras = fetch_extras(tickers)
    si, ins = load_alt_data()
    data = panel(px, extras, tickers, alt={"si": si, "ins": ins})
    b, t = pooled_ols(data)
    w = shrink(b, t)
    macro, macro_n = macro_reactions(np.log(px["SPY"]).diff().dropna())
    result = {
        "created": str(date.today()), "years": years, "universe": int(data.index.get_level_values(1).nunique()),
        "observations": int(len(data)), "horizon_days": HORIZON,
        "weights": dict(zip(COLS, map(float, w))), "raw": dict(zip(COLS, map(float, b))), "t": dict(zip(COLS, map(float, t))),
        "oos": out_of_sample(data), "macro": macro, "macro_n": macro_n,
    }
    news = news_calibration(px, extras)
    if news:
        result["news"] = news
    try:
        result["erp"], result["erp_month"] = damodaran_erp()
    except Exception:
        pass  # keep the live fetch / default
    vx = yf_download(["SPY", *MKT_TENORS, *STOCK_VIX, *STOCK_VIX.values()], period="max")["Close"]
    result["vrp"] = vrp_measure(vx)
    old = json.loads(WEIGHTS_FILE.read_text(encoding="utf-8")) if WEIGHTS_FILE.exists() else {}
    # keep everything backtest.py / stack.py produced (thresholds, final variant, TimesFM levels...); replace only ours
    result = old | result
    WEIGHTS_FILE.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
