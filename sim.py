"""Adatgyűjtés (Yahoo Finance), hírek, technikai és fundamentális tényezők, faktormodell, GARCH-t és opciós
volatilitás, valamint Monte Carlo szimuláció."""
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from pandas.tseries.holiday import (AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr,
                                    USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday, sunday_to_monday)
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

HERE = Path(__file__).parent
WEIGHTS_FILE = HERE / "weights.json"
MACRO_FILE = HERE / "macro_events.csv"

# Fallbacks only: calibrate.py replaces them with measured values (weights.json).
ERP_DEFAULT = 0.045   # equity risk premium if Damodaran's file can't be read
SENT_MOVE = 0.01      # total log move over SENT_DAYS at sentiment = +1
SENT_DAYS = 10
W_EARN = 0.25         # earnings-day jump mean (in jump-std units) at sentiment = +1
EARN_GAP = pd.Timedelta(days=91)
ERP_URL = "https://pages.stern.nyu.edu/~adamodar/pc/implprem/ERPbymonth.xlsx"

TECH = {"trend200": "Ár vs SMA200", "golden": "SMA50 vs SMA200", "rsi": "RSI(14) túlvett/túladott",
        "macd": "MACD hisztogram", "mom": "12-1 havi momentum",
        "vol63": "Volatilitás (63 nap, évesített) – volatilitás-anomália", "rev21": "Előző havi hozam – rövid távú visszafordulás"}
FUND = {"target_up": "Elemzői konszenzus-célár potenciálja", "target_rev": "Célár-emelések/-csökkentések (30 nap)",
        "rating_rev": "Besorolás-javítások/-rontások (90 nap)", "surprise": "Utolsó EPS-meglepetés (PEAD)",
        "dtc": "Short-pozíció a napi forgalomhoz (days to cover, FINRA)",
        "ins_opp": "Opportunista bennfentes vételek − eladások (90 nap, SEC Form 4)",
        "ins_all": "Összes bennfentes vétel − eladás (90 nap, SEC Form 4)"}
FEATURES = TECH | FUND
SECTOR_ETF = {"Technology": "XLK", "Financial Services": "XLF", "Healthcare": "XLV", "Consumer Cyclical": "XLY",
              "Consumer Defensive": "XLP", "Energy": "XLE", "Industrials": "XLI", "Basic Materials": "XLB",
              "Real Estate": "XLRE", "Utilities": "XLU", "Communication Services": "XLC"}
EVENT_COLS = ["Esemény", "Dátum", "Ugrás átlag", "Ugrás szórás", "Megjegyzés", "Piaci"]


class NYSECalendar(AbstractHolidayCalendar):
    rules = [Holiday("Újév", month=1, day=1, observance=sunday_to_monday), USMartinLutherKingJr, USPresidentsDay,
             GoodFriday, USMemorialDay, Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
             Holiday("Függetlenség napja", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
             Holiday("Karácsony", month=12, day=25, observance=nearest_workday)]


# shortcut: NYSE holidays are used for every ticker; add exchange calendars if non-US listings matter.
TRADING_DAY = pd.offsets.CustomBusinessDay(calendar=NYSECalendar())


def trading_days(start, end):
    return pd.date_range(pd.Timestamp(start), pd.Timestamp(end), freq=TRADING_DAY)


def _try(f, default):
    try:
        return f()
    except Exception:
        return default


def yf_download(symbols, chunk=100, tries=4, **kw):
    """yf.download adagokban, a Yahoo túlterhelés-védelme (HTTP 429) miatt egyre hosszabb várakozással újrapróbálva
    a hiányzó tickereket. Vissza: (mező, ticker) oszlopú tábla, mint a yf.download-é."""
    import time
    symbols = list(dict.fromkeys(symbols))
    frames, missing = [], symbols
    for attempt in range(tries):
        got = []
        for i in range(0, len(missing), chunk):
            df = _try(lambda: yf.download(missing[i:i + chunk], auto_adjust=True, progress=False, threads=4, **kw), None)
            if df is not None and len(df):
                df = df.loc[:, df["Close"].notna().any().reindex(df.columns.get_level_values(1), fill_value=False).to_numpy()]
                frames.append(df)
                got += list(df["Close"].columns)
        missing = [s for s in missing if s not in set(got)]
        if not missing or attempt == tries - 1:
            break
        time.sleep(30 * 2 ** attempt)  # 30 s, 1, 2 min: Yahoo lifts a rate-limit block after a while
    if not frames:
        raise RuntimeError("A Yahoo Finance nem adott árfolyamot (túlterhelés vagy hálózati hiba); próbáld újra később.")
    out = pd.concat(frames, axis=1)
    return out.loc[:, ~out.columns.duplicated()].sort_index()


def load_weights():
    """Kalibrált súlyok (calibrate.py). Fájl nélkül nulla technikai súly és 0,8%-os makro-ugrás."""
    if WEIGHTS_FILE.exists():
        return json.loads(WEIGHTS_FILE.read_text(encoding="utf-8"))
    return {"weights": {f: 0.0 for f in FEATURES}, "macro": {}, "created": None}


# ---------- volatility: GARCH(1,1) with Student-t shocks ----------

def const_vol(sigma):
    return {"omega": sigma**2, "alpha": 0.0, "beta": 0.0, "nu": np.inf, "h1": sigma**2, "c": 1.0}


def fit_garch(r):
    """GARCH(1,1)-t napi log-hozamokra; tized-százalékos skálán illeszt, tizedes varianciát ad vissza."""
    r = r.dropna()
    try:
        from arch import arch_model
        res = arch_model(r * 100, mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
        p = res.params
        h1 = float(res.forecast(horizon=1, reindex=False).variance.iloc[-1, 0]) / 1e4
        return {"omega": p["omega"] / 1e4, "alpha": float(p["alpha[1]"]), "beta": float(p["beta[1]"]),
                "nu": max(float(p["nu"]), 3.0), "h1": h1, "c": 1.0}
    except Exception:  # too little data or no convergence: constant volatility
        return const_vol(max(float(r.std()), 1e-4))


def garch_expected(g, days):
    """Várható napi variancia a következő `days` napra (skálázás előtt)."""
    pers = g["alpha"] + g["beta"]
    if pers >= 0.999:
        return np.full(days, g["h1"])
    lr = g["omega"] / (1 - pers)
    return lr + pers ** np.arange(days) * (g["h1"] - lr)


def _z(rng, nu, n):
    return rng.standard_normal(n) if not np.isfinite(nu) else rng.standard_t(nu, n) * np.sqrt((nu - 2) / nu)


def simulate_full(price, days, mu, idio, events=(), n=5000, seed=0, market=None, beta=0.0, sector_sd=0.0, intraday=None):
    """Monte Carlo pályák. mu: napi log-drift (skalár vagy tömb). idio/market: GARCH-specifikáció (`c` skálával).
    events: [(nap, ugrás_átlag, ugrás_szórás, piaci)]; a piaci ugrás bétával hat a részvényre, az ugrás a nyitásnál történik.
    sector_sd: a szektortényező napi szórása, már a szektorbétával szorozva.
    intraday: {"overnight": nyitó résre jutó varianciahányad, "bridge": napközbeni híd varianciahányada} esetén a napi
    legmagasabb és legalacsonyabb árat is szimulálja (Brown-híd a nyitó és a záró ár között).
    Vissza: {"close", "high", "low"} (n × days); high/low None, ha nincs intraday."""
    rng = np.random.default_rng(seed)
    mu = np.broadcast_to(np.asarray(mu, float), (days,))
    by_day = {}
    for d, m, s, on_mkt in events:
        if 0 <= d < days:
            by_day.setdefault(d, []).append((m, s, on_mkt))
    close = np.empty((n, days))
    high = np.empty((n, days)) if intraday else None
    low = np.empty((n, days)) if intraday else None
    ci = np.broadcast_to(np.asarray(idio["c"], float), (days,))
    cm = np.broadcast_to(np.asarray(market["c"], float), (days,)) if market else None
    hi = np.full(n, idio["h1"])
    hm = np.full(n, market["h1"]) if market else None
    prev = np.full(n, np.log(price))
    for k in range(days):
        zi = np.sqrt(hi) * _z(rng, idio["nu"], n)
        dif, v = np.sqrt(ci[k]) * zi, ci[k] * hi
        hi = idio["omega"] + idio["alpha"] * zi**2 + idio["beta"] * hi
        if market:
            zm = np.sqrt(hm) * _z(rng, market["nu"], n)
            dif, v = dif + beta * np.sqrt(cm[k]) * zm, v + beta**2 * cm[k] * hm
            hm = market["omega"] + market["alpha"] * zm**2 + market["beta"] * hm
        if sector_sd:
            dif, v = dif + rng.normal(0, sector_sd, n), v + sector_sd**2
        jump = np.zeros(n)
        for m, s, on_mkt in by_day.get(k, ()):
            j = rng.normal(m, s, n)
            jump += beta * j if on_mkt else j
        c = prev + mu[k] - v / 2 + dif + jump
        close[:, k] = c
        if intraday:
            fo = intraday["overnight"]
            # split today's diffusion into the overnight gap and the session (Gaussian conditional on the total)
            o = prev + fo * (mu[k] - v / 2 + dif) + np.sqrt(fo * (1 - fo) * v) * rng.standard_normal(n) + jump
            vb = intraday["bridge"] * v
            mid, half2 = (o + c) / 2, ((o - c) / 2) ** 2
            # exact draws of a Brownian bridge's maximum and minimum between open and close
            high[:, k] = mid + np.sqrt(half2 - vb * np.log(rng.uniform(size=n)) / 2)
            low[:, k] = mid - np.sqrt(half2 - vb * np.log(rng.uniform(size=n)) / 2)
        prev = c
    out = {"close": price * np.exp(close - np.log(price)), "high": None, "low": None}
    if intraday:
        out["high"], out["low"] = np.exp(high), np.exp(low)
    return out


def simulate(price, target, days, mu, idio, events=(), n=5000, seed=0, market=None, beta=0.0, sector_sd=0.0, intraday=None):
    """simulate_full + az esélyek: (záróár-pályák, elérés esélye a horizonton, esély a horizont végén)."""
    sim = simulate_full(price, days, mu, idio, events, n, seed, market, beta, sector_sd, intraday)
    touch, end = target_probs(sim["close"], price, target, sim["high"], sim["low"])
    return sim["close"], float(touch[-1]), float(end)


def target_probs(paths, price, target, high=None, low=None):
    """(esély, hogy a célár a k. napig legalább egyszer teljesül — napi görbe; esély, hogy az utolsó napon teljesül).
    high/low megadásakor a napon belüli csúcs/mélypont is elérésnek számít, különben csak a záróár."""
    if target >= price:
        ext = paths if high is None else high
        hit, end = np.maximum.accumulate(ext, axis=1) >= target, paths[:, -1] >= target
    else:
        ext = paths if low is None else low
        hit, end = np.minimum.accumulate(ext, axis=1) <= target, paths[:, -1] <= target
    return hit.mean(0), float(end.mean())


# ---------- signals ----------

def signal_frame(close):
    """Napi technikai jelzések; ugyanez a definíció él élesben és a kalibrációban."""
    sma50, sma200 = close.rolling(50).mean(), close.rolling(200).mean()
    d = close.diff()
    gain, loss = d.clip(lower=0).ewm(alpha=1 / 14).mean(), -d.clip(upper=0).ewm(alpha=1 / 14).mean()
    rsi = 100 - 100 / (1 + gain / loss)
    macd = close.ewm(span=12).mean() - close.ewm(span=26).mean()
    return pd.DataFrame({
        "trend200": np.sign(close - sma200),
        "golden": np.sign(sma50 - sma200),
        "rsi": np.where(rsi > 70, -1.0, np.where(rsi < 30, 1.0, 0.0)),
        "macd": np.sign(macd - macd.ewm(span=9).mean()),
        "mom": np.log(close.shift(21) / close.shift(252)).clip(-1, 1),
        "vol63": (np.log(close).diff().rolling(63).std() * np.sqrt(252)).clip(0, 2),
        "rev21": np.log(close / close.shift(21)).clip(-0.5, 0.5),
    }, index=close.index).fillna(0.0)


def signal_table(values, weights, names):
    """Jelzések a kalibrált súlyokkal: (éves drift-hozzájárulás összesen, tábla)."""
    df = pd.DataFrame({"Mutató": list(names.values()), "Jelzés": [float(values.get(f, 0.0)) for f in names],
                       "Kalibrált súly (éves)": [weights.get(f, 0.0) for f in names]})
    df["Hozzájárulás (éves)"] = df["Jelzés"] * df["Kalibrált súly (éves)"] + 0.0  # no -0.00% in the UI
    return float(df["Hozzájárulás (éves)"].sum()), df


def indicators(close, weights):
    return signal_table(signal_frame(close).iloc[-1].to_dict(), weights, TECH)


def analyst_at(ud, d, price):
    """Elemzői jelzések a d napon, csak az addig ismert besorolás- és célármódosításokból (Yahoo upgrades_downgrades)."""
    out = {"target_up": 0.0, "target_rev": 0.0, "rating_rev": 0.0}
    if ud is None or not len(ud) or not price:
        return out
    past = ud[ud.index <= d]
    tg = past[(past.index > d - pd.Timedelta(days=365)) & (past["currentPriceTarget"] > 0)]
    latest = tg.groupby("Firm")["currentPriceTarget"].last()  # each firm's most recent target
    if len(latest):
        out["target_up"] = float(np.clip(latest.mean() / price - 1, -0.5, 1.0))
    m = tg[(tg.index > d - pd.Timedelta(days=30)) & (tg["priorPriceTarget"] > 0)]
    up, dn = int((m["currentPriceTarget"] > m["priorPriceTarget"]).sum()), int((m["currentPriceTarget"] < m["priorPriceTarget"]).sum())
    out["target_rev"] = (up - dn) / (up + dn) if up + dn else 0.0
    q = past[past.index > d - pd.Timedelta(days=90)]
    up, dn = int((q["Action"] == "up").sum()), int((q["Action"] == "down").sum())
    out["rating_rev"] = (up - dn) / (up + dn) if up + dn else 0.0
    return out


DTC_CENTER = np.log1p(2.5)  # a typical days-to-cover; missing data counts as typical (no signal)


def short_at(si, d):
    """A d napon már nyilvános legutóbbi FINRA short-adat: log(1 + days to cover), a tipikus értékhez képest.
    si: egy ticker sorai (known, dtc) időrendben; 45 napnál régebbi adat nem számít."""
    if si is None or not len(si):
        return 0.0
    k = si[(si["known"] <= d) & (si["known"] > d - pd.Timedelta(days=45))]
    if not len(k) or not np.isfinite(k["dtc"].iloc[-1]):
        return 0.0
    return float(np.clip(np.log1p(max(k["dtc"].iloc[-1], 0.0)), 0, 4) - DTC_CENTER)


def classify_insiders(tr):
    """Cohen–Malloy–Pomorski (2012): rutinszerű a bennfentes, ha az előző 3 naptári év mindegyikében ugyanabban a
    hónapban kereskedett; opportunista, ha mindhárom évben kereskedett, de nem így; különben besorolatlan.
    tr: (ticker, owner, trans_date, filed, code) sorok. Vissza: tr + "type" oszlop (routine / opp / new)."""
    tr = tr.copy()
    tr["y"], tr["m"] = tr["trans_date"].dt.year, tr["trans_date"].dt.month
    months = tr.groupby(["owner", "y"])["m"].apply(frozenset).to_dict()
    def kind(o, y):
        prev = [months.get((o, y - k)) for k in (1, 2, 3)]
        if any(p is None for p in prev):
            return "new"
        return "routine" if prev[0] & prev[1] & prev[2] else "opp"
    cache = {}
    tr["type"] = [cache.setdefault((o, y), kind(o, y)) for o, y in zip(tr["owner"], tr["y"])]
    return tr.drop(columns=["y", "m"])


def insider_at(ins, d, days=90):
    """Bennfentes vételek − eladások (bennfentesenként egy szavazat) a d napig bejelentett, utolsó `days` napos
    Form 4-ekből: {"ins_opp": csak opportunisták, "ins_all": mindenki}, mindkettő −1…+1."""
    out = {"ins_opp": 0.0, "ins_all": 0.0}
    if ins is None or not len(ins):
        return out
    w = ins[(ins["filed"] <= d) & (ins["filed"] > d - pd.Timedelta(days=days))]
    for key, sel in (("ins_all", w), ("ins_opp", w[w["type"] == "opp"])):
        net = sel.groupby("owner")["code"].agg(lambda c: (c == "P").sum() - (c == "S").sum())
        if len(net):
            out[key] = float(np.sign(net).sum() / len(net))
    return out


@__import__("functools").lru_cache(maxsize=1)
def load_alt_data():
    """FINRA short-adatok és SEC bennfentes tranzakciók tickerenként (ha a letöltők már lefutottak)."""
    si, ins = {}, {}
    f = HERE / "data" / "short_interest.csv.gz"
    if f.exists():
        d = pd.read_csv(f, parse_dates=["settle", "known"], keep_default_na=False, na_values=[""])
        si = {k: g.sort_values("known") for k, g in d.groupby("ticker")}
    f = HERE / "data" / "insider_trades.csv.gz"
    if f.exists():
        d = pd.read_csv(f, parse_dates=["trans_date", "filed"], keep_default_na=False, na_values=[""])
        d = classify_insiders(d.dropna(subset=["trans_date"]))
        ins = {k: g.sort_values("filed") for k, g in d.groupby("ticker")}
    return si, ins


def alt_values(si, ins, d):
    return {"dtc": short_at(si, d)} | insider_at(ins, d)


def surprise_at(ed, d):
    """A d nap előtt (szigorúan) közölt utolsó EPS-meglepetés, ha 91 napon belüli; ±50%-ra vágva."""
    if ed is None or not len(ed):
        return 0.0
    rep = ed[(ed.index < d) & ed["Reported EPS"].notna() & ed["Surprise(%)"].notna()]
    if not len(rep) or rep.index[-1] < d - pd.Timedelta(days=91):
        return 0.0
    return float(np.clip(rep["Surprise(%)"].iloc[-1] / 100, -0.5, 0.5))


def ticker_extras(t):
    """Elemzői előzmények és gyorsjelentés-történet időrendben, időzóna nélküli dátumokkal."""
    ud = _try(lambda: t.upgrades_downgrades.sort_index(), None)
    ed = _try(lambda: t.get_earnings_dates(limit=100), None)
    if ed is not None and len(ed):
        ed = ed.set_axis(ed.index.tz_localize(None).normalize()).sort_index()
    return ud, ed


def damodaran_erp_history():
    """Damodaran havi implikált amerikai kockázati prémiuma 2008 szeptembere óta (hónap eleje -> ERP)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # openpyxl complains about an Excel extension it skips
        x = pd.read_excel(ERP_URL, sheet_name="Historical ERP", header=0)
    v = x["ERP (T12m)"].map(lambda c: float(c.strip().rstrip("%")) / 100 if isinstance(c, str) and c.strip().endswith("%")
                            else pd.to_numeric(c, errors="coerce"))  # a few cells are typed as text like "4.06%"
    ok = v.notna() & pd.to_datetime(x.iloc[:, 0], errors="coerce").notna()
    return pd.Series(v[ok].to_numpy(float), index=pd.to_datetime(x.iloc[:, 0][ok]))


def damodaran_erp():
    """Aktuális implikált kockázati prémium: (érték, hónap)."""
    h = damodaran_erp_history()
    return float(h.iloc[-1]), str(h.index[-1].date())


# ---------- news ----------

def parse_news(raw):
    rows = []
    for n in raw or []:
        c = n.get("content") or n  # newer yfinance nests the article under "content"
        when = c.get("pubDate") or c.get("providerPublishTime")
        if isinstance(when, (int, float)):
            when = pd.to_datetime(when, unit="s", utc=True)
        else:
            when = pd.to_datetime(when, utc=True) if when else pd.Timestamp.now(tz="UTC")
        link = (c.get("canonicalUrl") or {}).get("url") or c.get("link", "")
        rows.append({"Dátum": when, "Cím": c.get("title") or "", "Összefoglaló": c.get("summary") or "", "Link": link})
    return pd.DataFrame(rows, columns=["Dátum", "Cím", "Összefoglaló", "Link"])


def news_sentiment(news):
    """Frissességgel súlyozott VADER sentiment [-1, 1]."""
    if news.empty:
        return 0.0, news.assign(Sentiment=[])
    sia = SentimentIntensityAnalyzer()
    news = news.assign(Sentiment=[sia.polarity_scores(f"{t}. {s}")["compound"]
                                  for t, s in zip(news["Cím"], news["Összefoglaló"])])
    age = ((pd.Timestamp.now(tz="UTC") - news["Dátum"]).dt.total_seconds() / 86400).clip(lower=0)
    return float(np.average(news["Sentiment"], weights=np.exp(-age / 7))), news


CLAUDE_MODEL = "claude-opus-5-5"
_NEWS = {"type": "object", "additionalProperties": False, "required": ["date", "title", "url", "sentiment"],
         "properties": {"date": {"type": "string"}, "title": {"type": "string"}, "url": {"type": "string"},
                        "sentiment": {"type": "number"}}}
_EVENT = {"type": "object", "additionalProperties": False,
          "required": ["date", "name", "expected_move_pct", "uncertainty_pct", "rationale"],
          "properties": {"date": {"type": "string"}, "name": {"type": "string"}, "expected_move_pct": {"type": "number"},
                         "uncertainty_pct": {"type": "number"}, "rationale": {"type": "string"}}}
RESEARCH_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["sentiment", "summary", "news", "events"],
                   "properties": {"sentiment": {"type": "number"}, "summary": {"type": "string"},
                                  "news": {"type": "array", "items": _NEWS}, "events": {"type": "array", "items": _EVENT}}}
RESEARCH_SYSTEM = ("You are an equity research assistant. Use web search to find current, factual information. "
                   "Only list events whose date is announced or follows an established schedule.")


def claude_research(name, ticker, today, end, price, known, api_key=None):
    """Hírek + sentiment + időtávba eső események webes kereséssel. Nyers JSON dict-et ad vissza."""
    import anthropic
    prompt = f"""Company: {name} ({ticker}). Today: {pd.Timestamp.now():%Y-%m-%d}. Last close: {price:.2f} on {today:%Y-%m-%d}.
Simulation horizon: {today:%Y-%m-%d} to {end:%Y-%m-%d}.
Already modeled events (do NOT repeat them): {known or "none"}.

1. Search the latest news (about the last 2 weeks) on this company. Score each article that is mainly about this company
   from -1 (very bearish for the stock) to +1 (very bullish). Skip articles that only mention it in passing.
2. sentiment: overall score from -1 to +1, weighting recent and material news more.
3. events: scheduled events inside the horizon that could move this stock and are not in the list above: company
   (product launches, investor days, legal or regulatory decisions, index changes), sector or other macro events.
   For each give date (YYYY-MM-DD), expected_move_pct (signed mean % price move that day) and uncertainty_pct
   (standard deviation of that day's % move; realistic, usually 0.5-5).
4. summary: 2-4 sentences in Hungarian on what drives the stock now."""
    client = anthropic.Anthropic(api_key=api_key or None)  # None: ANTHROPIC_API_KEY env or `ant auth login` profile
    messages = [{"role": "user", "content": prompt}]
    for _ in range(5):  # server-side web search may pause a long turn; resend to continue it
        resp = client.beta.messages.create(
            model=CLAUDE_MODEL, max_tokens=16000, system=RESEARCH_SYSTEM, messages=messages,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            tools=[{"type": "web_search_20260318", "name": "web_search", "max_uses": 8}],
            output_config={"format": {"type": "json_schema", "schema": RESEARCH_SCHEMA}})
        if resp.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": resp.content})
    if resp.stop_reason in ("refusal", "max_tokens", "pause_turn"):
        raise RuntimeError(f"a Claude-válasz nem teljes (stop_reason={resp.stop_reason})")
    text = ""
    for b in resp.content:  # the JSON is the text after the last tool block
        text = text + b.text if b.type == "text" else ""
    return json.loads(text)


def parse_research(data, today, end):
    """Claude-válasz ellenőrzése és átalakítása: (sentiment, összefoglaló, hírek, eseménysorok)."""
    num = lambda v, lo, hi: float(np.clip(float(v), lo, hi))
    news = pd.DataFrame([{"Dátum": pd.to_datetime(n["date"], utc=True, errors="coerce"), "Cím": n["title"],
                          "Összefoglaló": "", "Link": n["url"], "Sentiment": num(n["sentiment"], -1, 1)}
                         for n in data["news"]], columns=["Dátum", "Cím", "Összefoglaló", "Link", "Sentiment"])
    rows = []
    for e in data["events"]:
        d = pd.to_datetime(e["date"], errors="coerce")
        if pd.isna(d) or not today < d <= end:
            continue
        m, s = num(e["expected_move_pct"], -50, 50) / 100, num(abs(e["uncertainty_pct"]), 0, 50) / 100
        rows.append((e["name"], d.normalize(), np.log1p(m), s, f"Claude: {m:+.1%} ±{s:.1%} · {e['rationale']}", False))
    return num(data["sentiment"], -1, 1), data["summary"], news, rows


# ---------- events ----------

def _repeat(first, gap, today, end):
    while first <= today:
        first += gap
    out = []
    while first <= end:
        out.append(first)
        first += gap
    return out


def build_events(t, lr, price, sigma, sent, today, end, earn_df=None):
    """Céges események: gyorsjelentések (múltbeli reakció mérete) és osztalékok."""
    cal = _try(lambda: t.calendar, {}) or {}
    rows = []
    ed = earn_df.index if earn_df is not None and len(earn_df) else pd.DatetimeIndex([])
    ed = ed.union(pd.DatetimeIndex([pd.Timestamp(d) for d in cal.get("Earnings Date", [])]))
    rows += earnings_rows(ed, lr, sigma, today, end, W_EARN * sent)

    divs = _try(lambda: t.dividends, pd.Series(dtype=float))
    if len(divs):
        di = divs.index.tz_localize(None).normalize()
        if di[-1] > today - pd.Timedelta(days=400):  # still paying
            gap = pd.Timedelta(days=max(7, int(di[-8:].to_series().diff().dt.days.median()))) if len(di) > 1 else pd.Timedelta(days=365)
            nxt = cal.get("Ex-Dividend Date")
            first = pd.Timestamp(nxt) if nxt and pd.Timestamp(nxt) > today else di[-1]
            amt = float(divs.iloc[-1])
            for d in _repeat(first, gap, today, end):
                rows.append(("Osztalék (ex-div)", d, np.log(1 - amt / price), 0.0, f"{amt:.2f} / részvény", False))
    return pd.DataFrame(rows, columns=EVENT_COLS)


def earnings_rows(ed, lr, sigma, today, end, tilt=0.0):
    """Gyorsjelentések a horizonton: ismert dátumok, utánuk negyedéves vetítés; ugrás = a múltbeli reakciók RMS-e."""
    past = ed[ed <= today][-12:]
    moves = [lr.loc[d:].iloc[:2].abs().max() for d in past if len(lr.loc[d:today])]  # after-close reports react next day
    earn_std = float(np.sqrt(np.mean(np.square(moves)))) if len(moves) >= 2 else 3 * sigma
    if not len(ed):
        return []
    fut = ed[(ed > today) & (ed <= end)]
    dates = list(fut) + [d for d in _repeat((fut.max() if len(fut) else ed.max()), EARN_GAP, today, end) if not len(fut) or d > fut.max() + pd.Timedelta(days=45)]
    return [("Gyorsjelentés", d, tilt * earn_std, earn_std, f"Múltbeli reakció ±{earn_std:.1%}", False) for d in dates]


def macro_events(today, end, macro_std):
    """FOMC, CPI, NFP a hivatalos naptárból; az ugrás szórása az S&P 500 múltbeli reakciójából kalibrált."""
    cal = pd.read_csv(MACRO_FILE, comment="#", parse_dates=["date"])
    cal = cal[(cal["date"] > today) & (cal["date"] <= end)]
    rows = [(e, d, 0.0, macro_std.get(e, 0.008), f"S&P 500 múltbeli reakció ±{macro_std.get(e, 0.008):.2%}", True)
            for d, e in zip(cal["date"], cal["event"])]
    return pd.DataFrame(rows, columns=EVENT_COLS)


def custom_events(items, today, end):
    """Felhasználói események: [{Dátum, Név, Várható hatás %, Bizonytalanság %}]."""
    rows = []
    for e in items or []:
        d = pd.to_datetime(e.get("Dátum"), errors="coerce")
        m, s = e.get("Várható hatás %"), e.get("Bizonytalanság %")
        if pd.isna(d) or not today < d <= end or m is None or pd.isna(m):
            continue
        m, s = float(np.clip(m, -90, 300)) / 100, abs(float(0 if s is None or pd.isna(s) else s)) / 100
        rows.append((e.get("Név") or "Saját esemény", d.normalize(), np.log1p(m), s, f"Saját: {m:+.1%} ±{s:.1%}", False))
    return pd.DataFrame(rows, columns=EVENT_COLS)


# ---------- options ----------

def _atm_iv(chain, price):
    ivs = []
    for df in (chain.calls, chain.puts):
        df = df[(df["impliedVolatility"] > 0.01) & (df["impliedVolatility"] < 5) & (df["bid"] > 0)]
        if len(df):
            ivs += list(df.iloc[(df["strike"] - price).abs().argsort()[:2]]["impliedVolatility"])
    return float(np.mean(ivs)) if ivs else np.nan


def option_ivs(t, price, today, want):
    """ATM implikált volatilitás a `want` (kereskedési napok) körüli lejáratokra: [(napok, iv)]."""
    exps = []
    for e in _try(lambda: t.options, ()):
        T = len(trading_days(today + pd.Timedelta(days=1), e))
        if T >= 2:  # 0-1 day options carry noisy IV
            exps.append((T, e))
    chosen = set()
    for lo_t, hi_t in want:
        lo, hi = [x for x in exps if x[0] <= lo_t], [x for x in exps if x[0] >= hi_t]
        chosen.update(([lo[-1]] if lo else []) + ([hi[0]] if hi else []))
    out = [(T, _try(lambda: _atm_iv(t.option_chain(e), price), np.nan)) for T, e in sorted(chosen)]
    return [(T, iv) for T, iv in out if np.isfinite(iv)]


def tfm_curve(cum, level):
    """TimesFM kumulált napi variancia (252 nap) -> [(napok, évesített vol)] a horizontokra, a 2023 előtti esetekből
    illesztett szintszorzóval (rövidebb horizonton az 1 hónapos szorzó)."""
    ks = sorted(int(k) for k in level)
    lv = lambda T: float(np.interp(T, ks, [level[str(k)] for k in ks]))
    return [(T, float(np.sqrt(cum[T - 1] * lv(T) * 252 / T))) for T in (5, 10, 21, 63, 126, 252)]


def tfm_curves(raw, tickers, W):
    """Élő TimesFM 3 volatilitásgörbe részvényenként (egy kötegben, ~30 s modell-betöltés), csak ha a visszamérés ezt
    választotta. A visszamérés esetei ugyanígy épülnek (backtest.tfm_forecasts). Hiány/hiba esetén üres: GARCH marad."""
    import tfm_bridge
    if not (W.get("backtest", {}).get("use_tfm") and "tfm" in W and tfm_bridge.available()):
        return {}
    vix = (raw["Close"]["^VIX"] / 100) ** 2 / 252
    spy_v = daily_variance(*(raw[f]["SPY"] for f in ("Open", "High", "Low", "Close")))
    keys, ctx, vx, sp = [], [], [], []
    for tk in tickers:
        c = raw["Close"][tk].dropna() if tk in raw["Close"] else pd.Series(dtype=float)
        if len(c) < tfm_bridge.CTX:
            continue  # too short a history; the backtest had no TimesFM forecast for these either
        v = daily_variance(*(raw[f][tk].reindex(c.index) for f in ("Open", "High", "Low")), c)
        a, b, e = tfm_bridge.build_context(v.to_numpy(), vix.reindex(c.index).ffill().bfill().to_numpy(),
                                           spy_v.reindex(c.index).ffill().bfill().to_numpy())
        keys.append(tk); ctx.append(a); vx.append(b); sp.append(e)
    if not keys:
        return {}
    cum = np.cumsum(tfm_bridge.forecast(ctx, vx, sp, timeout=3600), axis=1)
    return {tk: tfm_curve(c, W["tfm"]["level"]) for tk, c in zip(keys, cum)}


def implied_total_var(curve, T):
    """Teljes implikált variancia T napra: lineáris interpoláció total variance-ben, a végeken lapos IV."""
    Ts, w = np.array([c[0] for c in curve]), np.array([c[1] ** 2 * c[0] / 252 for c in curve])
    if T <= Ts[0]:
        return curve[0][1] ** 2 * T / 252
    if T >= Ts[-1]:
        return curve[-1][1] ** 2 * T / 252
    return float(np.interp(T, Ts, w))


# ---------- fundamentals ----------

def fundamentals(t, info, price, ud, ed, today, weights):
    """Elemzői és fundamentális jelzések (kalibrált súllyal) + tájékoztató értékeltségi tábla."""
    vals = analyst_at(ud, today, price) | {"surprise": surprise_at(ed, today + pd.Timedelta(days=1))}
    tilt, sig = signal_table({k: vals.get(k, 0.0) for k in FUND}, weights, FUND)
    rev = _try(lambda: t.eps_revisions.loc["0y"], None)
    up = float(np.nan_to_num(rev.get("upLast30days", 0))) if rev is not None else 0.0
    down = float(np.nan_to_num(next((rev[c] for c in rev.index if str(c).lower().startswith("downlast30")), 0))) if rev is not None else 0.0
    tr = _try(lambda: t.eps_trend.loc["0y"], None)
    eps_chg = _try(lambda: tr["current"] / tr["30daysAgo"] - 1, np.nan)
    fmt = lambda v, f: "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f.format(v)
    tgt = info.get("targetMeanPrice")
    info_df = pd.DataFrame([
        ("Elemzői átlagos célár (Yahoo)", fmt(tgt, "{:.2f}") + (f" ({tgt / price - 1:+.1%})" if tgt else "")),
        ("Elemzők száma", fmt(info.get("numberOfAnalystOpinions"), "{}")),
        ("Ajánlás (1 = erős vétel, 5 = eladás)", fmt(info.get("recommendationMean"), "{:.2f}")),
        ("Idei EPS-becslés változása (30 nap)", fmt(eps_chg, "{:+.2%}")),
        ("EPS-becslésemelés / -csökkentés (30 nap)", f"{up:.0f} / {down:.0f}"),
        ("P/E (múltbeli)", fmt(info.get("trailingPE"), "{:.1f}")),
        ("P/E (előretekintő)", fmt(info.get("forwardPE"), "{:.1f}")),
        ("PEG", fmt(info.get("pegRatio"), "{:.2f}")),
        ("P/B", fmt(info.get("priceToBook"), "{:.2f}")),
    ], columns=["Mutató", "Érték"])
    return tilt, sig, info_df


# ---------- main ----------

MKT_TENORS = {"^VIX": 21, "^VIX3M": 63, "^VIX6M": 126, "^VIX1Y": 252}
HAR_LAGS = (1, 5, 22, 63)
HAR_HORIZONS = (21, 63, 126, 252)


def daily_variance(o, h, l, c):
    """Napi variancia-becslés OHLC-ből: nyitó rés² + Garman–Klass napközbeni variancia (pontosabb, mint a záró-záró r²)."""
    gap = np.log(o / c.shift(1))
    gk = 0.5 * np.log(h / l) ** 2 - (2 * np.log(2) - 1) * np.log(c / o) ** 2
    return (gap**2 + gk.clip(lower=0)).clip(lower=1e-8)


def har_features(v):
    """Log-HAR magyarázók: az utolsó 1, 5, 22 és 63 nap átlagos napi varianciájának logaritmusa."""
    return pd.DataFrame({f"l{k}": np.log(v.rolling(k).mean()) for k in HAR_LAGS})


def har_targets(close, T):
    """A következő T nap átlagos napi záró-záró négyzetes hozamának logaritmusa (ezt kell a szimulációnak eltalálnia)."""
    r2 = np.log(close).diff() ** 2
    return np.log((r2[::-1].rolling(T).sum()[::-1].shift(-1) / T).clip(lower=1e-8))


def har_fit(rows):
    """Közös (sok részvényes) log-HAR horizontonként: {T: {"coef": [...], "s2": reziduális variancia}}."""
    out = {}
    for T, g in rows.groupby("T"):
        X = np.column_stack([np.ones(len(g))] + [g[f"l{k}"] for k in HAR_LAGS])
        b = np.linalg.lstsq(X, g["y"].to_numpy(), rcond=None)[0]
        out[str(int(T))] = {"coef": b.tolist(), "s2": float(np.var(g["y"].to_numpy() - X @ b))}
    return out


def har_curve(model, feats):
    """[(napok, évesített vol)] a log-HAR modellből; a lognormális torzítást exp(s²/2) korrigálja."""
    if not model or feats is None or not np.all(np.isfinite([feats[f"l{k}"] for k in HAR_LAGS])):
        return []
    x = np.array([1.0] + [feats[f"l{k}"] for k in HAR_LAGS])
    return [(int(T), float(np.sqrt(np.exp(x @ np.array(m["coef"]) + m["s2"] / 2) * 252))) for T, m in sorted(model.items(), key=lambda kv: int(kv[0]))]


def factor_fit(rets, ticker, etf):
    """Béta az S&P 500-hoz és a szektor piactól független részéhez az utolsó 2 évből; egyedi (reziduális) hozam."""
    if etf and (etf not in rets or rets[etf].iloc[-504:].notna().sum() < 120):
        etf = None  # sector ETF too young for this window (e.g. XLC before 2018)
    j = rets.dropna(subset=[c for c in (ticker, "SPY", etf) if c]).iloc[-504:]
    if etf and len(j) < 60:  # no common history with the sector ETF: market factor only
        etf = None
        j = rets.dropna(subset=[ticker, "SPY"]).iloc[-504:]
    if len(j) < 20:  # too little history for a regression: assume beta 1, all else stock-specific
        return 1.0, 0.0, 0.0, (rets[ticker] - rets["SPY"]).dropna()
    rm = j["SPY"]
    X, be = [np.ones(len(j)), rm], 0.0
    if etf and ticker != etf:
        be = np.polyfit(rm, j[etf], 1)[0]
        X.append(j[etf] - be * rm)
    coef = np.linalg.lstsq(np.column_stack(X), j[ticker], rcond=None)[0]
    b_m, b_e = float(coef[1]), float(coef[2]) if len(coef) > 2 else 0.0
    sector_sd = abs(b_e) * float(X[2].std()) if len(X) > 2 else 0.0
    rs = rets.dropna(subset=[ticker, "SPY"])
    resid = rs[ticker] - b_m * rs["SPY"] - (b_e * (rs[etf] - be * rs["SPY"]).fillna(0) if len(X) > 2 else 0)
    return b_m, b_e, sector_sd, resid


def vrp_ratio(table, T):
    """A mért (tényleges / implikált) varianciaarány a T napos horizonthoz, lineárisan interpolálva."""
    if not table:
        return 1.0
    ks = sorted((int(k), v) for k, v in table.items())
    return float(np.interp(T, [k for k, _ in ks], [v for _, v in ks]))


def _daily_scale(target_cum, expected):
    """Napi skálák, amelyekkel a GARCH várható kumulált varianciája a cél-görbét követi."""
    inc = np.diff(np.concatenate([[0.0], np.maximum.accumulate(target_cum)]))
    return np.clip(inc / expected, 0.25, 4.0)


def scale_vols(g_m, g_i, events, N, mkt_curve, stock_curve, vrp, b_m, sector_sd):
    """Piaci és egyedi volatilitás napi skálázása az implikált görbékhez, a volatilitási prémiummal korrigálva.
    A már külön modellezett eseményugrások varianciáját levonja, hogy ne számoljuk kétszer."""
    k = np.arange(1, N + 1)
    Em, Ei = garch_expected(g_m, N), garch_expected(g_i, N)
    day = events["Nap"].to_numpy() if len(events) else np.array([], int)
    var = events["Ugrás szórás"].to_numpy() ** 2 if len(events) else np.array([])
    mk = events["Piaci"].to_numpy(bool) if len(events) else np.array([], bool)
    cum = lambda sel: np.array([var[sel & (day < x)].sum() for x in k])
    mkt_cum = np.cumsum(Em)
    if mkt_curve:
        tot = np.array([vrp_ratio(vrp.get("market"), x) * implied_total_var(mkt_curve, x) for x in k])
        g_m["c"] = _daily_scale(np.maximum(tot - cum(mk), 0.5 * tot), Em)
        mkt_cum = np.cumsum(g_m["c"] * Em)
    if stock_curve:
        tot = vrp.get("stock", 1.0) * np.array([implied_total_var(stock_curve, x) for x in k])
        idio = tot - b_m**2 * (mkt_cum + cum(mk)) - sector_sd**2 * k - cum(~mk)
        g_i["c"] = _daily_scale(np.maximum(idio, 0.25 * np.cumsum(Ei)), Ei)
    return Em, Ei


def drift_parts(rf, erp, b_m, close, ud, ed, today, weights, sent, sent_move, N, erp_src="Damodaran", si=None, ins=None):
    """Napi drift és a felbontása: kockázatmentes hozam + béta × prémium + kalibrált jelzések + hírhangulat."""
    tech, ind = indicators(close, weights)
    vals = (analyst_at(ud, today, float(close.iloc[-1])) | {"surprise": surprise_at(ed, today + pd.Timedelta(days=1))}
            | alt_values(si, ins, today))
    _, fsig = signal_table(vals, weights, FUND)
    annual = [("Kockázatmentes hozam (T-bill)", rf, "piaci adat"),
              (f"Piaci kockázati prémium (béta {b_m:.2f} × {erp:.2%})", b_m * erp, f"béta: mért, prémium: {erp_src}")]
    annual += [(lab, c, "kalibrált") for df in (ind, fsig) for lab, c in zip(df["Mutató"], df["Hozzájárulás (éves)"])]
    yrs = N / 252
    drift = pd.DataFrame([(a, v * yrs, src) for a, v, src in annual] +
                         [(f"Hír-sentiment ({sent:+.2f}), első {SENT_DAYS} nap", sent_move * sent, "kalibrált (FNSPID)")],
                         columns=["Tényező", "Hatás az időtávon", "Forrás"])
    mu = np.full(N, sum(v for _, v, _ in annual) / 252)
    mu[:SENT_DAYS] += sent_move * sent / min(SENT_DAYS, N)
    return mu, drift, ind, fsig


STACK_FEATS = ["lp", "log_h", "log_m", "dist", "rv21", "rv_ratio", "mom", "ret21", "vix", "vix_slope", "spy_dd"]


def state_frame(close, spy, vix, vix3m):
    """Napi piaci és részvény-állapotjelzők a második (gépi tanuló) réteghez; élesben és a tanításban ugyanez."""
    lr = np.log(close).diff()
    rv21 = lr.rolling(21).std() * np.sqrt(252)
    spy = spy.reindex(close.index).ffill()
    return pd.DataFrame({
        "rv21": rv21,
        "rv_ratio": np.log(rv21 / (lr.rolling(252).std() * np.sqrt(252))),
        "mom": np.log(close.shift(21) / close.shift(252)),
        "ret21": np.log(close / close.shift(21)),
        "vix": vix.reindex(close.index).ffill() / 100,
        "vix_slope": np.log(vix3m / vix).reindex(close.index).ffill(),
        "spy_dd": np.log(spy / spy.rolling(252, min_periods=20).max()),
    }, index=close.index)


def stack_matrix(state, p, h, mult):
    """A második réteg bemenete: a szimuláció esélye + horizont + célár-távolság + állapotjelzők."""
    p, h, mult = (np.broadcast_to(np.asarray(x, float), np.broadcast(p, h, mult).shape) for x in (p, h, mult))
    q = np.clip(p, 0.002, 0.998)
    rv = np.asarray(state["rv21"], float)
    cols = {"lp": np.log(q / (1 - q)), "log_h": np.log(h), "log_m": np.log(mult),
            "dist": np.log(mult) / (rv / np.sqrt(252) * np.sqrt(h))}
    cols |= {k: np.broadcast_to(np.asarray(state[k], float), p.shape) for k in STACK_FEATS[4:]}
    return np.column_stack([cols[k] for k in STACK_FEATS])


def stack_prob(models, kind, state, p, h, mult):
    """A második réteg esélye, ha a visszamérés szerint javít; különben a szimuláció esélye változatlan."""
    m = (models or {}).get(kind)
    if m is None or state is None or not np.all(np.isfinite([state[k] for k in STACK_FEATS[4:]])):
        return np.asarray(p, float)
    return m.predict_proba(stack_matrix(state, p, h, mult))[:, 1]


def load_stack(W):
    """A mentett második rétegű modellek (csak azok a fajták, amelyeken a visszamérés javulást mért)."""
    import joblib
    out = {}
    for kind, info in W.get("stack", {}).get("kinds", {}).items():
        f = HERE / "data" / f"stack_{kind}.joblib"
        if info.get("use") and f.exists():
            out[kind] = joblib.load(f)
    return out


VERDICT_HORIZONS = (5, 10, 21, 63, 126, 252)  # the horizons the backtest measured


def vol_bucket(rv, cuts):
    """Volatilitási csoport: 0 = alacsony, 1 = közepes, 2 = magas (a visszamérési minta harmadolópontjai szerint)."""
    return int(np.searchsorted(cuts, rv))


def find_verdict(vd, N, rv, g=None):
    """A legközelebbi visszamért horizont, a részvény mostani volatilitási csoportja és (finom beosztásnál) a célár
    nagysága (g = célár / ár − 1) szerinti küszöbök; None, ha nincs ilyen csoport."""
    if not vd:
        return None
    h = min(VERDICT_HORIZONS, key=lambda x: abs(np.log(N / x)))
    b = vol_bucket(rv, vd["vol_cuts"])
    edges = vd.get("g_edges")
    gb = int(np.searchsorted(edges, g if g is not None else 0)) if edges else None
    c = vd["cells"].get(f"{h}|{b}" if edges is None else f"{h}|{b}|{gb}")
    return None if c is None else c | {"h": h, "bucket": b, "g_bucket": gb, "n_vol": len(vd["vol_cuts"]) + 1}


EMP_LOOKBACK, EMP_MAX_H = 756, 252  # 3 years of history, horizons up to 1 year


def empirical_paths(close, high):
    """Minden múltbeli napra (t) a következő 1…252 nap legjobb eredménye a t napi záróhoz képest:
    "touch" = napon belüli csúcs, "touch_close" = záróár maximuma, "end" = a k. napi záró. Az adatsor végén NaN."""
    c, h = np.asarray(close, float), np.asarray(high, float)
    pad = lambda x: np.concatenate([x[1:], np.full(EMP_MAX_H, np.nan)])
    win = lambda x: np.lib.stride_tricks.sliding_window_view(pad(x), EMP_MAX_H)[: len(c)]
    base = c[:, None]
    return {"touch": np.fmax.accumulate(win(h), axis=1) / base - 1,
            "touch_close": np.fmax.accumulate(win(c), axis=1) / base - 1,
            "end": win(c) / base - 1}


def empirical_prob(mats, kind, i, h, g, lookback=EMP_LOOKBACK):
    """A részvény saját múltjából: az i. nap előtti `lookback` napban hányszor ért el h nap alatt legalább g emelkedést
    (csak az i. napig már lezárult ablakok számítanak). Laplace-simítással: (találat + 1) / (n + 2)."""
    m = mats[kind]
    lo, hi = max(0, i - lookback), i - h  # window [t+1, t+h] must have ended by day i
    if hi < lo:
        return np.nan
    x = m[lo:hi + 1, h - 1]
    x = x[np.isfinite(x)]
    return (float((x >= g).sum()) + 1) / (len(x) + 2) if len(x) else np.nan


def final_prob(p, emp, h, rv, spec):
    """A visszamérésben nyertes végső esély: "model" (változatlan), "group" (Platt horizont × volatilitás csoportonként)
    vagy "blend" (logisztikus keverék a modell és a részvény saját múltja között)."""
    if not spec or spec.get("method") == "model":
        return np.asarray(p, float)
    lp = np.log(np.clip(p, 0.002, 0.998) / (1 - np.clip(p, 0.002, 0.998)))
    if spec["method"] == "group":
        c = spec["cells"].get(f"{min(VERDICT_HORIZONS, key=lambda x: abs(np.log(h / x)))}|{vol_bucket(rv, spec['vol_cuts'])}")
        return np.asarray(p, float) if c is None else 1 / (1 + np.exp(-(c["a"] + c["b"] * lp)))
    if spec["method"] == "blend":
        if emp is None or not np.all(np.isfinite(emp)):
            return np.asarray(p, float)
        q = np.clip(emp, 0.002, 0.998)
        le, lh = np.log(q / (1 - q)), np.log(np.asarray(h, float) / 21)
        w = spec["coef"]
        return 1 / (1 + np.exp(-(w[0] + w[1] * lp + w[2] * le + w[3] * lp * lh + w[4] * le * lh)))
    return np.asarray(p, float)


def calibrate_prob(p, cal):
    """A visszamérésből illesztett Platt-korrekció: logit(p') = a + b·logit(p)."""
    if not cal:
        return p
    q = np.clip(p, 0.002, 0.998)
    return float(1 / (1 + np.exp(-(cal["a"] + cal["b"] * np.log(q / (1 - q))))))


def market_curve(row):
    """[(napok, implikált vol)] a VIX-család egy napi sorából."""
    return [(T, float(row[s]) / 100) for s, T in MKT_TENORS.items() if s in row and np.isfinite(row[s])]


def analyze(ticker, target, end_date, n=5000, mode="free", api_key=None, user_events=None, intraday=True):
    """mode: "free" = helyi VADER a Yahoo-híreken, "claude" = Claude webes kutatás (hibánál visszaesik "free"-re).
    intraday: a napon belüli csúcs/mélypont is elérésnek számít (különben csak a záróár)."""
    t = yf.Ticker(ticker)
    info = _try(lambda: t.info, {}) or {}
    name, etf = info.get("longName", ticker), SECTOR_ETF.get(info.get("sector"))
    syms = list(dict.fromkeys([ticker, "SPY"] + ([etf] if etf else []) + list(MKT_TENORS) + ["^IRX"]))
    raw = yf_download(syms, period="5y")
    px = raw["Close"]
    close = px[ticker].dropna() if ticker in px else pd.Series(dtype=float)
    if close.empty:
        raise ValueError(f"Nincs árfolyamadat ehhez a tickerhez: {ticker}")
    rets = np.log(px[[c for c in syms if not c.startswith("^")]]).diff()
    lr = rets[ticker].dropna()
    price, today = float(close.iloc[-1]), close.index[-1]
    sigma = float(lr.iloc[-126:].std())
    if target <= price:
        raise ValueError(f"Csak long célár adható meg: a célárnak a mostani ár ({price:.2f}) fölött kell lennie.")

    dates = trading_days(today + pd.Timedelta(days=1), end_date)
    if len(dates) == 0:
        raise ValueError("A szimuláció végének az utolsó záróár utáni kereskedési napra kell esnie.")
    N, end = len(dates), dates[-1]
    W = load_weights()
    sent_move, w_earn = W.get("news", {}).get("move", SENT_MOVE), W.get("news", {}).get("earn_tilt", W_EARN)
    ud, ed = ticker_extras(t)

    b_m, b_e, sector_sd, resid = factor_fit(rets, ticker, etf)
    g_m, g_i = fit_garch(rets["SPY"]), fit_garch(resid)

    # Hírek, események
    sent, news = news_sentiment(parse_news(_try(lambda: t.news, [])))
    comp = build_events(t, lr, price, sigma, sent, today, end, ed)
    macro = macro_events(today, end, W.get("macro", {}))
    own = custom_events(user_events, today, end)
    summary, warning, extra = None, None, []
    if mode == "claude":
        known = "; ".join(f"{e} {d:%Y-%m-%d}" for e, d in zip(pd.concat([comp, macro])["Esemény"], pd.concat([comp, macro])["Dátum"]))
        try:
            sent, summary, news, extra = parse_research(
                claude_research(name, ticker, today, end, price, known, api_key), today, end)
        except Exception as e:
            warning = f"A Claude-elemzés nem sikerült ({type(e).__name__}: {e}). Az ingyenes módban számoltam."
    events = pd.concat([x for x in (comp, macro, own, pd.DataFrame(extra, columns=EVENT_COLS)) if len(x)] or [comp])
    events = events.sort_values("Dátum").reset_index(drop=True).astype({"Piaci": bool})
    events["Nap"] = np.minimum(dates.searchsorted(events["Dátum"]), N - 1)

    # Opciós implikált volatilitás: görbe a horizonra + az első gyorsjelentés implikált ugrása
    earn = events.index[events["Esemény"] == "Gyorsjelentés"]
    k_e = int(events.loc[earn[0], "Nap"]) + 1 if len(earn) else None
    curve = option_ivs(t, price, today, [(N, N), (21, 21)] + ([(k_e - 1, k_e + 1)] if k_e else []))
    use_options = W.get("backtest", {}).get("use_stock_iv", True)  # the backtest decides which volatility source helps
    use_har = W.get("backtest", {}).get("use_har", False)
    if use_options and k_e and len(curve) >= 2:
        before = [c for c in curve if c[0] <= k_e - 1]
        after = [c for c in curve if c[0] >= k_e + 1]
        if before and after:
            jv = (after[0][1] ** 2 - before[-1][1] ** 2) * after[0][0] / 252
            if 0 < jv < 0.25:
                events.loc[earn[0], ["Ugrás szórás", "Megjegyzés"]] = [np.sqrt(jv), f"Opciókból implikált ugrás ±{np.sqrt(jv):.1%}"]
    events.loc[earn, "Ugrás átlag"] = w_earn * sent * events.loc[earn, "Ugrás szórás"]

    # Volatilitás: piac a VIX-görbéhez, egyedi az opciós görbéhez, mindkettő a mért volatilitási prémiummal korrigálva
    mkt = market_curve(px.ffill().iloc[-1])
    har = har_curve(W.get("har"), _try(lambda: har_features(daily_variance(
        raw["Open"][ticker], raw["High"][ticker], raw["Low"][ticker], close)).iloc[-1], None))
    tfm = _try(lambda: tfm_curves(raw, [ticker], W).get(ticker), None)  # TimesFM 3, if the backtest chose it
    stock_curve = curve if use_options and curve else tfm or (har if use_har else [])
    Em, Ei = scale_vols(g_m, g_i, events, N, mkt, stock_curve, W.get("vrp", {}) if stock_curve is curve else
                        {**W.get("vrp", {}), "stock": 1.0}, b_m, sector_sd)

    rf = float(px["^IRX"].dropna().iloc[-1]) / 100 if "^IRX" in px and px["^IRX"].notna().any() else 0.04
    erp, erp_month = _try(damodaran_erp, (W.get("erp", ERP_DEFAULT), W.get("erp_month", "tartalék")))
    si_all, ins_all = load_alt_data()
    mu, drift, ind, fsig = drift_parts(rf, erp, b_m, close, ud, ed, today, W["weights"], sent, sent_move, N, f"Damodaran {erp_month}",
                                       si_all.get(ticker), ins_all.get(ticker))
    _, _, fund = fundamentals(t, info, price, ud, ed, today, W["weights"])

    ev = list(zip(events["Nap"], events["Ugrás átlag"], events["Ugrás szórás"], events["Piaci"]))
    sim = simulate_full(price, N, mu, g_i, ev, n, market=g_m, beta=b_m, sector_sd=sector_sd,
                        intraday=W.get("intraday") if intraday else None)
    paths = sim["close"]
    hit_raw, p_end_raw = target_probs(paths, price, target, sim["high"], sim["low"])
    pc, fp = W.get("prob_calibration", {}), W.get("final_prob")
    kind = "touch" if sim["high"] is not None else "touch_close"
    if fp is None:  # older calibration files: one global correction
        hit_curve = np.array([calibrate_prob(x, pc.get(kind)) for x in hit_raw])
        p_end = calibrate_prob(p_end_raw, pc.get("end"))
    else:  # stack.py chose the final variant on raw model probabilities, and the 90% thresholds refer to it
        hit_curve, p_end = hit_raw.copy(), p_end_raw
    stack = load_stack(W)  # second layer: only the kinds where the backtest measured an improvement
    if stack:
        state = _try(lambda: state_frame(close, px["SPY"], px["^VIX"], px["^VIX3M"]).iloc[-1], None)
        hit_curve = stack_prob(stack, kind, state, hit_curve, np.arange(1, N + 1), target / price)
        p_end = float(stack_prob(stack, "end", state, p_end, N, target / price))
    rv63 = float(lr.iloc[-63:].std() * np.sqrt(252))
    fp = fp or {}  # the variant that won the backtest: model / per-group correction / blend with own history
    if any(fp.get(k, {}).get("method", "model") != "model" for k in (kind, "end")):
        mats = _try(lambda: empirical_paths(close, raw["High"][ticker].reindex(close.index).fillna(close)), None)
        g, i, ks = target / price - 1, len(close) - 1, np.arange(1, N + 1)
        emp = (lambda k, hh: empirical_prob(mats, k, i, int(min(hh, EMP_MAX_H)), g) if mats else np.nan)
        hit_curve = np.array([float(final_prob(p, emp(kind, k), k, rv63, fp.get(kind))) for p, k in zip(hit_curve, ks)])
        p_end = float(final_prob(p_end, emp("end", N), N, rv63, fp.get("end")))
    p_touch = float(hit_curve[-1])
    verdicts = W.get("verdict", {})

    yrs = N / 252
    ann = lambda var_total, days: np.sqrt(var_total / days * 252)
    iv_var = implied_total_var(curve, N) if curve else None
    vol = pd.DataFrame([
        ("Historikus volatilitás (6 hó)", f"{sigma * np.sqrt(252):.1%}"),
        ("HAR-előrejelzés a horizonra (napi árfolyamsávból)" + ("" if use_har else " (tájékoztató)"),
         f"{ann(implied_total_var(har, N), N):.1%}" if har else "n/a"),
        ("Opciós implikált volatilitás a horizonra" + ("" if use_options else " (tájékoztató, a visszamérés szerint nem javít)"),
         f"{ann(iv_var, N):.1%}" if iv_var else "nincs opciós adat"),
        ("Piaci implikált volatilitás (VIX-görbe a horizonra)", f"{ann(implied_total_var(mkt, N), N):.1%}" if mkt else "n/a"),
        ("Volatilitási prémium-korrekció (piac / részvény)",
         f"×{vrp_ratio(W.get('vrp', {}).get('market'), N):.2f} / ×{W.get('vrp', {}).get('stock', 1.0):.2f} variancia"),
        ("Béta az S&P 500-hoz", f"{b_m:.2f}"),
        (f"Szektorbéta ({etf})" if etf else "Szektorbéta", f"{b_e:.2f}" if etf else "n/a"),
        ("Egyedi volatilitás (GARCH, skálázva)", f"{ann((np.asarray(g_i['c']) * Ei).sum(), N):.1%}"),
        ("Piaci volatilitás (GARCH, skálázva)", f"{ann((np.asarray(g_m['c']) * Em).sum(), N):.1%}"),
        ("Vastag farok: t-eloszlás szabadságfoka (egyedi / piac)", f"{g_i['nu']:.1f} / {g_m['nu']:.1f}"),
        ("Szimulált teljes volatilitás", f"{np.std(np.log(paths[:, -1] / price)) / np.sqrt(yrs):.1%}"),
    ], columns=["Mutató", "Érték"])

    return dict(name=name, currency=info.get("currency", ""), analyst_target=info.get("targetMeanPrice"),
                price=price, sent=sent, drift=drift, news=news, ind=ind, fsig=fsig, fund=fund, vol=vol, calib=W,
                events=events, close=close, dates=dates, paths=paths, p_touch=p_touch, p_end=p_end,
                p_touch_raw=float(hit_raw[-1]), p_end_raw=p_end_raw,
                hit_curve=hit_curve, high=sim["high"], low=sim["low"], kind=kind, rv63=rv63,
                verdict=find_verdict(verdicts.get(kind), N, rv63, target / price - 1),
                verdict_end=find_verdict(verdicts.get("end"), N, rv63, target / price - 1),
                summary=summary, warning=warning)
