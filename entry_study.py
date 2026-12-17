"""+5% / 6 hónap lista: beszállási pont vizsgálata és a mai beszállási jel. Futtatás: python entry_study.py (≈10 perc)

Eset = egy részvény egy napja: döntés a napi záró után, vétel másnap nyitón, eladási megbízás a vételár +célár%-án
(GAINS), ha T kereskedési napon belül (STOPS, időalapú kiszállás) nem teljesül, eladás a T. nap záróján. Minden jel csak az addig ismert adatból.
Részvények: a visszamérés mintája (véletlen NASDAQ-minta, csak ma is jegyzett cégek: a csődök hiányoznak, ezért a mért
számok optimisták). Kimenet: data/entry_study.json (a menüpont ezt mutatja).

Gyorsjelentés-szűrő (2026-12, volatilitás ≥ 80%, jeles napok): a közeli gyorsjelentés nem rontott (1–10 napon belül
+5%: 95,2–95,7%, +10%: 90,5–91,1% találat a 94,8% / 89,7%-os átlaggal szemben), ezért nincs ilyen szűrő.

Sikertelen ügyletek közös vonásai (2026-12; tanulás 2013–2020, ellenőrzés 2021–2026, volatilitás ≥ 80%, forgalom ≥ 1M):
a legerősebb a piaci VIX-szint (magasabb VIX = kevesebb hiba, mindkét időszakban; VIX ≥ 30 mellett +10%-nál a hibaarány
3,0% / 10,2%). A „SPY a 200 napos átlag alatt, de VIX < 24,5” napok nettó eredménye mindkét időszakban a legrosszabb volt,
ezért a jel ma csak VIX ≥ 24,5. A papírszintű jellemzők (3 havi hozam, napon belüli sáv, részvényösszevonás, kor, forgalom)
és egy ezekből tanított kockázati modell a 2021–2026-os adaton nem javított érdemben (a modell AUC 0,57), ezért nincsenek bent.

Stop-loss (2026-12; 124 ezer eset, volatilitás ≥ 80%, forgalom ≥ 1M, gyenge fundamentum nélkül, 126 nap, díjakkal, a stop alatti nyitónál nyitóáron
eladva): 5–60%-os fix és volatilitáshoz igazított stopok közül egyik sem javított egyik időszakban sem; minél szorosabb, annál rosszabb. +10%, VIX-jel,
2021–2026, nettó / ügylet: stop nélkül +3,14%, −50%: +2,64%, −30%: +2,19%, −20%: +1,29%, −10%: −0,15%. Eladás a cég gyengévé válásakor: +3,04%.
Ezért a stratégiában nincs stop.
"""
import json

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from sim import HERE, yf_download

H, GAIN = 126, 0.05
GAINS, STOPS = (0.05, 0.06, 0.07, 0.08, 0.10), (10, 21, 42, 63, 126)  # célár; kiszállás legkésőbb ennyi kereskedési nap után
VIX_FEAR, VOL_LEVELS = 24.5, (0.5, 0.8, 1.2)
LIQ_LEVELS = (0, 2e5, 1e6, 5e6)  # minimális medián napi forgalom (USD) az előző 20 napon
WAIT = 1  # a vételi limitár ennyi kereskedési napig érvényes (napi megbízás; 5 nap a 2026-12-i mérésben sem volt jobb)
DISCS = (-0.03, 0.02, 0.05, 0.10)  # vételi limitár a záróár alatt (negatív: ár-plafon fölötte); 0 = piaci vétel nyitón
MIN_FILL = 0.5  # javasolt limitár csak olyan, ami a jeles napok legalább felén teljesült
FILL_TOL = 0.0025  # a napi csúcsnak 0,25%-kal a célár fölé kell mennie: puszta érintésnél a limitáras eladás nem biztos, hogy teljesül
COST = {"pct": 0.0045, "min": 7.0}  # USA online jutalék vételkor és eladáskor is: 0,45%, legalább 7 USD
RESCUE = 0.20  # pótvétel: ennyivel a vételár alatt, ha előző nap a VIX még a beszállási jel szintjén zárt (rescue_plan)
STUDY_FILE = HERE / "data" / "entry_study.json"
HIST_FILE = HERE / "data" / "history.parquet"  # minden NASDAQ-részvény napi árfolyamai (a visszateszt-felület ebből dolgozik)


def fear_signal(spy_close, vix_close):
    """Beszállási jel: piaci félelem = VIX ≥ 24,5 (napi sorozat a SPY kereskedési napjain).
    Korábban az „S&P 500 a 200 napos átlaga alatt” is jel volt; a sikertelen ügyletek elemzése (2026-12) szerint
    nyugodt VIX mellett ez volt a legrosszabb rész 2013–2020-ban és 2021–2026-ban is, ezért kikerült."""
    vix = vix_close.reindex(spy_close.index).ffill()
    return vix >= VIX_FEAR


def ticker_cases(o, h, l, c, v=None, gains=GAINS, stops=STOPS, tol=FILL_TOL, disc=0.0, wait=WAIT):
    """Egy részvény napi esetei. Vétel: disc = 0 esetén piaci áron másnap nyitón; egyébként vételi limitár a
    döntési nap záróárának (1 - disc)-szerese (negatív disc: ár-plafon a záróár fölött), wait kereskedési napig érvényes (teljesül, ha a napi mélypont tol-lal
    alá megy; ár: a limitár, vagy a nyitó, ha az alatta nyit). Oszlopok: rv63, dv20 = medián napi forgalom (USD,
    előző 20 nap), filled, first_<g> = a vétel napjától számítva hányadik napon ment a csúcs először a vételár
    +g-je fölé tol-lal (H+1, ha 126 napon belül sosem; napon belüli limitvételnél a vétel napjának csúcsa nem számít,
    mert nem tudni, előtte vagy utána volt), end_<T> = hozam a vételtől számított T. nap záróján."""
    ok = c.notna() & o.notna() & h.notna() & l.notna()
    o, h, l, c = (x[ok].to_numpy() for x in (o, h, l, c))
    idx = ok[ok].index
    n = len(c) - H - wait - 1
    if n <= 63:
        return None
    i = np.arange(n)
    lc = np.log(pd.Series(c, idx))
    out = {"rv63": (lc.diff().rolling(63).std() * np.sqrt(252)).iloc[:n].to_numpy()}
    if v is not None:
        out["dv20"] = (pd.Series(c, idx) * v.reindex(idx)).rolling(20).median().iloc[:n].to_numpy()
    if disc == 0:
        k, px, start, filled = i + 1, o[i + 1], i + 1, np.ones(n, bool)
    else:
        lim = c[:n] * (1 - disc)
        k, px, start, filled = np.zeros(n, int), np.full(n, np.nan), np.zeros(n, int), np.zeros(n, bool)
        for w in range(1, wait + 1):
            new = ~filled & (l[i + w] <= lim * (1 - tol))
            gap = o[i + w] <= lim
            k[new], px[new] = i[new] + w, np.where(gap, o[i + w], lim)[new]
            start[new] = i[new] + w + (~gap[new]).astype(int)
            filled |= new
        k[~filled] = start[~filled] = i[~filled] + 1  # placeholders, masked out below
        px[~filled] = 1.0
    out["filled"] = filled
    hw = sliding_window_view(h, H)[start]
    for g in gains:
        hitm = hw >= px[:, None] * (1 + g) * (1 + tol)
        days = (start - k) + hitm.argmax(1) + 1
        out[f"first_{g}"] = np.where(filled & hitm.any(1) & (days <= H), days, H + 1).astype(np.int16)
    for T in stops:
        out[f"end_{T}"] = np.where(filled, c[k + T - 1] / px - 1, np.nan).astype(np.float32)
    return pd.DataFrame(out, index=idx[:n])


def rescue_plan(buy_px, gain, rescue_px=None):
    """Pótvétel: ugyanannyi pénzért még egy rész rescue_px-en (alapból a vételár -20%-án). Vissza: a pótvétel ára, a két rész átlagára és az
    új eladási megbízás (az átlagár +gain-je).

    Miért csak pánikban (VIX ≥ 24,5 az előző záróáron): a -20%-on vett rész átlagos nettó hozama (nagy és erős cégek, +10%-os cél,
    research/rescue_when.py) pánikban +12,7 / +16,1 / +13,0 / +14,5%, nyugodt piacon +1,3 / +7,8 / +5,5 / +2,4% volt (1998–2012, 2013–2020,
    2021–2026 jeles napjai, 2021–2026 többi napja): amit a piac húzott le, visszajön; ami nyugodt piacon esik, annak saját baja van.
    Teljes számlán (research/rescue_rule.py), a már eladott papírok pénzéből: +0,8 [+0,5; +1,1], +0,5 [0,0; +0,6], +0,9 [+0,4; +1,2],
    +0,3 [0,0; +0,7] szp. nettó; sikertelen ügylet 10,2 → 6,2%, 5,1 → 3,4%, 6,6 → 4,5%, 14,8 → 14,1%."""
    r = buy_px * (1 - RESCUE) if rescue_px is None else rescue_px
    avg = 2 / (1 / buy_px + 1 / r)
    return r, avg, avg * (1 + gain)


def trade(o, h, l, c, day, gain=GAIN, T=H, disc=0.0, tol=FILL_TOL, vix=None):
    """Egyetlen kereskedés lejátszása a ticker_cases szabályaival (napi vételi megbízás), a mai napig is: döntés a day
    záróárán, vétel másnap; eladási megbízás a vételár +gain-jén; ha T napon belül nem teljesül, eladás a T. nap
    záróján; ha az adatok még nem érnek el addig, a pozíció nyitott (mai értéken). vix (napi záróértékek) megadásával pótvétel
    is van, lásd rescue_plan; parts = hány részt vettünk, ret = a teljes befektetett összeg hozama."""
    ok = c.notna() & o.notna() & h.notna() & l.notna()
    o, h, l, c = o[ok], h[ok], l[ok], c[ok]
    i = c.index.get_loc(day)
    if i + 1 >= len(c):
        return {"status": "még nincs vétel"}
    k = i + 1
    px, start = float(o.iloc[k]), k
    if disc:
        lim = float(c.iloc[i]) * (1 - disc)
        if l.iloc[k] > lim * (1 - tol):
            return {"status": "nem teljesült a vétel", "limit": lim}
        px, start = (px, k) if px <= lim else (lim, k + 1)  # filled intraday: that day's high may have come before the fill
    target, last, first_px, extra = px * (1 + gain), k + T - 1, px, {"parts": 1}
    end = min(last, len(c) - 1) + 1
    hits = np.flatnonzero(h.to_numpy()[start:end] >= target * (1 + tol))
    if vix is not None:  # the first day 20% below the purchase, if it comes before the target and before the last day
        drop = np.flatnonzero(l.to_numpy()[start:end] <= px * (1 - RESCUE) * (1 - tol))
        if len(drop) and start + drop[0] < last and (not len(hits) or drop[0] < hits[0]):
            r = start + drop[0]
            extra["drop_date"] = c.index[r]
            if vix.asof(c.index[r] - pd.Timedelta(days=1)) >= VIX_FEAR:
                rescue_px, px, target = rescue_plan(px, gain, min(float(o.iloc[r]), px * (1 - RESCUE)))
                extra |= {"parts": 2, "rescue_px": rescue_px}
                start = r + 1  # that day's high may have come before the second purchase
                hits = np.flatnonzero(h.to_numpy()[start:end] >= target * (1 + tol))
    if len(hits):
        j, exit_px, status = start + hits[0], target, "elérte"
    elif last < len(c):
        j, status = last, "kiszállás"
        exit_px = float(c.iloc[j])
    else:
        j, status = len(c) - 1, "nyitott"
        exit_px = float(c.iloc[j])
    return {"status": status, "buy_date": c.index[k], "buy_px": first_px, "avg_px": px, "target": target, "exit_date": c.index[j],
            "exit_px": exit_px, "ret": exit_px / px - 1, "days": j - k + 1, **extra}


def history(refresh=False):
    """Minden NASDAQ-részvény (+ SPY, VIX) napi OHLCV-adatai 2011 közepétől, a részvény-felaprózások/összevonások
    arányával („Stock Splits”, 0 = nem volt); helyben tárolva, refresh = új letöltés."""
    if not refresh and HIST_FILE.exists():
        raw = pd.read_parquet(HIST_FILE)
        if "Stock Splits" in raw.columns.get_level_values(0):
            return raw
    tickers = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False)["Symbol"].tolist()
    raw = yf_download(tickers + ["SPY", "^VIX"], start="2011-06-01", actions=True)
    if raw["Close"].shape[1] < len(tickers) // 2:
        raise RuntimeError("Hiányos letöltés (Yahoo-korlát?); a régi árfolyam-előzmények megmaradtak.")
    raw = raw[["Open", "High", "Low", "Close", "Volume", "Stock Splits"]].astype("float32")
    raw["Stock Splits"] = raw["Stock Splits"].fillna(0.0).to_numpy()
    raw.to_parquet(HIST_FILE)
    return raw


def actual_price_factor(splits):
    """A Yahoo árai visszamenőleg a későbbi felaprózásokkal/összevonásokkal korrigáltak (egy 1:20-as összevonás előtti
    0,50 USD-s ár 10 USD-ként látszik), ami a múltbeli árszintet a jövőből torzítja. Ezzel a szorzóval a korrigált ár
    a napon ténylegesen kereskedett ár: a nap UTÁNI összes arány szorzata (a nap reggelén életbe lépő arány már benne van
    az aznapi árban). splits: napi arányok (0 = nem volt), tickerenként oszlopban.
    shortcut: az osztalékkorrekciót nem számolja vissza (a nagyon volatilis papírok ritkán fizetnek); kell, ha osztalékos papírokra is használjuk."""
    s = splits.where(splits > 0, 1.0).astype(float)
    return s.iloc[::-1].cumprod().iloc[::-1].shift(-1).fillna(1.0)


def outcome(d, gain=GAIN, T=H):
    """Stratégia-kimenet: eladási megbízás +gain-en, ha T napon belül nem teljesül, eladás a T. nap záróján."""
    first = d[f"first_{gain}"].to_numpy()
    hit = first <= T
    end = d[f"end_{T}"].to_numpy().astype(float)
    return pd.DataFrame({"hit": hit, "days": np.where(hit, first, T), "end_ret": end, "strat": np.where(hit, gain, end)},
                        index=d.index)


def net_returns(q, amount, cost=COST):
    """Ügyletenkénti nettó hozam díjakkal, lásd net_result."""
    v = amount * (1 + np.asarray(q, float))
    buy = max(cost["pct"] * amount, cost["min"])
    return (v - np.maximum(cost["pct"] * v, cost["min"]) - amount - buy) / (amount + buy)


def net_result(q, amount, cost=COST):
    """Átlagos nettó hozam ügyletenként díjakkal: q = a bruttó ügyleti hozam eloszlása (kvantilisek), amount = befektetett USD.
    Vételi díj max(0,45% × összeg, 7 USD), eladási díj ugyanígy az eladási értékre; a hozam a díjjal együtt kifizetett összegre."""
    return float(np.mean(net_returns(q, amount, cost)))


def summary(s, nq=1000):
    if not len(s):
        return None
    months = s.groupby(s.index.to_period("M"))["hit"].agg(["mean", "size"])
    return {"n": int(len(s)), "hit": float(s["hit"].mean()), "miss_loss": float(s.loc[~s["hit"], "end_ret"].mean()),
            "result": float(s["strat"].mean()), "days_median": float(s.loc[s["hit"], "days"].median()),
            "days_mean": float(s["days"].mean()),
            "worst_month": float(months.loc[months["size"] >= 30, "mean"].min()),
            "hit_2023": float(s.loc[s.index >= "2023-01-01", "hit"].mean()),
            "strat_q": np.quantile(s["strat"], (np.arange(nq) + 0.5) / nq).round(5).tolist()}


def all_cases(raw, tickers, fear, disc=0.0):
    parts = [ticker_cases(*(raw[f][tk] for f in ("Open", "High", "Low", "Close", "Volume")), disc=disc) for tk in tickers if tk in raw["Close"]]
    d = pd.concat([p for p in parts if p is not None])
    d = d[(d.index >= "2013-01-01") & np.isfinite(d["rv63"])]
    d["fear"] = fear.reindex(d.index).fillna(False).to_numpy()
    return d


def main():
    tickers = sorted(pd.read_csv(HERE / "data" / "backtest_results.csv", usecols=["ticker"], keep_default_na=False,
                                 na_values=[""])["ticker"].unique())
    raw = history(refresh=True)
    fear = fear_signal(raw["Close"]["SPY"].dropna(), raw["Close"]["^VIX"])
    d = all_cases(raw, tickers, fear)
    out = {"created": str(pd.Timestamp.now())[:16], "stocks": len(tickers), "period": f"{d.index.min().date()} – {d.index.max().date()}",
           "fear_days_per_year": float(d.loc[d["fear"]].index.nunique() / (d.index.nunique() / 252)), "grid": {}, "entry": {}}
    for v in VOL_LEVELS:
        for liq in LIQ_LEVELS:
            s = d[(d["rv63"] >= v) & (d["dv20"] >= liq)]
            fear_s = s["fear"].to_numpy()
            for g in GAINS:
                for T in STOPS:
                    x = outcome(s, g, T)
                    out["grid"][f"{v}|{liq:.0f}|{g}|{T}"] = {"signal": summary(x[fear_s], 200), "no_signal": summary(x[~fear_s], 200)}
                    r = out["grid"][f"{v}|{liq:.0f}|{g}|{T}"]["signal"]
                    print(f"vol>={v:.0%} forgalom>={liq:,.0f} +{g:.0%} {T:3d} nap  jellel: találat {r['hit']:.1%}  "
                          f"nettó@2000 {net_result(r['strat_q'], 2000):+.2%}  hiba {r['miss_loss']:+.1%}", flush=True)
    del d
    for disc in DISCS:  # limit-price entries, signal days only: fill rate + outcome of the filled orders
        d = all_cases(raw, tickers, fear, disc)
        d = d[d["fear"]]
        for v in VOL_LEVELS:
            for liq in LIQ_LEVELS:
                s = d[(d["rv63"] >= v) & (d["dv20"] >= liq)]
                f = s[s["filled"]]
                for g in GAINS:
                    for T in STOPS:
                        r = summary(outcome(f, g, T), 100)
                        out["entry"].setdefault(f"{v}|{liq:.0f}|{g}|{T}", {})[str(disc)] = r and {**r, "fill": float(s["filled"].mean())}
        print(f"limitár {disc:+.0%} kész", flush=True)
        del d
    STUDY_FILE.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
