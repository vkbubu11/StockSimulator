"""Napi előszűrés a részvénykeresőhöz. Futtatás: python scan.py [--limit N] (teljes NASDAQ: kb. 10 perc)

Minden NASDAQ-részvényre ugyanazzal a szimulációval (faktormodell, GARCH-t, VIX-görbe, makroesemények, napon belüli
csúcsok, kalibrált árfolyam-jelzések), egyetlen tömeges árfolyam-letöltésből kiszámolja, mekkora eséllyel éri el
1, 3 és 6 hónapon belül a mai ár +1%…+100%-át. A gyorsjelentéseket és az elemzői adatokat (tickerenként külön
lekérés) itt kihagyja; azokkal a kereső a legjobb jelölteket a teljes modellel újraszámolja.
Kimenet: data/scan_latest.joblib (dátum + tábla: ticker, ár, volatilitás, horizont, esély a növekedési rács szerint;
coverage: hány papír sikerült és hány maradt ki okonként; problems: a kimaradt papírok ticker, reason, detail soronként).
Közös forráshibánál (lásd check) nem ír fájlt, a kilépési kód 1. A korábbi lista a régi dátumával megmarad.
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
MIN_DAYS = 260
REASONS = ("missing", "short", "stale", "invalid_price", "error")  # no price at all | < MIN_DAYS closes | no last-day close | <= 0 | exception
COMMON_SHARE, COMMON_MIN = 0.05, 3  # one exception type or missing prices on this many tickers is a source fault, not bad tickers


class SourceError(RuntimeError):
    """A shared input is missing or broken, so no valid list can be made."""


def data_gap(close, last):
    """Why the closes (NaN dropped) cannot be simulated as of the last session, or None."""
    if close.empty:
        return "missing"
    if close.index[-1] != last:
        return "stale"
    if len(close) < MIN_DAYS:
        return "short"
    return "invalid_price" if close.iloc[-1] <= 0 else None


def simulate_ticker(args):
    """(price, log returns, simulated paths) from the last close of df; None if data_gap finds the closes unusable."""
    tk, df, W, *curve = args  # curve: TimesFM volatility curve, if the backtest chose it
    close = df[tk].dropna()
    if data_gap(close, df.index[-1]):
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
    """(rows, reason, detail): rows is None if the ticker dropped out, with the reason from REASONS."""
    tk, df = args[:2]
    try:
        gap = data_gap(df[tk].dropna(), df.index[-1])
        if gap:
            return None, gap, ""
        price, rets, sim = simulate_ticker(args)
        hmax = np.maximum.accumulate(sim["high"] if sim["high"] is not None else sim["close"], axis=1)
        if not np.isfinite(hmax).all():
            raise ValueError("non-finite simulated price")  # would count as a 0% chance
        out = []
        for name, h in HORIZONS.items():
            m = hmax[:, h - 1] / price - 1  # best intraday gain reached within h days, per path
            out.append([tk, price, float(rets[tk].rolling(63, min_periods=60).std().iloc[-1] * np.sqrt(252)), h]
                       + [float((m >= g).mean()) for g in GRID])
        return out, None, ""
    except Exception as e:  # one bad ticker must not stop the scan; check() stops it if many fail alike
        return None, "error", f"{type(e).__name__}: {e}"


def check_sources(px, W):
    """Fail before the long run if an input shared by every ticker is unusable."""
    for s in ("SPY", "^IRX"):
        if s not in px or not np.isfinite(px[s].ffill().iloc[-1]):
            raise SourceError(f"Hiányzik a közös árfolyam: {s}.")
    try:
        macro_events(px.index[-1], px.index[-1] + pd.Timedelta(days=1), W.get("macro", {}))
    except Exception as e:
        raise SourceError(f"A makronaptár nem olvasható ({type(e).__name__}: {e}).") from e


def check(tickers, results):
    """(coverage counts, problems table) of a finished run. SourceError if a shared fault dropped the tickers."""
    problems = pd.DataFrame([(tk, reason, detail) for tk, (_, reason, detail) in zip(tickers, results) if reason],
                            columns=["ticker", "reason", "detail"])
    counts = problems["reason"].value_counts()
    coverage = dict(requested=len(tickers), ok=len(tickers) - len(problems), **{r: int(counts.get(r, 0)) for r in REASONS})
    if not coverage["ok"]:
        raise SourceError(f"Egyetlen papír sem számolható: {coverage}.")
    computed = coverage["ok"] + coverage["error"]
    kinds = problems.loc[problems["reason"] == "error", "detail"].str.split(":").str[0].value_counts()
    for kind, n, base in [*((k, n, computed) for k, n in kinds.items()), ("hiányzó árfolyam", coverage["missing"], len(tickers))]:
        if n >= max(COMMON_MIN, COMMON_SHARE * base):
            raise SourceError(f"Közös forráshiba gyanúja: {kind}, {n}/{base} papír. {coverage}")
    return coverage, problems


def main(limit=None):
    W = load_weights()
    tickers = nasdaq_list()["Symbol"].tolist()[:limit]
    from strategy.dashboard import last_close
    from sim import TRADING_DAY
    cutoff = last_close(pd.Timestamp.now(tz="UTC"), TRADING_DAY)
    raw = yf_download(tickers + ["SPY", *MKT_TENORS, "^IRX"], period="5y", actions=True)  # TimesFM needs 512 days of context
    raw = raw.loc[raw["Close"]["SPY"].notna() & (raw.index <= cutoff)]
    check_sources(raw["Close"], W)
    try:
        curves = tfm_curves(raw, tickers, W)
    except Exception as e:  # TimesFM failing must not stop the scan: GARCH as before
        print(f"TimesFM nem futott ({type(e).__name__}: {e}); GARCH-volatilitással szűrök.")
        curves = {}
    px = raw["Close"]
    ctx = px[[c for c in ["SPY", *MKT_TENORS, "^IRX"] if c in px]]
    tasks = [(tk, ctx.join(px[tk]), W, curves.get(tk)) for tk in tickers if tk in px]
    with ProcessPoolExecutor(6) as ex:
        found = dict(zip((t[0] for t in tasks), ex.map(scan_ticker, tasks, chunksize=8)))
    results = [found.get(tk, (None, "missing", "")) for tk in tickers]
    coverage, problems = check(tickers, results)
    rows = [r for res, _, _ in results for r in res or ()]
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
                 "tickers": coverage["ok"], "coverage": coverage, "problems": problems}, SCAN_FILE)
    print(f"{coverage['ok']}/{coverage['requested']} ticker szűrve, {px.index[-1].date()} záróárakkal -> {SCAN_FILE}. Kimaradt: "
          + ", ".join(f"{r} {coverage[r]}" for r in REASONS))


if __name__ == "__main__":
    try:
        main(int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None)
    except SourceError as e:
        print(f"Nincs új napi lista. {e}")
        sys.exit(1)
