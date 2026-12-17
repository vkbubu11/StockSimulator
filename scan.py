"""Napi előszűrés a részvénykeresőhöz. Futtatás: python scan.py [--limit N] (teljes NASDAQ: kb. 10 perc)

Minden NASDAQ-részvényre ugyanazzal a szimulációval (faktormodell, GARCH-t, VIX-görbe, makroesemények, napon belüli
csúcsok, kalibrált árfolyam-jelzések), egyetlen tömeges árfolyam-letöltésből kiszámolja, mekkora eséllyel éri el
1, 3 és 6 hónapon belül a mai ár +1%…+100%-át. A gyorsjelentéseket és az elemzői adatokat (tickerenként külön
lekérés) itt kihagyja; azokkal a kereső a legjobb jelölteket a teljes modellel újraszámolja.
Kimenet: data/scan_latest.joblib (dátum + tábla: ticker, ár, volatilitás, horizont, esély a növekedési rács szerint).
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import joblib
import numpy as np
import pandas as pd

from calibrate import nasdaq_list
from fundamentals import MIN_DV, MIN_PRICE, live_scores
from sim import (HERE, MKT_TENORS, drift_parts, factor_fit, fit_garch, load_weights, macro_events,
                 market_curve, scale_vols, simulate_full, tfm_curves, trading_days, yf_download)

HORIZONS = {"1 hónap": 21, "3 hónap": 63, "6 hónap": 126}
GRID = np.round(np.arange(0.01, 1.0001, 0.01), 2)  # +1% … +100%
SCAN_FILE = HERE / "data" / "scan_latest.joblib"
N_PATHS = 2000


def simulate_ticker(args):
    """(price, log returns, simulated paths) from the last close of df; None if the history is too short or stale."""
    tk, df, W, *curve = args  # curve: TimesFM volatility curve, if the backtest chose it
    close = df[tk].dropna()
    if len(close) < 260 or close.index[-1] != df.index[-1] or close.iloc[-1] <= 0:
        return None
    rets = np.log(df[[tk, "SPY"]]).diff()
    price, today = float(close.iloc[-1]), close.index[-1]
    N = max(HORIZONS.values())
    dates = trading_days(today + pd.Timedelta(days=1), today + pd.Timedelta(days=N * 2))[:N]
    b_m, _, _, resid = factor_fit(rets, tk, None)
    g_m, g_i = fit_garch(rets["SPY"]), fit_garch(resid)
    ev = macro_events(today, dates[-1], W.get("macro", {})).astype({"Piaci": bool})
    ev["Nap"] = np.minimum(dates.searchsorted(ev["Dátum"]), N - 1)
    row = df.ffill().iloc[-1]
    scale_vols(g_m, g_i, ev, N, market_curve(row), curve[0] if curve and curve[0] else [],
               {**W.get("vrp", {}), "stock": 1.0}, b_m, 0.0)
    mu, *_ = drift_parts(float(row["^IRX"]) / 100, W.get("erp", 0.045), b_m, close, None, None, today,
                         W["weights"], 0.0, 0.0, N)
    evl = list(zip(ev["Nap"], ev["Ugrás átlag"], ev["Ugrás szórás"], ev["Piaci"]))
    sim = simulate_full(price, N, mu, g_i, evl, N_PATHS, market=g_m, beta=b_m, intraday=W.get("intraday"))
    return price, rets, sim


def scan_ticker(args):
    tk = args[0]
    try:
        found = simulate_ticker(args)
        if found is None:
            return None
        price, rets, sim = found
        hmax = np.maximum.accumulate(sim["high"] if sim["high"] is not None else sim["close"], axis=1)
        out = []
        for name, h in HORIZONS.items():
            m = hmax[:, h - 1] / price - 1  # best intraday gain reached within h days, per path
            out.append([tk, price, float(rets[tk].rolling(63, min_periods=60).std().iloc[-1] * np.sqrt(252)), h]
                       + [float((m >= g).mean()) for g in GRID])
        return out
    except Exception:
        return None  # one bad ticker must not stop the scan


def main(limit=None):
    W = load_weights()
    tickers = nasdaq_list()["Symbol"].tolist()[:limit]
    from strategy.dashboard import last_close
    from sim import TRADING_DAY
    cutoff = last_close(pd.Timestamp.now(tz="UTC"), TRADING_DAY)
    raw = yf_download(tickers + ["SPY", *MKT_TENORS, "^IRX"], period="5y", actions=True)  # TimesFM needs 512 days of context
    raw = raw.loc[raw["Close"]["SPY"].notna() & (raw.index <= cutoff)]
    try:
        curves = tfm_curves(raw, tickers, W)
    except Exception as e:  # TimesFM failing must not stop the scan: GARCH as before
        print(f"TimesFM nem futott ({type(e).__name__}: {e}); GARCH-volatilitással szűrök.")
        curves = {}
    px = raw["Close"]
    ctx = px[[c for c in ["SPY", *MKT_TENORS, "^IRX"] if c in px]]
    tasks = [(tk, ctx.join(px[tk]), W, curves.get(tk)) for tk in tickers if tk in px]
    with ProcessPoolExecutor(6) as ex:
        rows = [r for res in ex.map(scan_ticker, tasks, chunksize=8) if res for r in res]
    table = pd.DataFrame(rows, columns=["ticker", "price", "rv63", "h"] + [f"g{int(round(g * 100))}" for g in GRID])
    table["dv20"] = table["ticker"].map((px * raw["Volume"]).rolling(20, min_periods=18).median().iloc[-1])  # median daily turnover, USD
    from strategy.selection import three_year_return
    table["ret3y"] = table["ticker"].map(three_year_return(px))  # empty if not listed 3 years ago
    one = table.drop_duplicates("ticker")
    universe = one.loc[(one["price"] >= MIN_PRICE) & (one["dv20"] >= MIN_DV), "ticker"]  # ranked as in fundamental_study.py
    try:
        s = live_scores(raw["Stock Splits"], universe, one.set_index("ticker")["price"])
        table["fund"], table["mc"] = table["ticker"].map(s["fund"]), table["ticker"].map(s["mc"])
    except Exception as e:  # no SEC data must not stop the scan
        print(f"Fundamentális pontszám kimaradt ({type(e).__name__}: {e}).")
    joblib.dump({"closed_session": True, "lag": 756, "date": str(px.index[-1].date()), "created": str(pd.Timestamp.now()), "table": table,
                 "tickers": int(table["ticker"].nunique())}, SCAN_FILE)
    print(f"{table['ticker'].nunique()} ticker szűrve, {px.index[-1].date()} záróárakkal -> {SCAN_FILE}")


if __name__ == "__main__":
    main(int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None)
