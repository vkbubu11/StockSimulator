from pathlib import Path
import streamlit as st

st.set_page_config(page_title="StockSimulator", layout="wide", initial_sidebar_state="collapsed")
# One look for the whole program: the navy bar, white cards and colours of StockSimulator.html.
st.markdown("""<style>
header[data-testid="stHeader"]{background:#10203f;height:64px}
header[data-testid="stHeader"] a,header[data-testid="stHeader"] span,header[data-testid="stHeader"] button{color:#b9c6dd!important}
header[data-testid="stHeader"] a[aria-current="page"] span,header[data-testid="stHeader"] a:hover span{color:#fff!important}
[data-testid="stSidebar"]{background:#10203f}
[data-testid="stSidebar"] a span,[data-testid="stSidebar"] button{color:#b9c6dd!important}
[data-testid="stSidebar"] a[aria-current="page"]{background:#ffffff1f}[data-testid="stSidebar"] a[aria-current="page"] span{color:#fff!important}
.block-container{max-width:1310px;padding:5.6rem 4% 2rem}
h1,h2,h3{letter-spacing:-.03em;color:#142340}
[data-testid="stMetric"],.st-key-controls{background:#fff;border:1px solid #e3e9f2;border-radius:17px;box-shadow:0 3px 6px #20376704}
[data-testid="stMetric"]{padding:18px 20px}
[data-testid="stMetric"] *,[data-testid="stButton"] button *,[data-testid="stCheckbox"] label *{white-space:normal!important;overflow:visible!important;overflow-wrap:anywhere}
[data-testid="stSlider"] label{margin-bottom:1em}
.st-key-controls{padding:18px 20px;margin-bottom:8px}
.st-key-controls>div{flex:1 1 230px;min-width:min(230px,100%)}
.st-key-controls>div:has(>.st-key-calendar){flex:1 1 100%}.st-key-calendar{max-width:520px}
.st-key-calendar [data-testid="stHorizontalBlock"]{flex-wrap:nowrap;gap:.4rem}.st-key-calendar [data-testid="stColumn"]{min-width:0;flex:1 1 0}
</style>""", unsafe_allow_html=True)
st.logo(str(Path(__file__).with_name("logo.svg")), size="large")
detail = st.query_params.get("detail")


def show_html(html):
    if hasattr(st, "iframe"):
        st.iframe(html, height="content")
    else:
        import streamlit.components.v1 as components
        components.html(html, height=1160, scrolling=True)


PAGES = {"Eredménytár": "Eredmények", "Szimuláció": "Szimuláció", "Célárszámítás": "Egy részvény", "Részvénykereső": "Részvénykereső",
         "5–10%-os célárak": "+5–10% / max 6 hónap", "Új visszateszt": "Visszateszt", "Napi döntés": "Napi döntés"}
page = st.navigation([st.Page(lambda: None, title=t, url_path=f"p{i}", default=not i) for i, t in enumerate(PAGES)],
                     position="hidden" if detail else "top")
page.run()
mode = PAGES[page.title]
if not detail:
    if mode == "Eredmények":
        html = Path(__file__).with_name("StockSimulator.html").read_text(encoding="utf-8")
        # its own navy bar becomes the page's tab row under the program's bar, without a second logo
        html = html.replace("</style>", "header{background:none;color:#142340;border-bottom:1px solid #e3e9f2}.bar{padding:0;min-height:52px}main{padding:18px 0 24px}.logo{display:none}"
                            "header button{color:#60708a}header button:hover,nav .on{color:#142340;border-color:#365be9}</style>", 1)
        # the player of these old strategies holds many positions at once; the Szimuláció page plays the one-company rule
        html = html.replace("'Összehasonlítás','Szimuláció']", "'Összehasonlítás']", 1)
        show_html(html)
        st.stop()
    if mode == "Egy részvény":
        st.title("Mekkora az esély a célár elérésére?")
        st.caption("Felül add meg a részvényt, a célárat és a határidőt. Modellbecslés történeti adatokból, oktatási célú szimuláció.")

import datetime as dt
from dataclasses import replace

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import calibrate
from strategy.selection import select_snapshot, three_year_return
from sim import FEATURES, HERE, TRADING_DAY, WEIGHTS_FILE, analyze, calibrate_prob, final_prob, find_verdict, load_weights

VOL_NAMES = {3: ["alacsony", "közepes", "magas"], 5: ["nagyon alacsony", "alacsony", "közepes", "magas", "nagyon magas"]}
G_NAMES = ["legfeljebb 3%-os", "kb. 5%-os", "10–15%-os", "20–30%-os", "50% feletti"]



@st.cache_data(ttl=3600, show_spinner=False)
def cached(ticker, target, end, n, mode, api_key, own, intraday, version):
    return analyze(ticker, target, end, n, mode, api_key, own, intraday)


# a new model version or calibration invalidates cached results
version = tuple(p.stat().st_mtime for p in (HERE / "sim.py", WEIGHTS_FILE) if p.exists())


def screener():
    """Részvénykereső: időtáv + növekedés % -> a napi előszűrés jelöltjei, a legjobbak a teljes modellel ellenőrizve."""
    import subprocess
    import sys

    import joblib

    from scan import HORIZONS, SCAN_FILE
    with st.container(border=True, horizontal=True, key="controls"):
        hz = st.radio("Időtáv", list(HORIZONS), horizontal=True)
        growth = st.number_input("Növekedés legalább (%)", min_value=1, max_value=100, value=10, step=1)
        min_price = st.number_input("Minimális részvényár (USD)", min_value=0.0, value=1.0, step=0.5,
                                    help="Az 1 dollár alatti, nagyon ingadozó részvények kiszűrésére.")
        k = st.slider("Teljes modellel ellenőrzött jelöltek", 5, 30, 10)
        search = st.button("Keresés", type="primary", use_container_width=True)
        refresh = st.button("Előszűrés frissítése (≈20 perc)", use_container_width=True)
        st.caption("Csak long. Az elérés napon belüli csúcsot jelent. A határozott ELÉRI-válasz a visszamérésben "
                   "legalább 90%-ban helyes volt; ahol ez nem igazolható, a kereső csak esélyt mutat.")
    if refresh:
        with st.spinner("Minden NASDAQ-részvény letöltése és szimulációja (kb. 20 perc)..."):
            done = subprocess.run([sys.executable, str(HERE / "scan.py")], cwd=HERE, capture_output=True, text=True)
        (st.success if done.returncode == 0 else st.error)(done.stdout[-500:] or done.stderr[-1500:])
    if not SCAN_FILE.exists():
        st.info("Még nincs előszűrés. Kattints az „Előszűrés frissítése” gombra (naponta egyszer elég).")
        return
    d = joblib.load(SCAN_FILE)
    from paper.scan_coverage import show_coverage
    show_coverage(st, d)
    st.caption(f"Előszűrés: {d['tickers']} NASDAQ-részvény, {d['date']} záróárakkal (készült: {d['created'][:16]}).")
    if not search:
        st.info("Válaszd ki az időtávot és a növekedést, majd kattints a Keresés gombra.")
        return
    N, col = HORIZONS[hz], f"g{growth}"
    W = load_weights()
    vd = W.get("verdict", {}).get("touch")
    t = d["table"]
    t = t[(t["h"] == N) & (t["price"] >= min_price)].copy()
    # same correction as the full model, so ranking and 90% thresholds refer to the same probability
    spec = W.get("final_prob", {}).get("touch")
    if spec and spec.get("method") == "group":
        t[col] = [float(final_prob(p, None, N, rv, spec)) for p, rv in zip(t[col], t["rv63"])]
    t = t.sort_values(col, ascending=False)
    # None -> NaN: some groups have a 90% threshold and some don't, so the column must stay numeric
    t["yes_from"] = pd.to_numeric(pd.Series([(find_verdict(vd, N, rv, growth / 100) or {}).get("yes_from") for rv in t["rv63"]],
                                            index=t.index, dtype="object"), errors="coerce")
    pre = t[t["yes_from"].notna() & (t[col] >= t["yes_from"])]
    cands = (pre if len(pre) else t).head(k)
    end = (pd.Timestamp(d["date"]) + N * TRADING_DAY).date()
    rows, bar = [], st.progress(0.0, "A legjobb jelöltek ellenőrzése a teljes modellel...")
    for i, c in enumerate(cands.itertuples()):
        try:
            r = cached(c.ticker, round(c.price * (1 + growth / 100), 4), end, 5000, "free", None, [], True, version)
            v = r["verdict"] or {}
            ans = ("ELÉRI" if v.get("yes_from") is not None and r["p_touch"] >= v["yes_from"] else
                   "NEM ÉRI EL" if v.get("no_until") is not None and r["p_touch"] <= v["no_until"] else "nem dönthető el")
            rows.append({"Ticker": c.ticker, "Név": r["name"], "Ár": r["price"], "Célár": round(c.price * (1 + growth / 100), 2),
                         "Esély (előszűrés)": getattr(c, col), "Esély (teljes modell)": r["p_touch"],
                         "Válasz (90%-os szabály)": ans, "Volatilitás": c.rv63})
        except Exception as e:
            rows.append({"Ticker": c.ticker, "Válasz (90%-os szabály)": f"hiba: {e}"})
        bar.progress((i + 1) / len(cands))
    bar.empty()
    res = pd.DataFrame(rows)
    hits = res[res["Válasz (90%-os szabály)"] == "ELÉRI"] if len(res) else res
    if len(hits):
        st.success(f"**{len(hits)} részvény ÉRI EL** a +{growth}%-ot {hz} alatt a 90%-os szabály szerint "
                   f"(az ilyen ELÉRI-válaszok a visszamérésben legalább 90%-ban helyesek voltak).")
    else:
        st.warning(f"Egyik ellenőrzött jelölt sem érte el a 90%-os szabályt +{growth}%-ra {hz} alatt. "
                   + ("Ennél az időtávnál a visszamérés még egyik volatilitási csoportban sem igazolt 90%-os ELÉRI-választ. "
                      if not len(pre) and not t["yes_from"].notna().any() else "")
                   + "Lent a legesélyesebbek láthatók – ezek nem 90%-os biztonságú tippek.")
    st.dataframe(res, hide_index=True, use_container_width=True,
                 column_config={"Ár": st.column_config.NumberColumn(format="%.2f"),
                                "Célár": st.column_config.NumberColumn(format="%.2f"),
                                "Esély (előszűrés)": st.column_config.NumberColumn(format="percent"),
                                "Esély (teljes modell)": st.column_config.NumberColumn(format="percent"),
                                "Volatilitás": st.column_config.NumberColumn(format="percent")})
    st.caption(f"{len(pre)} részvény ment át az előszűrésen a 90%-os küszöbön; ebből a {len(cands)} legesélyesebbet "
               "ellenőrizte a teljes modell (gyorsjelentések, elemzői adatok, opciók). Egy ticker részletes elemzéséhez "
               "válts az „Egy részvény” módra.")


@st.cache_data(ttl=3600, show_spinner=False)
def market_data(expected):
    from sim import yf_download
    raw = yf_download(["SPY", "^VIX"], period="2y")["Close"]
    spy, vix = raw["SPY"].dropna(), raw["^VIX"].dropna()
    return spy, vix


def market_now():
    from strategy.dashboard import last_close
    from strategy.config import StrategyConfig
    expected = last_close(pd.Timestamp.now(tz="UTC"), TRADING_DAY)
    try:
        spy, vix = market_data(expected)
        value = float(vix.get(expected, np.nan)) if expected in spy.index else np.nan
    except (OSError, KeyError, ValueError, IndexError, RuntimeError):
        value = np.nan
    if not np.isfinite(value) or value <= 0:
        value = np.nan
    return dict(date=str(expected.date()), vix=value, fear=value >= StrategyConfig().min_vix)


@st.cache_data(show_spinner="A kiválasztott stratégia visszamérése…", max_entries=32)
def selected_picks(cfg, history_time, scores_time, registry_time):
    from strategy.dashboard import first_picks
    scores = pd.read_parquet(HERE / "data" / "fund_scores.parquet")
    return first_picks(hist_data(history_time), scores, spac_set(), cfg)


@st.cache_data(show_spinner=False, max_entries=32)
def selected_sample(cfg, history_time, scores_time, registry_time):
    from strategy.dashboard import selection_key, summarize
    picks = selected_picks(selection_key(cfg), history_time, scores_time, registry_time)
    return summarize(hist_data(history_time)[0], picks, cfg)


@st.cache_data(show_spinner="Az egycéges szimuláció lejátszása…", max_entries=8)
def single_run(capital, history_time, scores_time, registry_time):
    from replay.session import single_position
    from strategy.config import StrategyConfig
    from strategy.dashboard import selection_key
    cfg = StrategyConfig(ranking="fund_then_ticker")
    picks = selected_picks(selection_key(cfg), history_time, scores_time, registry_time)
    raw, _, _, factors = hist_data(history_time)
    return picks and single_position(raw, factors, *picks, capital, cfg, TRADING_DAY)


def simulation_page():
    from entry_study import HIST_FILE
    from replay.session import page
    runs = st.session_state.get("portfolio_runs", {})
    main = "Egyszerre egy cég, a teljes múltban"
    label = st.selectbox("Lejátszás forrása", [main, *reversed(runs)])
    if label == main:
        files = [HIST_FILE, HERE / "data" / "fund_scores.parquet", HERE / "data" / "nasdaq.csv"]
        if not all(f.exists() for f in files):
            st.info("Hiányos történeti adatok. Az árfolyamokat az Új visszateszt menü tölti le.")
            return
        capital = st.number_input("Induló összeg (USD)", min_value=100, value=2000, step=100)
        payload = single_run(float(capital), *(f.stat().st_mtime_ns for f in files))
        if not payload:
            st.info("A szabály a múltban nem adott vételt.")
            return
        st.caption("Mindig csak egy nyitott pozíció: a teljes pénz egy cégben, nettó +10%-ig vagy legfeljebb 6 hónapig. Új vétel csak az eladás után, a következő jelnél. "
                   "Csak ma is jegyzett NASDAQ-cégek, ezért a valóság rosszabb lehet: a szabály független NYSE-próbáján 14 ügyletből 2 bukott, a legrosszabb −58%-kal.")
    else:
        payload = runs[label]
    st.download_button("Futás mentése JSON-ként", payload, "portfolio.json", "application/json")
    show_html(page(payload))


def show_sample(cfg):
    from entry_study import HIST_FILE
    files = [HIST_FILE, HERE / "data" / "fund_scores.parquet", HERE / "data" / "nasdaq.csv"]
    if cfg.ranking == "probability":
        st.info("A modell szerinti sorrendhez nincs történeti rangsor. A találati arány nem becsülhető.")
        return
    if not all(f.exists() for f in files):
        st.info("Hiányos történeti adatok. A választott szűréshez nincs igazolt találati arány.")
        return
    r = selected_sample(cfg, *(f.stat().st_mtime_ns for f in files))
    if not r or not r["cases"]:
        st.info("A szűrőkkel nincs kiértékelhető múltbeli választás.")
        return
    st.markdown(f"**Napi első helyezett · {r['start']} – {r['end']}** · {r['cases']} eset, "
                f"{r['companies']} cég, {r['episodes']} piaci epizód, {r['unknown']} ismeretlen kimenet.")
    lo, hi = r["ci"]
    interval = f"95%-os epizód-bootstrap intervallum {1-hi:.1%}–{1-lo:.1%}" if hi > lo else "a mintából nem becsülhető stabil intervallum"
    st.write(f"Célárat elérte {1-r['rate']:.1%} ({interval}). Átlagos nettó hozam {r['net']:+.2%}, "
             f"legnagyobb közbenső esés {r['drop']:.1%}.")
    if cfg.require_not_above_3y:
        st.caption("A hároméves szűrőt utólag, ugyanezen adatok alapján választottuk.")
    if "trades" in r:
        st.write(f"Egyszerre egy cég · {r['trades']} ügylet, ebből {r['failed']} nem érte el a célt. "
                 f"Független ügyleteket feltételezve az egyoldali 95%-os alsó határ {r['lower']:.1%}.")
    else:
        st.caption("Ismeretlen kimenet miatt az egymás utáni ügyletek sora bizonytalan.")
    st.caption(f"A legalább egy sikertelen választást tartalmazó epizódok arányának egyoldali 95%-os felső "
               f"határa {r['upper_episode']:.1%}. A napok átfednek. A minta nem igazol 90%-os jövőbeli esélyt. "
               "A számítás másnapi nyitóárral és a mentett részvénykörrel készült, túlélési torzítás lehetséges.")


def spac_set():
    """SPAC-ok (üres héjcégek a ~10 USD-s letéti értékük körül): egyszeri ugrásaik miatt a volatilitásuk félrevezető."""
    if not (HERE / "data" / "nasdaq.csv").exists():
        return None
    nq = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False)
    return set(nq.loc[nq["Name"].str.contains(r"Acquisition|Merger Corp", case=False), "Symbol"])


FILTERS = ONE, BIG, NOT_WEAK, ALL = ["Egy cég egyszerre (legkevesebb bukó)", "Nagy és erős cégek", "Csak a gyengék kihagyása", "Nincs szűrés"]
FILTER_HELP = ("Egy cég egyszerre: nagy és erős cég, amelynek az ára nem magasabb, mint 3 éve; a visszamérésben itt volt a legkevesebb bukó. "
               "Nagy és erős: legalább 2 milliárd dolláros cégek, a fundamentális pontszám felső 30%-ából. "
               "A pontszám nélküli cégek (pl. külföldi jelentők) csak szűrés nélkül látszanak.")


def selection_config(how, vol, liq, min_price, top, by_fund=True):
    from strategy.config import StrategyConfig
    from fundamentals import BIG_MC, BIG_RANK, WEAK
    big = how in (ONE, BIG)
    return StrategyConfig(min_volatility=vol, min_daily_turnover=liq, min_price=min_price,
                          require_not_above_3y=how == ONE, top_n=top,
                          min_fund_rank=BIG_RANK if big else WEAK if how == NOT_WEAK else 0,
                          min_market_cap=BIG_MC if big else 0,
                          ranking="fund_then_ticker" if by_fund else "probability")


def display_selection(frame, vix, cfg):
    """Only the display layer may bypass the signal gate for comparison."""
    if pd.notna(vix) and 0 <= vix < cfg.min_vix:
        st.subheader("Megfigyelésre, ma nem vétel")
        cfg = replace(cfg, min_vix=0)
    return select_snapshot(frame, vix, spac_set(), cfg)


def show_exclusions(reasons):
    if not reasons.empty:
        with st.expander("Kizárt részvények és okok"):
            st.dataframe(reasons.rename("Ok").to_frame())


def similar_stocks(vol, fund, mc, gain, T, amount):
    """Hasonló (volatilitási × fundamentális sáv × 2 mrd USD alatt / fölött) papírok átlagos bukása és nettó eredménye, fundamental_study.py; üres, ha nincs mérés."""
    import json

    from entry_study import net_result
    from fundamentals import BANDS, BIG_MC, VOLS
    f = HERE / "data" / "fundamental_study.json"
    sim = json.loads(f.read_text(encoding="utf-8")).get("similar", {}) if f.exists() else {}
    cells = [sim.get(f"{gain}|{T}|{np.searchsorted(VOLS, v, side='right') - 1}|{np.searchsorted(BANDS, x, side='right')}|{int(c >= BIG_MC)}") if pd.notna(x) else None
             for v, x, c in zip(vol, fund, mc)]
    return [c["miss_loss"] if c else np.nan for c in cells], [net_result(c["strat_q"], amount) if c else np.nan for c in cells]


def rescue_help(m, gain):
    """Teendő, ha egy megvett cég 20%-ot esik: pótvétel csak pánikban; számoló a saját vételárhoz."""
    from entry_study import RESCUE, VIX_FEAR, rescue_plan
    with st.expander(f"Ha egy megvett cég {RESCUE:.0%}-ot esik: pótvétel vagy sem?", expanded=True):
        go = m["vix"] >= VIX_FEAR
        (st.success if go else st.warning)(f"**Ma {'IGEN: még tart a pánik' if go else 'NEM: már nincs pánik'}** (VIX {m['vix']:.1f}, {m['date']}; határ: {VIX_FEAR}). "
                                           + ("A 20%-ot eső cégből vegyél még egyszer ugyanannyit, és tedd lejjebb az eladási megbízást." if go else
                                              "Aki nyugodt piacon esik 20%-ot, annak nagyobb eséllyel saját baja van. Ne adj hozzá pénzt."))
        c1, c2, c3, c4 = st.columns(4)
        px = c1.number_input("A vételárad (USD)", min_value=0.01, value=100.0, step=1.0)
        r, avg, sell = rescue_plan(px, gain)
        c2.metric("Pótvétel ára", f"{r:.2f}", f"-{RESCUE:.0%}", delta_color="off")
        c3.metric("Új átlagár", f"{avg:.2f}")
        c4.metric(f"Új eladási megbízás (+{gain:.0%})", f"{sell:.2f}", f"{sell / px - 1:+.1%} az első vételárhoz", delta_color="off")
        st.caption("Ha a pótvétel más áron teljesül, az átlagár is más lesz. A pénz rá a már célba ért cégek eladásából is jöhet. Mérés nagy és erős cégeken, +10%-os céllal: a pánikban adott "
                   "pótvétel átlagos nettó hozama +13% volt, nyugodt piacon +1–8%. A sikertelen ügyletek aránya 1998–2012-ben 10,2%-ról 6,2%-ra, 2021–2026-ban 6,6%-ról 4,5%-ra csökkent. "
                   "Ára: ha a cég a pótvétel után is tovább esik, kétszer annyi pénzed van benne.")


def fund_caption(gain, how):
    """A választott cégszűrő mért hatása (fundamental_study.py); csak +5% és +10%, 6 hónapos kiszállással mértük."""
    import json

    f = HERE / "data" / "fundamental_study.json"
    if how == ONE:
        st.caption("**A szűrő mérése** (jelzéses napok, +10%-os cél, volatilitás ≥ 80%). 6 hónap alatt nem érte el a célt: 2021–2026-ban 190 lezárult esetből (18 cég) egy sem, "
                   "a többi nagy és erős cégnél 7,7%; 2013–2020-ban 0,4%, a többinél 6,2%. Aki lekésett, az is elérte 11 hónapon belül. A közbenső esés viszont nagy lehet: "
                   "minden 20. esetben legalább 27% volt, a legrosszabbnál 68%. Kevés cég és néhány válság áll mögötte: 1998–2012-ben, fundamentális "
                   "szűrő nélkül, a jel 7–8% bukót hagyott (a többinél 10–16%). Jelzés nélküli napon nem véd: ott 14% bukott.")
        st.warning("**A független próba nem igazolta a szűrőt.** A fenti számokat azokon a NASDAQ-cégeken mértük, amelyekből a szabály született. Soha nem látott NYSE-cégeken (2018–2026, "
                   "nettó +10%, 6 hónap) egyszerre egy céget tartva 14 ügyletből 2 bukott, a legrosszabb −58%-kal. Az átlagos nettó eredmény ügyletenként +4,4% volt, a piacé (SPY) ugyanakkor +4,6%. "
                   "Részletek: reports/validation.md.")
        return
    if how == ALL or not f.exists():
        return
    g = min((0.05, 0.1), key=lambda x: abs(x - gain))
    d = json.loads(f.read_text(encoding="utf-8"))
    sect, a, b, base = ("big_strong", "list", "big", "a „Csak a gyengék kihagyása” listához képest") if how == BIG else ("strategy", "no_filter", "kept", "szűrés nélkülihez képest")
    if sect not in d:
        return
    txt = []
    for k, nm in (("signal", "jelzéses napok"), ("all", "minden nap")):
        x = d[sect][f"{k}|2021–2026|{g}"]
        txt.append(f"{nm}: nettó {x[a]['net']:+.1%} → {x[b]['net']:+.1%}, találat {x[a]['hit']:.0%} → {x[b]['hit']:.0%}"
                   + (f", 30%-nál nagyobb bukás {x[a]['crash']:.1%} → {x[b]['crash']:.1%}" if "crash" in x[a] else f", átlagos bukás {x[a]['miss_loss']:+.0%} → {x[b]['miss_loss']:+.0%}"))
    st.caption(f"**A cégszűrő mért hatása** (+{g:.0%}, 6 hónap, 2021–2026, 2000 USD, díjakkal, volatilitás ≥ 80%; {base}): {'; '.join(txt)}. "
               "Az alábbi visszamérés cégszűrő nélküli.")


STOP_NAMES = {10: "2 hét", 21: "1 hónap", 42: "2 hónap", 63: "3 hónap", 126: "6 hónap"}


def plus5():
    """Célár-stratégia: volatilis részvények vétele, eladási megbízás a vételár +5–10%-án, időalapú kiszállás
    legkésőbb 6 hónapon belül; a beszállási jel (piaci félelem) a találati arányt és az átlagos eredményt is javította."""
    import json

    import joblib

    from entry_study import COST, DISCS, FILL_TOL, GAINS, LIQ_LEVELS, MIN_FILL, STOPS, STUDY_FILE, VIX_FEAR, net_result
    from scan import SCAN_FILE
    with st.container(border=True, horizontal=True, key="controls"):
        vol = st.radio("Minimális volatilitás (évesített)", [0.5, 0.8, 1.2], index=1, horizontal=True, format_func=lambda v: f"{v:.0%}",
                       help="Magasabb volatilitás: gyakrabban éri el a célárat, de ha nem, nagyobbat esik.")
        liq = st.select_slider("Minimális napi forgalom (USD)", LIQ_LEVELS, value=1e6,
                               format_func=lambda x: "nincs" if not x else f"{x / 1e6:g} millió",
                               help="Az elmúlt 20 nap medián napi forgalma. Gyenge forgalmú papírnál a megbízásod a napi forgalom "
                                    "jelentős része lehet, és a múltbeli csúcsárakon sem biztos, hogy teljesült volna az eladás.")
        gain = st.select_slider("Célár (eladási megbízás a vételár fölött)", GAINS, value=0.1, format_func=lambda g: f"+{g:.0%}")
        T = st.select_slider("Kiszállás legkésőbb", STOPS, value=126, format_func=lambda t: f"{STOP_NAMES[t]} ({t} nap)",
                             help="Ha addig nem teljesül az eladási megbízás, eladás az utolsó nap záróárán (időalapú kiszállás).")
        how = st.radio("Cégek szűrése", FILTERS, help=FILTER_HELP)
        by_fund = st.radio("A lista sorrendje", ["Kisebb várható bukás", "Célár elérésének esélye"],
                           help="Kisebb várható bukás: az erősebb fundamentumú cégek elöl. A visszamérésben ezek buktak a legkisebbet, "
                                "ha nem érték el a célárat, és a nettó eredményük is jobb volt.") == "Kisebb várható bukás"
        min_price = st.number_input("Minimális részvényár (USD)", min_value=0.0, value=1.0, step=0.5)
        top = st.slider("Mutatott részvények", 5, 100, 25)
        amount = st.number_input("Összeg ügyletenként (USD)", min_value=100, value=2000, step=100,
                                 help=f"A díj vételkor és eladáskor is {COST['pct']:.2%}, legalább {COST['min']:.0f} USD (USA online); "
                                      f"{COST['min'] / COST['pct']:,.0f} USD alatt a minimális díj arányaiban drágább.")
        st.caption(f"Csak long. Vétel másnap nyitón, eladási megbízás a vételár +{gain:.0%}-án; ha {T} kereskedési napon "
                   f"({STOP_NAMES[T]}) belül nem teljesül, eladás a {T}. nap záróárán. A visszamérésben csak az számít "
                   f"teljesülésnek, ha a napi csúcs legalább {FILL_TOL:.2%}-kal a célár fölé ment.")
    status = st.empty()
    status.info("A beszállási jel ellenőrzése folyamatban…")
    if not STUDY_FILE.exists():
        st.info("Hiányzik a beszállási vizsgálat (python entry_study.py).")
        status.warning("Most nincs beszállási jel. Hiányos visszamérés.")
        return
    study, m = json.loads(STUDY_FILE.read_text(encoding="utf-8")), market_now()
    if f"{vol}|{liq:.0f}|{GAINS[0]}|{STOPS[0]}" not in study.get("grid", {}):
        st.info("Régi beszállási vizsgálat: futtasd újra (python entry_study.py).")
        status.warning("Most nincs beszállási jel. Hiányos visszamérés.")
        return
    cell = lambda g, t, k="signal": study["grid"][f"{vol}|{liq:.0f}|{g}|{t}"][k]
    sig, nos = cell(gain, T), cell(gain, T, "no_signal")
    for x in (sig, nos):  # net of commissions at the chosen trade size
        x["net"], x["net_hit"] = net_result(x["strat_q"], amount), net_result([gain], amount)
    from strategy.execution import net_return
    cfg = replace(selection_config(how, vol, liq, min_price, top, by_fund),
                  target_basis="gross", target_gain=gain, horizon_unit="trading_days", horizon=T, amount=amount)
    st.subheader(f"{how} · bruttó +{gain:.0%} · nettó {net_return(gain, cfg):+.2%} · {T} kereskedési nap")
    st.caption(f"Zárás {m['date']} · VIX {m['vix']:.1f} · küszöb {cfg.min_vix:g}. "
               "A 126 kereskedési nap eltérhet hat naptári hónaptól.")
    show_sample(cfg)
    st.caption("Az alábbi célár- és limitár-összehasonlítás a teljes csoportot vizsgálja, cégszűrés nélkül.")

    with st.expander("Melyik célár és kiszállási idő a legjobb? (jelzéses napok, díjakkal)", expanded=True):
        nets = pd.DataFrame({STOP_NAMES[t]: [net_result(cell(g, t)["strat_q"], amount) for g in GAINS] for t in STOPS},
                            index=[f"+{g:.0%}" for g in GAINS])
        hits = pd.DataFrame({STOP_NAMES[t]: [cell(g, t)["hit"] for g in GAINS] for t in STOPS}, index=nets.index)
        held = pd.DataFrame({STOP_NAMES[t]: [cell(g, t)["days_mean"] for g in GAINS] for t in STOPS}, index=nets.index)
        best = nets.stack().idxmax()
        c1, c2, c3 = st.tabs([f"Átlagos nettó eredmény / ügylet ({amount:,.0f} USD)", "Elérte a célárat", "Átlagos tartási idő (nap)"])
        c1.dataframe(nets.style.format("{:+.2%}").background_gradient(cmap="RdYlGn", axis=None), use_container_width=True)
        c2.dataframe(hits.style.format("{:.1%}"), use_container_width=True)
        c3.dataframe(held.style.format("{:.0f}"), use_container_width=True)
        st.caption(f"Legjobb ügyletenként: **{best[0]} célár, kiszállás legkésőbb {best[1]}** ({nets.loc[best]:+.2%}). "
                   "Rövidebb tartásnál ugyanaz a pénz évente többször forgatható, de csak jelzéses napokon érdemes újra beszállni. "
                   f"Volatilitás ≥ {vol:.0%}, napi forgalom ≥ {liq:,.0f} USD; {study['stocks']} részvény, {study['period']}.")

    # best buy order: highest net among the limit levels that filled on at least half the signal days (market = always)
    ent = study.get("entry", {}).get(f"{vol}|{liq:.0f}|{gain}|{T}", {})
    opts = {0.0: {**sig, "fill": 1.0}} | {float(k): x for k, x in ent.items() if x}
    for x in opts.values():
        x["net"] = net_result(x["strat_q"], amount)
    best = max((k for k, x in opts.items() if x["fill"] >= MIN_FILL), key=lambda k: opts[k]["net"])
    buy_mult = 1 - (best if best else DISCS[0])  # market best: a cap above the close (DISCS[0] < 0) guards against a wild open
    name = lambda k: "Piaci áron, másnap nyitón" if k == 0 else f"Limit: záróár {-k:+.0%} (1 napig)"
    if ent:
        with st.expander("Optimális vételi ár (jelzéses napok, díjakkal)", expanded=True):
            st.dataframe(pd.DataFrame({"Vételi megbízás": [name(k) for k in opts], "Teljesült a vétel": [x["fill"] for x in opts.values()],
                                       "Elérte a célárat": [x["hit"] for x in opts.values()], "…2023 óta": [x["hit_2023"] for x in opts.values()],
                                       "Nettó eredmény / vétel": [x["net"] for x in opts.values()],
                                       "Ha nem érte el": [x["miss_loss"] for x in opts.values()]}),
                         hide_index=True, use_container_width=True,
                         column_config={c: st.column_config.NumberColumn(format="percent") for c in
                                        ("Teljesült a vétel", "Elérte a célárat", "…2023 óta", "Nettó eredmény / vétel", "Ha nem érte el")})
            st.caption(f"Javasolt: **{name(best)}**" + (f" – a gyakorlatban vételi limitár a záróár {-DISCS[0]:+.0%}-án, ami a "
                       "visszamérésben ugyanezt adta, de véd a kiugró nyitóár ellen" if not best else "")
                       + f". Csak olyan megbízás jöhet szóba, ami a jeles napok legalább {MIN_FILL:.0%}-án teljesült. A záróár alatti "
                       "limitárral vett papírok jellemzően tovább esnek, ezért az olcsóbb vétel nem javít az eredményen.")

    no_pick = (f"A piac jelez (VIX {m['vix']:.1f}), de nincs ellenőrzött jelölt: ma ne vegyél." if m["vix"] >= cfg.min_vix else
               "Most nincs beszállási jel. Nincs ellenőrzött jelölt.")

    def show_candidates():
        if not np.isfinite(m["vix"]):
            st.warning("Nincs vételi jel. Hiányzik a legutóbbi lezárt nap SPY- vagy VIX-adata.")
            status.warning(no_pick)
            return
        if not SCAN_FILE.exists():
            st.info("Hiányzik az előszűrés. Részvénykereső → Előszűrés frissítése.")
            status.warning(no_pick)
            return
        scan = joblib.load(SCAN_FILE)
        from paper.scan_coverage import show_coverage
        show_coverage(st, scan)
        h = min(x for x in (21, 63, 126) if x >= T)  # prescreen horizons: nearest at or beyond the exit day
        gcol = f"g{round(gain * 100)}"
        t = scan.get("table")
        if not isinstance(t, pd.DataFrame) or not {"ticker", "price", "rv63", "h", "dv20", gcol}.issubset(t):
            st.warning("Hiányos előszűrés. Nincs vételi jel.")
            status.warning(no_pick)
            return
        if not scan.get("closed_session") or scan.get("date") != m["date"] or (how == ONE and scan.get("lag") != 756):
            st.warning(f"Nem igazolt zárás, eltérő dátum vagy hároméves bázis. Előszűrés: {scan.get('date', 'hiányzik')}, piac: {m['date']}. "
                       "Részvénykereső → Előszűrés frissítése.")
            status.warning(no_pick)
            return
        t = t.loc[t["h"] == h].copy()
        if t.ticker.isna().any() or t.ticker.duplicated().any():
            st.warning("Hibás előszűrés. Nincs vételi jel.")
            status.warning(no_pick)
            return
        spec = load_weights().get("final_prob", {}).get("touch")
        t["p"] = [float(final_prob(p, None, h, rv, spec)) for p, rv in zip(t[gcol], t["rv63"])] if spec else t[gcol]
        t, reasons = display_selection(t, m["vix"], cfg)
        show_exclusions(reasons)
        n_spac, n_weak = (reasons == "spac").sum(), (reasons == "company").sum()
        if t.empty:
            st.info("Nincs a feltételeknek megfelelő részvény.")
            status.warning(no_pick)
            return
        links = "?detail=" + t["ticker"] + f"&amount={amount}&gain={gain}&days={T}"
        if m["vix"] < cfg.min_vix:
            status.warning(f"Most nincs beszállási jel · {m['date']} · VIX a küszöb alatt.")
            prob = f"Modell-esély ({STOP_NAMES[h]})"
            watch = pd.DataFrame({"Ticker": links, "Záróár (USD)": t.price, "Volatilitás": t.rv63,
                                  "Napi forgalom (USD)": t.dv20, "Fundamentum": t.fund,
                                  "Cégérték (USD)": t.mc, "3 éves változás": t.ret3y, prob: t.p})
            formats = {col: st.column_config.NumberColumn(format="percent")
                       for col in ("Volatilitás", "Fundamentum", "3 éves változás", prob)}
            formats["Ticker"] = st.column_config.LinkColumn("Ticker", display_text=r"detail=([^&]+)")
            st.dataframe(watch, hide_index=True, use_container_width=True, column_config=formats)
            return
        status.success(f"Van beszállási jel · {m['date']} · első helyezett {t.ticker.iloc[0]}")
        if how == BIG and len(t) < 5:
            st.warning("Ötnél kevesebb nagy és erős cég felel meg. Egyetlen veszteség is sokat számíthat.")
        t["loss"], t["net"] = similar_stocks(t["rv63"], t["fund"], t["mc"], gain, T, amount)
        st.caption(f"{len(t)} részvény a {scan.get('tickers', len(t))} NASDAQ-részvény előszűréséből ({scan['date']} záróárakkal; "
                   f"{n_spac} SPAC és a cégszűrővel {n_weak} cég kiszűrve); frissítés: Részvénykereső → Előszűrés frissítése.")
        sell = f"Eladási megbízás (+{gain:.0%})"
        st.dataframe(pd.DataFrame({"Ticker": links, "Záróár": t["price"], "Vételi limitár": t["price"] * buy_mult, sell: t["price"] * (1 + gain),
                                   "Volatilitás": t["rv63"], "Napi forgalom (USD)": t["dv20"], "Fundamentum": t["fund"], "Cégérték (USD)": t["mc"],
                                   "3 éves változás": t["ret3y"],
                                   "Bukás, ha nem éri el": t["loss"], "Nettó hasonlóknál": t["net"],
                                   f"Modell-esély ({STOP_NAMES[h]})": t["p"]}), hide_index=True, use_container_width=True,
                     column_config={"Ticker": st.column_config.LinkColumn("Ticker", display_text=r"detail=([^&]+)",
                                                                           help="Kattints: a papír saját oldala új lapon"),
                                    "Záróár": st.column_config.NumberColumn(format="%.2f"),
                                    "Vételi limitár": st.column_config.NumberColumn(format="%.2f", help=f"Napi megbízás: {name(best)}"
                                                                                    + (f" (plafon: záróár {-DISCS[0]:+.0%})" if not best else "") + "."),
                                    sell: st.column_config.NumberColumn(format="%.2f", help=f"A tényleges vételár +{gain:.0%}-ára állítsd."),
                                    "Volatilitás": st.column_config.NumberColumn(format="percent"),
                                    "Napi forgalom (USD)": st.column_config.NumberColumn(format="compact", help="Az elmúlt 20 nap medián napi forgalma."),
                                    "Fundamentum": st.column_config.NumberColumn(format="percent", help="A cég helye a NASDAQ-cégek között: 100% = legerősebb."),
                                    "Cégérték (USD)": st.column_config.NumberColumn(format="compact", help="Részvényszám a legutóbbi SEC-beadványból × ár."),
                                    "3 éves változás": st.column_config.NumberColumn(format="percent", help="A mai ár a 3 évvel ezelőttihez képest (osztalékkal). Üres: nincs 3 éve tőzsdén."),
                                    "Bukás, ha nem éri el": st.column_config.NumberColumn(format="percent", help="Hasonló volatilitású és fundamentumú papírok "
                                                                                          "átlagos hozama a kiszálláskor, ha nem érték el a célárat (2021–2026, minden nap)."),
                                    "Nettó hasonlóknál": st.column_config.NumberColumn(format="percent", help="Ugyanezen papírok átlagos nettó eredménye "
                                                                                       "ügyletenként, díjakkal (2021–2026, minden nap, nem csak jelzéskor)."),
                                    f"Modell-esély ({STOP_NAMES[h]})": st.column_config.NumberColumn(format="percent")})

    show_candidates()
    if np.isfinite(m["vix"]):
        rescue_help(m, gain)
    st.subheader("Összehasonlító adatok a teljes csoportra")
    fund_caption(gain, how)
    rows = [(f"Elérte a +{gain:.0%}-ot", "hit", "{:.1%}"), ("…2023 óta", "hit_2023", "{:.1%}"), ("Átlagos eredmény ügyletenként, díjak nélkül", "result", "{:+.2%}"),
            (f"Átlagos nettó eredmény, {amount:,.0f} USD, díjakkal", "net", "{:+.2%}"), (f"Nettó nyereség, ha eléri a +{gain:.0%}-ot", "net_hit", "{:+.2%}"),
            (f"Ha nem érte el: átlagos hozam a kiszálláskor ({T}. nap)", "miss_loss", "{:+.1%}"), ("Medián napok a célárig", "days_median", "{:.0f}"),
            ("Átlagos tartási idő (nap)", "days_mean", "{:.0f}"), ("Legrosszabb hónap találati aránya", "worst_month", "{:.1%}"), ("Esetek száma", "n", "{:,}")]
    st.markdown(f"**Visszamérés: +{gain:.0%}, legfeljebb {STOP_NAMES[T]}** ({study['stocks']} részvény, {study['period']}, "
                f"volatilitás ≥ {vol:.0%}, napi forgalom ≥ {liq:,.0f} USD)")
    st.table(pd.DataFrame({"Jellel": [f.format(sig[k]) for _, k, f in rows], "Jel nélkül": [f.format(nos[k]) for _, k, f in rows]},
                          index=[r[0] for r in rows]))
    st.caption(f"Kockázat: kb. minden {1 / max(1 - sig['hit'], 1e-3):.0f}. ügylet nem éri el a célt, és ilyenkor átlagosan "
               f"{sig['miss_loss']:+.0%} a hozam. Az egy napon vett részvények együtt mozognak, így egy rossz hónapban a lista egésze bukhat. "
               "A csődbe ment cégek hiányoznak az adatból, ezért a valós számok rosszabbak lehetnek. A díjak: USA online, vételkor és eladáskor is "
               f"{COST['pct']:.2%}, legalább {COST['min']:.0f} USD; devizaváltás és adó nélkül. Oktatási célú becslés, nem befektetési tanács.")


@st.cache_data(ttl=3600, show_spinner=False)
def own_history(tk, amount, gain=0.05, T=126):
    """A papír saját elmúlt 10 éve ugyanezzel a stratégiával: minden nap beszállás, +gain eladási megbízás, kiszállás T nap után."""
    from entry_study import fear_signal, net_result, outcome, summary, ticker_cases
    from sim import yf_download
    raw = yf_download([tk, "SPY", "^VIX"], period="10y")
    d = ticker_cases(*(raw[f][tk] for f in ("Open", "High", "Low", "Close")), gains=(gain,), stops=(T,))
    if d is None:
        return None, None
    d = outcome(d, gain, T)
    d["fear"] = fear_signal(raw["Close"]["SPY"].dropna(), raw["Close"]["^VIX"]).reindex(d.index).fillna(False).to_numpy()
    out = {k: summary(x) for k, x in (("Jellel", d[d["fear"]]), ("Jel nélkül", d[~d["fear"]]), ("Összes nap", d))}
    for x in out.values():
        if x:
            x["net"] = net_result(x["strat_q"], amount)
    return out, f"{d.index[0].date()} – {d.index[-1].date()}"


def fund_text(tk):
    """A papír fundamentális pontszáma a napi előszűrésből."""
    import joblib

    from fundamentals import WEAK
    from scan import SCAN_FILE
    t = joblib.load(SCAN_FILE)["table"] if SCAN_FILE.exists() else pd.DataFrame()
    x = t.loc[t["ticker"] == tk, "fund"].dropna() if "fund" in t else []
    if not len(x):
        return "**Fundamentum:** nincs pontszám (hiányzó vagy külföldi beszámoló, illetve túl kis forgalom)."
    v = float(x.iloc[0])
    return (f"**Fundamentum: {v:.0%}** (100% = legerősebb NASDAQ-cég)" + (" – gyenge: a hasonló cégek a múltban nagyobbat buktak." if v < WEAK else "."))


def detail_header(tk, amount, gain=0.05, T=126):
    st.subheader(f"{tk} · +{gain:.0%} / legfeljebb {STOP_NAMES[T]}")
    m = market_now()
    st.markdown(("**Ma van beszállási jel** (piaci félelem)." if m["fear"] else "**Ma nincs beszállási jel.**")
                + f" VIX {m['vix']:.1f} ({m['date']}).")
    st.markdown(fund_text(tk))
    with st.spinner("A papír saját múltja ezzel a stratégiával..."):
        h, period = own_history(tk, amount, gain, T)
    if h:
        rows = [(f"Elérte a +{gain:.0%}-ot {T} napon belül", "hit", "{:.1%}"), (f"Átlagos nettó eredmény, {amount:,} USD, díjakkal", "net", "{:+.2%}"),
                (f"Ha nem érte el: átlagos hozam a {T}. napon", "miss_loss", "{:+.1%}"), ("Medián napok a célárig", "days_median", "{:.0f}"),
                ("Beszállási napok", "n", "{:,}")]
        st.markdown(f"**A papír saját múltja** ({period}; minden kereskedési nap beszállás másnap nyitón, eladás +{gain:.0%}-on, "
                    f"különben a {T}. nap záróján)")
        st.table(pd.DataFrame({k: [("—" if not x or pd.isna(x[c]) else f.format(x[c])) for _, c, f in rows] for k, x in h.items()},
                              index=[r[0] for r in rows]))
        st.caption("Egyetlen papír múltja kevés független esetet ad (az egymást követő napok kimenete összefügg); a lista számai "
                   f"sok papír átlagán mértek. Alább a teljes modell számítása a mai ár +{gain:.0%}-ára, {T} kereskedési napra.")


@st.cache_resource(show_spinner="Árfolyam-előzmények betöltése...")
def hist_data(mtime):
    from entry_study import actual_price_factor, history
    raw = history()
    c = raw["Close"].astype(float)
    c = c[c["SPY"].notna()]  # days only the VIX index has (stock holidays)
    raw = raw.loc[c.index]
    # min_periods: a stock's own missing days (halts, late listing) do not blank the whole window, as in the study
    return (raw, np.log(c.where(c > 0)).diff().rolling(63, min_periods=60).std() * np.sqrt(252), (c * raw["Volume"]).rolling(20, min_periods=18).median(),
            actual_price_factor(raw["Stock Splits"]))


MONTHS = ["január", "február", "március", "április", "május", "június", "július", "augusztus", "szeptember", "október", "november", "december"]


def signal_calendar(sig, vix):
    """Naptár a döntési naphoz: zöld = volt beszállási jel. sig, vix: napi sorozat a kereskedési napokon. Vissza: a választott nap."""
    ss = st.session_state
    if ss.get("bt_day") not in sig.index:  # latest signal whose 6-month trade is already over
        ss.bt_day = sig.index[:-130][sig.to_numpy()[:-130]][-1]
    per = sig.groupby([sig.index.year, sig.index.month]).sum()
    years = sorted(set(sig.index.year), reverse=True)
    y = st.selectbox("Év", years, index=years.index(ss.bt_day.year), format_func=lambda v: f"{v} ({per[v].sum()} jel)")
    ms = list(per[y].index)
    m = st.selectbox("Hónap", ms, index=ms.index(ss.bt_day.month) if ss.bt_day.year == y else int(np.argmax(per[y].to_numpy())),
                     format_func=lambda v: f"{MONTHS[v - 1]} ({per[y][v]} jel)", key=f"bt_month_{y}")
    st.html("<style>[class*='st-key-bt_d_'] button{padding:.15rem 0;min-height:2rem;width:100%}"
            "[class*='st-key-bt_d_sig'] button{background:#1a7f37;color:#fff;border-color:#1a7f37}"
            f".st-key-bt_d_{'sig' if sig[ss.bt_day] else 'no'}_{ss.bt_day:%Y%m%d} button{{outline:3px solid #ff9800;font-weight:700}}</style>")
    first = pd.Timestamp(y, m, 1)
    for col, nm in zip(st.columns(5, gap="small"), ("H", "K", "Sze", "Cs", "P")):
        col.caption(nm)
    for mon in pd.date_range(first - pd.Timedelta(days=first.weekday()), first + pd.offsets.MonthEnd(0), freq="7D"):
        for k, col in enumerate(st.columns(5, gap="small")):
            x = mon + pd.Timedelta(days=k)
            if x.month != m:
                continue
            if x in sig.index:
                on = bool(sig[x])
                col.button(str(x.day), key=f"bt_d_{'sig' if on else 'no'}_{x:%Y%m%d}", on_click=ss.__setitem__, args=("bt_day", x), width="stretch",
                           help=f"{'Volt beszállási jel' if on else 'Nem volt jel'}, VIX {vix.asof(x):.1f}")
            else:  # exchange holiday or no data yet
                col.button(str(x.day), key=f"bt_d_x_{x:%Y%m%d}", disabled=True, width="stretch")
    st.caption(f"🟩 volt beszállási jel · színtelen: nem volt · narancs keret: a választott nap ({ss.bt_day:%Y.%m.%d}.)")
    return ss.bt_day


def backtest_page():
    """Visszateszt: egy múltbeli napon a rendszer által jelzett papírok, és mi lett volna, ha megveszem őket."""
    from entry_study import COST, DISCS, GAINS, HIST_FILE, LIQ_LEVELS, STOPS, fear_signal, history, trade
    buy_name = lambda k: "Piaci áron, másnap nyitón" if not k else f"Limit: záróár {-k:+.0%} (1 napig)"
    if not HIST_FILE.exists():
        with st.spinner("Árfolyam-előzmények letöltése (kb. 10 perc)..."):
            history(refresh=True)
    raw, rv, dv, fac = hist_data(HIST_FILE.stat().st_mtime)
    c = raw["Close"]
    spy, vix = c["SPY"].dropna(), c["^VIX"].dropna()
    signal = fear_signal(spy, vix).loc["2013":]
    with st.container(border=True, horizontal=True, key="controls"):
        st.markdown("**Beszállási döntés napja** (záróár után)")
        with st.container(key="calendar"):
            d = signal_calendar(signal, vix)
        vol = st.radio("Minimális volatilitás (évesített)", [0.5, 0.8, 1.2], index=1, horizontal=True, format_func=lambda v: f"{v:.0%}")
        liq = st.select_slider("Minimális napi forgalom (USD)", LIQ_LEVELS, value=1e6, format_func=lambda x: "nincs" if not x else f"{x / 1e6:g} millió")
        gain = st.select_slider("Célár (eladási megbízás a vételár fölött)", GAINS, value=0.1, format_func=lambda g: f"+{g:.0%}")
        T = st.select_slider("Kiszállás legkésőbb", STOPS, value=126, format_func=lambda t: f"{STOP_NAMES[t]} ({t} nap)")
        disc = st.radio("Vételi megbízás", [0.0, *DISCS], format_func=buy_name)
        how = st.radio("Cégek szűrése", FILTERS, help=FILTER_HELP)
        rescue = st.checkbox("Pótvétel −20%-nál, ha még tart a pánik", value=True,
                             help="Ha a cég a vételár alá 20%-kal esik, és a VIX előző nap legalább 24,5-ön zárt: még egy ugyanekkora vétel, az eladás az átlagár fölött.")
        top = st.slider("Megjelenített jelöltek", 1, 30, 10, help="Csak a lista első cégét vesszük meg; a többi sor összehasonlítás.")
        amount = st.number_input("Befektetett összeg (USD)", min_value=100, value=2000, step=100)
        min_price = st.number_input("Minimális részvényár (USD)", min_value=0.0, value=1.0, step=0.5)
        refresh = st.button("Árfolyam-előzmények frissítése", help="Új letöltés a Yahoo Finance-ről (kb. 10 perc).")
    if refresh:
        with st.spinner("Árfolyam-előzmények letöltése (kb. 10 perc)..."):
            history(refresh=True)
        st.rerun()
    sig = bool(signal[d])
    st.subheader(f"Visszateszt: {d.date()} · +{gain:.0%} / legfeljebb {STOP_NAMES[T]}")
    why = f"VIX {float(vix.asof(d)):.1f}"
    (st.success if sig else st.warning)((f"**Ezen a napon volt beszállási jel** ({why})." if sig else
                                         f"**Ezen a napon nem volt beszállási jel** ({why}); a rendszer nem javasolt volna vételt, "
                                         "az alábbi eredmény csak összehasonlítás."))
    stocks = [x for x in c.columns if x not in ("SPY", "^VIX")]
    # prices as actually traded that day: Yahoo back-adjusts for later (reverse) splits, which would leak the future
    t = pd.DataFrame({"price": c.loc[d, stocks] * fac.loc[d, stocks], "fac": fac.loc[d, stocks], "rv63": rv.loc[d, stocks],
                      "dv20": dv.loc[d, stocks]})
    t["ret3y"] = three_year_return(c.loc[:d]).reindex(t.index)
    scores = HERE / "data" / "fund_scores.parquet"
    t["fund"] = t["mc"] = np.nan
    if scores.exists():
        f = pd.read_parquet(scores)
        f = f[(f["date"] <= d) & (f["date"] > d - pd.Timedelta(days=40))].sort_values("date").groupby("ticker").last()
        t["fund"], t["mc"] = f["rank"].reindex(t.index), f["mc"].reindex(t.index)
    cfg = selection_config(how, vol, liq, min_price, top)
    t, reasons = display_selection(t.assign(ticker=t.index), vix.asof(d), cfg)
    show_exclusions(reasons)
    t = t.set_index("ticker")
    st.caption("Fundamentum szerint, egyezésnél ticker szerint. A modell-esély alapú sorrend csak élőben érhető el.")
    if t.empty:
        st.info("Ezen a napon egy papír sem felelt meg a feltételeknek.")
        return
    if sig and pd.notna(vix.get(d)) and vix[d] >= cfg.min_vix:
        from replay.session import offer
        offer(st, raw, d, t.index, cfg, gain, T, amount, TRADING_DAY, factors=fac)
    rows, trades = [], {}
    for tk, x in t.iterrows():
        r = trade(*(raw[f][tk].astype(float) for f in ("Open", "High", "Low", "Close")), d, gain, T, disc, vix=vix if rescue else None)
        trades[tk] = r
        net = None
        if "ret" in r:  # commissions on both sides, as in the study
            put = amount * r["parts"]
            v = put * (1 + r["ret"])
            buy_fee, sell_fee = r["parts"] * max(COST["pct"] * amount, COST["min"]), max(COST["pct"] * v, COST["min"])
            net = v - sell_fee - put - buy_fee
        rows.append({"Ticker": tk, "Záróár": x["price"], "Volatilitás": x["rv63"], "Napi forgalom (USD)": x["dv20"],
                     "Fundamentum": x["fund"], "Cégérték (USD)": x["mc"], "3 éves változás": x["ret3y"], "Vétel napja": r.get("buy_date"), "Vételár": r.get("buy_px", np.nan) * x["fac"],
                     "Pótvétel": (f"{r['rescue_px'] * x['fac']:.2f} ({r['drop_date']:%Y-%m-%d})" if r.get("parts") == 2 else
                                  "nem: nincs pánik" if "drop_date" in r else ""),
                     "Eladási megbízás": r.get("target", np.nan) * x["fac"],
                     "Kimenet": r["status"], "Kiszállás napja": r.get("exit_date"), "Kereskedési nap": r.get("days"),
                     "Hozam": r.get("ret"), "Nettó (USD)": net})
    res = pd.DataFrame(rows)
    one = res.iloc[0]  # one open position at a time: only the first of the list is bought
    net, inv = one["Nettó (USD)"], trades[one["Ticker"]].get("parts", 1) * amount
    c1, c2, c3 = st.columns(3)
    c1.metric("Megvett cég" if pd.notna(net) else "Első jelölt", one["Ticker"])
    c2.metric("Kimenet", one["Kimenet"])
    c3.metric("Nettó eredmény (USD)", f"{net:+,.0f}" if pd.notna(net) else "—", f"{net / inv:+.2%}" if pd.notna(net) else None)
    if len(res) > 1:
        st.caption("Egyszerre egy nyitott pozíció: a fenti szám csak a lista első cégére vonatkozik. A többi sor azt mutatja, mi lett volna, ha azt választod helyette.")
    st.dataframe(res, hide_index=True, use_container_width=True,
                 column_config={"Záróár": st.column_config.NumberColumn(format="%.2f"), "Vételár": st.column_config.NumberColumn(format="%.2f"),
                                "Eladási megbízás": st.column_config.NumberColumn(format="%.2f"),
                                "Fundamentum": st.column_config.NumberColumn(format="percent"),
                                "Cégérték (USD)": st.column_config.NumberColumn(format="compact"),
                                "3 éves változás": st.column_config.NumberColumn(format="percent"),
                                "Volatilitás": st.column_config.NumberColumn(format="percent"), "Hozam": st.column_config.NumberColumn(format="percent"),
                                "Napi forgalom (USD)": st.column_config.NumberColumn(format="compact"),
                                "Nettó (USD)": st.column_config.NumberColumn(format="%+.0f"),
                                "Vétel napja": st.column_config.DateColumn(), "Kiszállás napja": st.column_config.DateColumn()})
    st.caption(f"{len(stocks)} NASDAQ-részvény (csak ma is jegyzett cégek: a csődbe mentek hiányoznak). "
               "A sorrend az élő listáéval egyező: az erősebb fundamentumú cégek elöl, az akkor már beadott SEC-számokból. "
               f"Díjak vételkor és eladáskor is: {COST['pct']:.2%}, legalább {COST['min']:.0f} USD; a nyitott pozíciók mai értéken, eladási díjjal. "
               "Az árak és az árszűrő a döntés napján ténylegesen kereskedett árak (a későbbi részvényösszevonások visszaszámolva). "
               "A százalék a pótvétellel együtt befektetett összegre vonatkozik. Oktatási célú visszateszt, nem befektetési tanács.")
    pick = st.selectbox("Grafikon", [tk for tk in res["Ticker"] if "buy_date" in trades[tk]])
    if pick:
        f = float(t.loc[pick, "fac"])  # chart in the prices of the decision day, like the table
        r = {**trades[pick], **{k: trades[pick][k] * f for k in ("buy_px", "target", "exit_px", "rescue_px") if k in trades[pick]}}
        px = raw.xs(pick, axis=1, level=1)[["Open", "High", "Low", "Close"]].astype(float).dropna() * f
        lo, hi = px.index.searchsorted(d) - 30, px.index.searchsorted(r["exit_date"]) + 15
        px = px.iloc[max(lo, 0):hi]
        fig = go.Figure(go.Candlestick(x=px.index, open=px["Open"], high=px["High"], low=px["Low"], close=px["Close"], name=pick))
        fig.add_hline(y=r["buy_px"], line=dict(color="#1f77b4"), annotation_text=f"vétel {r['buy_px']:.2f}", annotation_position="bottom left")
        fig.add_hline(y=r["target"], line=dict(color="#2ca02c", dash="dash"), annotation_text=f"eladási megbízás {r['target']:.2f}", annotation_position="top left")
        fig.add_vline(x=d, line=dict(color="gray", dash="dot"))
        if "rescue_px" in r:
            fig.add_scatter(x=[r["drop_date"]], y=[r["rescue_px"]], mode="markers+text", text=["pótvétel"], textposition="bottom center",
                            marker=dict(size=11, color="#ff9800"), name="")
        fig.add_scatter(x=[r["buy_date"], r["exit_date"]], y=[r["buy_px"], r["exit_px"]], mode="markers+text",
                        text=["vétel", r["status"]], textposition="top center", marker=dict(size=11, color=["#1f77b4", "#d62728"]), name="")
        fig.update_layout(height=480, xaxis_rangeslider_visible=False, showlegend=False, margin=dict(t=30, b=10))
        st.plotly_chart(fig, use_container_width=True)


if detail:  # opened from the target-strategy list: only this stock, target = last close +gain, exit after `days` trading days
    from sim import yf_download
    ticker, amount = detail.strip().upper(), int(st.query_params.get("amount", 2000))
    gain, days = float(st.query_params.get("gain", 0.05)), int(st.query_params.get("days", 126))
    if days not in STOP_NAMES or not 0 < gain <= 1:
        gain, days = 0.05, 126
    detail_header(ticker, amount, gain, days)
    last = yf_download([ticker], period="5d")["Close"][ticker].dropna()
    if last.empty:
        st.error(f"Nincs árfolyamadat: {ticker}")
        st.stop()
    target, end = round(float(last.iloc[-1]) * (1 + gain), 4), (last.index[-1] + days * TRADING_DAY).date()
    run, own, intraday, n, use_claude, api_key = True, [], True, 10000, False, ""
    tomorrow = dt.date.today() + dt.timedelta(days=1)
else:
    if mode == "Napi döntés":
        from paper.dashboard import show
        show(st, TRADING_DAY)
        st.stop()
    if mode == "Szimuláció":
        simulation_page()
        st.stop()
    if mode == "Visszateszt":
        backtest_page()
        st.stop()
    if mode == "Részvénykereső":
        screener()
        st.stop()
    if mode == "+5–10% / max 6 hónap":
        plus5()
        st.stop()

    with st.container(border=True, horizontal=True, key="controls"):
        ticker = st.text_input("Részvénykód (Yahoo Finance)", "AAPL").strip().upper()
        target = st.number_input("Célár", min_value=0.01, value=None, placeholder="pl. 300")
        tomorrow = dt.date.today() + dt.timedelta(days=1)
        end = st.date_input("Célár határideje", dt.date.today() + dt.timedelta(days=90), min_value=tomorrow)
        intraday = st.radio("Mi számít elérésnek?", ["Napon belüli csúcs / mélypont", "Csak a napi záróár"],
                            help="Napon belül: elég, ha a kereskedés közben egyszer eléri a célárat. "
                                 "Záróár: a napi záróárnak kell elérnie.") == "Napon belüli csúcs / mélypont"
        st.caption("Csak long: a célár a mostani ár fölött legyen. A visszamérés NASDAQ-részvényekre készült.")
        run = st.button("Számítás indítása", type="primary", use_container_width=True)
        with st.expander("Beállítások"):
            n = st.select_slider("Szimulált pályák száma", [2000, 5000, 10000, 20000], 10000)
            use_claude = st.radio("Hír- és eseményelemzés", ["Ingyenes (helyi)", "Claude AI (webes kutatás)"],
                                  help="Ingyenes: Yahoo-hírek, szótár alapú sentiment. Claude: webes keresés, relevancia-szűrés, "
                                       "további céges és ágazati események; futtatásonként néhány cent API-költség.") != "Ingyenes (helyi)"
            api_key = st.text_input("Anthropic API-kulcs", type="password", disabled=not use_claude,
                                    help="Üresen hagyva az ANTHROPIC_API_KEY környezeti változót vagy az `ant auth login` bejelentkezést használja.")
            calib = load_weights()
            st.caption(f"Súlyok kalibrálva: {calib.get('created') or 'még nem'} · visszamérés: "
                       f"{calib.get('backtest', {}).get('period', 'még nem futott')}")
            if st.button("Súlyok újrakalibrálása (≈30 perc)", use_container_width=True):
                with st.spinner("S&P 500 és NASDAQ árfolyamok, elemzői előzmények, VIX-görbe letöltése és regresszió..."):
                    calibrate.run()
                st.rerun()
            st.caption("A visszamérést (≈10 perc) parancssorból indítsd: `python backtest.py`")

    with st.expander("Saját események (pl. várt termékbemutató, saját forgatókönyv)"):
        own = st.data_editor(
            pd.DataFrame({"Dátum": pd.Series(dtype="datetime64[ns]"), "Név": pd.Series(dtype=str),
                          "Várható hatás %": pd.Series(dtype=float), "Bizonytalanság %": pd.Series(dtype=float)}),
            num_rows="dynamic", use_container_width=True,
            column_config={"Dátum": st.column_config.DateColumn(min_value=tomorrow),
                           "Várható hatás %": st.column_config.NumberColumn(help="Várható árváltozás aznap, pl. -3 vagy 5"),
                           "Bizonytalanság %": st.column_config.NumberColumn(min_value=0, help="Az aznapi változás szórása, pl. 2")})
        own = own.dropna(subset=["Dátum", "Várható hatás %"]).to_dict("records")

if not run:
    st.info("A számítás indítása után itt jelenik meg a célár elérésének becsült esélye és a szimulált árfolyamgörbe.")
    st.stop()
if not ticker or target is None:
    st.error("A ticker és a célár megadása kötelező.")
    st.stop()


with st.spinner("Árfolyamok, opciók, elemzői adatok, hírek és események letöltése, szimuláció..."):
    try:
        r = cached(ticker, target, end, n, "claude" if use_claude else "free", api_key.strip() or None, own, intraday, version)
    except Exception as e:
        st.error(f"Hiba: {e}")
        st.stop()

up = target >= r["price"]
cur = r["currency"]
x = r["dates"]
paths = r["paths"]
q = np.percentile(paths, [5, 25, 50, 75, 95], axis=0)
W = r["calib"]
bt = W.get("backtest", {})
pc = W.get("prob_calibration", {})
end_str = x[-1].strftime("%Y. %m. %d.")

nq = HERE / "data" / "nasdaq.csv"
if nq.exists() and ticker not in set(pd.read_csv(nq, keep_default_na=False)["Symbol"]):
    st.info(f"A {ticker} nincs a NASDAQ jegyzett részvényei között; a 90%-os küszöbök NASDAQ-részvényeken készültek, "
            "más piacon a megbízhatóság nincs visszamérve.")
st.subheader(f"{r['name']} ({ticker}) · utolsó záróár {r['price']:.2f} {cur} · célár {target:g} ({target / r['price'] - 1:+.1%})")
if r["warning"]:
    st.warning(r["warning"])
if r["summary"]:
    st.info(f"**Claude összefoglaló:** {r['summary']}")

st.markdown(f"### {r['p_touch']:.0%} az esélye, hogy {end_str}-ig eléri a {target:g} {cur} célárat")
st.markdown(f"és {r['p_end']:.0%}, hogy aznap {'felette' if up else 'alatta'} is lesz.")
c = st.columns(4)
c[0].metric("Eléri a dátumig", f"{r['p_touch']:.0%}",
            help=f"Legalább egyszer {'napon belül' if r['high'] is not None else 'záróáron'} "
                 f"{'eléri vagy meghaladja' if up else 'eléri vagy alá megy'} a célárat. "
                 + (f"Nyers modell: {r['p_touch_raw']:.1%}; a visszamérés alapján korrigálva."
                    if abs(r['p_touch'] - r['p_touch_raw']) > 1e-9 else "A visszamérés szerint korrekció nélkül a legpontosabb."))
c[1].metric(f"A dátumkor {'felette' if up else 'alatta'}", f"{r['p_end']:.0%}",
            help=f"Nyers modell: {r['p_end_raw']:.1%}; a visszamérés alapján korrigálva.")
c[2].metric("Várható ár (medián)", f"{q[2, -1]:.2f}", f"{q[2, -1] / r['price'] - 1:+.1%}")
c[3].metric("90%-os ársáv", f"{q[0, -1]:.0f}–{q[4, -1]:.0f}")

acc = W.get("accuracy", {}).get(r["kind"], {})
vd, p = r.get("verdict"), r["p_touch"]
band = next((b for b in acc.get("bands", []) if b["lo"] <= p < b["hi"]), None)
if vd:
    grp = (f"{vd['h']} napos horizont, {VOL_NAMES.get(vd['n_vol'], VOL_NAMES[3])[vd['bucket']]} volatilitású részvények "
           f"(most {r['rv63']:.0%})" + (f", {G_NAMES[vd['g_bucket']]} célár" if vd.get("g_bucket") is not None else "") +
           "")
    vk = W["verdict"][r["kind"]]
    guarantee = (f"A küszöb 95%-os bizonyossággal legfeljebb {1 - vk['goal']:.0%} hibát garantál (Geifman–El-Yaniv-korlát), "
                 "és negyedévente igazodik a lezárult kimenetekhez. " if vk.get("method") == "SGR+ACI" else "")
    seen = lambda side: (f" {vk['select_until'][:4]} óta ilyen esetekben a válasz {vd[side + '_val_correct']:.0%}-ban volt helyes "
                         f"({vd[side + '_val_n']} ellenőrző eset)." if vd.get(side + "_val_correct") is not None else "")
if vd and vd["yes_from"] is not None and p >= vd["yes_from"]:
    st.success(f"**VÁLASZ: ELÉRI.** A modell esélye {p:.0%} (≥ {vd['yes_from']:.0%}; csoport: {grp}). " + guarantee + seen("yes"))
elif vd and vd["no_until"] is not None and p <= vd["no_until"]:
    st.error(f"**VÁLASZ: NEM ÉRI EL.** A modell esélye {p:.0%} (≤ {vd['no_until']:.0%}; csoport: {grp}). " + guarantee + seen("no"))
else:
    zones = " vagy ".join(z for z in ((f"{vd['no_until']:.0%} alatt" if vd and vd["no_until"] is not None else ""),
                                      (f"{vd['yes_from']:.0%} felett" if vd and vd["yes_from"] is not None else "")) if z)
    st.warning(f"**VÁLASZ: 90%-os biztonsággal nem dönthető el.** Az esély {p:.0%}. " +
               (f"Ennél a horizontnál és volatilitásnál határozott választ a modell {zones} ad, mert csak ott volt "
                "a későbbi években is legalább 90%-ban helyes. " if zones else
                "Ennél a horizontnál és volatilitásnál a visszamérés egyik irányban sem igazolt 90%-os találati arányt. ") +
               (f"Ilyen esélynél a tipp (eléri / nem éri el) a visszamérésben {band['correct']:.0%}-ban volt helyes "
                f"({band['n']} előrejelzés). " if band else ""))
rel = bt.get("reliability", {}).get(r["kind"], {}).get("calibrated", [])
b = next((b for b in rel if b["lo"] <= r["p_touch"] < b["hi"]), None)
if b:
    st.caption(f"Kalibráció: a modell {b['lo']:.0%}–{b['hi']:.0%} közötti célár-esélyei átlagosan {b['pred']:.0%}-ot mondtak, "
               f"és {b['actual']:.0%}-ban teljesültek ({b['n']} előrejelzés).")

# 1. Árfolyam-szimuláció
fig = go.Figure()
h = r["close"].iloc[-250:]
for p in paths[:20]:
    fig.add_scatter(x=x, y=p, line=dict(width=0.5, color="rgba(120,120,120,0.35)"), showlegend=False, hoverinfo="skip")
for lo, hi, name, op in [(0, 4, "90%-os sáv", 0.15), (1, 3, "50%-os sáv", 0.3)]:
    fig.add_scatter(x=x, y=q[hi], line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=x, y=q[lo], fill="tonexty", fillcolor=f"rgba(31,119,180,{op})", line=dict(width=0), name=name)
fig.add_scatter(x=h.index, y=h, name="Eddigi árfolyam", line=dict(color="#333"))
fig.add_scatter(x=x, y=q[2], name="Medián pálya", line=dict(color="#1f77b4", width=2))
fig.add_hline(y=target, line_dash="dash", line_color="red", annotation_text=f"Célár: {target:g}")
ev = r["events"]
for is_mkt, label, color in [(True, "Makroesemények", "#8c6bb1"), (False, "Céges / saját események", "orange")]:
    sub = ev[ev["Piaci"] == is_mkt]
    if len(sub):
        idx = sub["Nap"].to_numpy()
        fig.add_scatter(x=x[idx], y=q[2, idx], mode="markers", marker=dict(symbol="diamond", size=11 if is_mkt else 13, color=color),
                        name=label, text=sub["Esemény"] + ": " + sub["Megjegyzés"], hovertemplate="%{x|%Y-%m-%d}<br>%{text}<extra></extra>")
        if not is_mkt:
            for d in x[idx]:
                fig.add_vline(x=d, line_dash="dot", line_color="orange")
fig.update_layout(height=480, hovermode="x unified", margin=dict(t=30), legend=dict(orientation="h", y=1.02, yanchor="bottom"))
st.markdown("**Szimulált árfolyam-pályák**")
st.plotly_chart(fig, use_container_width=True)

# 2. Esély az idő függvényében és 3. esély különböző célárakra
left, right = st.columns(2)
with left:
    f2 = go.Figure(go.Scatter(x=x, y=r["hit_curve"] * 100, fill="tozeroy", line=dict(color="#d62728"),
                              hovertemplate="%{x|%Y-%m-%d}: %{y:.0f}%<extra></extra>"))
    f2.update_layout(height=320, margin=dict(t=40), title="Esély az idő függvényében",
                     yaxis=dict(title="%", range=[0, 100]))
    st.plotly_chart(f2, use_container_width=True)
with right:
    grid = np.linspace(r["price"] * 0.6, r["price"] * 1.4, 41)
    pmax = (paths if r["high"] is None else r["high"]).max(1)
    pmin = (paths if r["low"] is None else r["low"]).min(1)
    probs = [calibrate_prob(float((pmax >= g).mean() if g >= r["price"] else (pmin <= g).mean()), pc.get(r["kind"])) for g in grid]
    f3 = go.Figure(go.Scatter(x=grid, y=np.array(probs) * 100, line=dict(color="#2ca02c"),
                              hovertemplate="célár %{x:.2f}: %{y:.0f}%<extra></extra>"))
    f3.add_vline(x=target, line_dash="dash", line_color="red")
    f3.add_vline(x=r["price"], line_dash="dot", line_color="#333")
    f3.update_layout(height=320, margin=dict(t=40), title=f"Esély célárak szerint ({end_str}-ig)",
                     xaxis=dict(title=f"célár ({cur})"), yaxis=dict(title="%", range=[0, 100]))
    st.plotly_chart(f3, use_container_width=True)

# Részletek
sig_fmt = {"Kalibrált súly (éves)": "{:+.2%}", "Hozzájárulás (éves)": "{:+.2%}", "Jelzés": "{:+.2f}"}
with st.expander("Mi alapján számol a modell (várható hozam, volatilitás, események, jelzések, hírek)"):
    a, b2 = st.columns(2)
    with a:
        st.markdown("**Várható hozam összetevői (a teljes időtávra)**")
        st.dataframe(r["drift"].style.format({"Hatás az időtávon": "{:+.2%}"}), hide_index=True, use_container_width=True)
        st.caption(f"Összesen: {r['drift']['Hatás az időtávon'].sum():+.2%} várható log-hozam (az események várható hatása nélkül)")
        st.markdown("**Volatilitás és kockázat**")
        st.dataframe(r["vol"], hide_index=True, use_container_width=True)
    with b2:
        st.markdown("**Események a szimulált időtávban**")
        if len(ev):
            st.dataframe(ev[["Esemény", "Dátum", "Megjegyzés"]].assign(Dátum=ev["Dátum"].dt.date), hide_index=True, use_container_width=True)
        else:
            st.write("Nincs ismert esemény az időtávban.")
        st.markdown("**Értékeltség és elemzői adatok** (tájékoztató)")
        st.dataframe(r["fund"], hide_index=True, use_container_width=True)
    st.markdown("**Elemzői és EPS-jelzések** (a súly a backtestből jön)")
    st.dataframe(r["fsig"].style.format(sig_fmt), hide_index=True, use_container_width=True)
    st.markdown("**Technikai mutatók** (+1 bullish, −1 bearish; a súly a backtestből jön)")
    st.dataframe(r["ind"].style.format(sig_fmt), hide_index=True, use_container_width=True)
    st.markdown(f"**Hírek és sentiment** (súlyozott átlag: {r['sent']:+.2f}, skála −1…+1)")
    news = r["news"]
    if len(news):
        st.dataframe(news[["Dátum", "Sentiment", "Cím", "Link"]].sort_values("Dátum", ascending=False),
                     hide_index=True, use_container_width=True,
                     column_config={"Link": st.column_config.LinkColumn("Link", display_text="megnyit"),
                                    "Sentiment": st.column_config.NumberColumn(format="%+.2f")})
    else:
        st.write("Nem érkezett hír.")

with st.expander("Kalibráció és visszamérés"):
    if bt:
        st.markdown(f"**Visszamérés:** {bt['tickers']} NASDAQ-részvény (véletlen minta), {bt['period']}, {bt['cases']} kiinduló időpont, "
                    f"{bt['forecasts']} célár-előrejelzés ({', '.join(map(str, bt['horizons']))} napos horizont, "
                    f"célár a kiinduló ár {', '.join(f'{m:.0%}' for m in bt['targets'])}-a). Minden évet {bt['test_from'][:4]}-tól "
                    "csak az év eleje előtt már lezárult előrejelzésekből illesztett korrekcióval értékel.")
        kinds = bt["kinds"]
        st.dataframe(pd.DataFrame({kinds[k]: v for k, v in bt["schemes"].items()}).rename_axis("Korrekció illesztése").reset_index()
                     .style.format({kinds[k]: "{:.4f}" for k in kinds}).highlight_min(subset=list(kinds.values()), color="#d4edda"),
                     hide_index=True, use_container_width=True)
        st.caption("Brier-pontszám (kisebb a jobb); zölddel a legjobb, élesben ez fut: " +
                   ", ".join(f"{kinds[k]}: {v}" for k, v in bt["chosen"].items()))
        for k in kinds:
            s = bt["brier"][k]
            st.markdown(f"**{kinds[k].capitalize()}:** Brier {s['raw']:.4f} nyersen, {s['calibrated']:.4f} korrigálva, "
                        f"{s['climatology']:.4f} a mindig a múltbeli találati aránnyal való becslésnél "
                        f"(javulás ehhez képest: {s['skill_calibrated']:.0%}). Torzítás horizontonként (becsült − tényleges): " +
                        ", ".join(f"{h} nap {x['raw']:+.1%} → {x['calibrated']:+.1%}" for h, x in bt["bias_by_h"][k].items()))
        kind = r["kind"]
        st.markdown(f"Megbízhatóság ({kinds[kind]}, az élesben használt változat):")
        st.dataframe(pd.DataFrame(bt["reliability"][kind]["calibrated"]).rename(columns={
            "lo": "Esély-sáv alja", "hi": "teteje", "pred": "Becsült esély (átlag)", "actual": "Ténylegesen teljesült", "n": "Előrejelzések"})
            .style.format({"Esély-sáv alja": "{:.0%}", "teteje": "{:.0%}", "Becsült esély (átlag)": "{:.1%}", "Ténylegesen teljesült": "{:.1%}"}),
            hide_index=True, use_container_width=True)
        vt = bt.get("vol_test", {})
        if vt.get("n"):
            st.markdown(f"Volatilitás-előrejelzés ({vt['n']} azonos előrejelzésen, napon belüli elérés): Brier GARCH (záróárakból) "
                        f"{vt['garch']:.4f}, HAR (napi árfolyamsávból) {vt['har']:.4f} → élesben "
                        f"{'a HAR' if bt.get('use_har') else 'a GARCH'} adja a részvény saját volatilitását.")
        iv = bt.get("iv_test", {})
        if iv.get("n"):
            st.markdown(f"Saját implikált volatilitás hatása (5 részvény saját VIX-indexével, {iv['n']} előrejelzés): Brier "
                        f"{iv['touch_without']:.4f} a fenti legjobb forrással, {iv['touch_with']:.4f} az opciós volatilitással → élesben "
                        f"{'használja' if bt['use_stock_iv'] else 'nem használja'} az opciós volatilitást.")
        st.markdown("Korrekció (Platt, logit(p') = a + b·logit(p)): " + "; ".join(
            f"{kinds[k]}: a = {c['a']:+.3f}, b = {c['b']:.3f} ({c.get('scheme', '')})" for k, c in pc.items() if k in kinds))
        sk = W.get("stack", {}).get("kinds", {})
        NAMES = {"model": "a szimuláció önmagában", "group": "korrekció horizont × volatilitás csoportonként",
                 "blend": "keverék a részvény saját múltbeli elérési gyakoriságával", "stack": "gépi tanuló réteg"}
        if any("scores" in v for v in sk.values()):
            st.markdown("**Élesben használt végső esély** (2018-tól évről évre, csak korábbi adatokból tanulva, Brier-pontszám): " +
                        "; ".join(f"{kinds[k]}: **{NAMES[v['chosen']]}** (" +
                                  ", ".join(f"{NAMES[m]} {b:.4f}" for m, b in v["scores"].items()) + ")"
                                  for k, v in sk.items() if "scores" in v))
        if sk:
            st.markdown("Gépi tanuló második réteg (gradient boosting a piaci állapotjelzőkkel, évről évre visszamérve): " +
                        "; ".join(f"{kinds[k]}: Brier {v['brier_model']:.4f} → {v['brier_stack']:.4f}, találati arány "
                                  f"{v['acc_model']:.1%} → {v['acc_stack']:.1%} ({'élesben' if v['use'] else 'nem javít, kikapcsolva'})"
                                  for k, v in sk.items()))
        ac = W.get("accuracy", {})
        if ac:
            vds = W.get("verdict", {})
            for k, v in vds.items():
                st.markdown(f"**Határozott válasz – {kinds[k]}:** a küszöböket {v['select_until'][:4]} előtti évekből választotta, "
                            f"és {v['select_until'][:4]}-tól ellenőrizte: a kérdések {v['val_coverage']:.0%}-ára adott határozott "
                            f"választ, ezekben {v['val_correct'] or 0:.1%}-ban volt helyes ({v['val_n']} ellenőrző előrejelzés).")
                vn = VOL_NAMES.get(len(v["vol_cuts"]) + 1, VOL_NAMES[3])
                cells = pd.DataFrame([{"Horizont (nap)": int(key.split('|')[0]), "Volatilitás": vn[int(key.split('|')[1])],
                                       **({"Célár": G_NAMES[int(key.split('|')[2])]} if key.count("|") == 2 else {}),
                                       "ELÉRI, ha esély ≥": c["yes_from"], "NEM ÉRI EL, ha esély ≤": c["no_until"]}
                                      for key, c in v["cells"].items()])
                if v.get("alternatives"):
                    st.caption("Küszöbválasztás: " + "; ".join(f"{n}: a kérdések {x['val_coverage']:.0%}-ára válaszolt, "
                                                                 f"{(x['val_correct'] or 0):.1%} helyes" for n, x in v["alternatives"].items())
                               + (f" → élesben: garantált hibakorlát (δ = {v['delta']}, γ = {v['gamma']})" if v.get("method") == "SGR+ACI" else ""))
                if v.get("compared"):
                    st.caption("Csoportbeosztás: " + v["scheme"] + " (a későbbi években lefedettség / helyes arány: " +
                               "; ".join(f"{n}: {x['val_coverage']:.0%} / {(x['val_correct'] or 0):.1%}" for n, x in v["compared"].items()) + ")")
                st.dataframe(cells.style.format({"ELÉRI, ha esély ≥": lambda x: "—" if pd.isna(x) else f"{x:.0%}",
                                                 "NEM ÉRI EL, ha esély ≤": lambda x: "—" if pd.isna(x) else f"{x:.0%}"}),
                             hide_index=True, use_container_width=True)
                st.caption("Volatilitási csoportok határai (évesített, 63 napos): " + ", ".join(f"{x:.0%}" for x in v["vol_cuts"]) + ".")
            st.markdown("Találati arány (eléri / nem éri el a helyes oldal, 2018 óta): " + "; ".join(
                f"{kinds[k]}: összesen {v['overall']:.1%}, a magabiztos (≥80% vagy ≤20%) előrejelzéseknél "
                f"{v['confident_correct']:.1%} (az előrejelzések {v['confident_share']:.0%}-a)" for k, v in ac.items()))
            st.dataframe(pd.DataFrame(ac[r["kind"]]["bands"]).rename(columns={
                "lo": "Esély-sáv alja", "hi": "teteje", "share": "Előrejelzések aránya", "correct": "Helyes tipp", "n": "Előrejelzések"})
                .style.format({"Esély-sáv alja": "{:.0%}", "teteje": "{:.0%}", "Előrejelzések aránya": "{:.1%}", "Helyes tipp": "{:.1%}"}),
                hide_index=True, use_container_width=True)
        it = W.get("intraday")
        if it:
            st.markdown(f"Napon belüli modell ({it['stock_days']} részvény-nap OHLC-adatából): a napi variancia "
                        f"{it['overnight']:.0%}-a esik a nyitó résre, a napközbeni sáv Brown-híd varianciája {it['bridge']:.0%}.")
    else:
        st.write("A visszamérés még nem futott: `python backtest.py`.")
    if W.get("created"):
        st.markdown(f"**Jelzés-súlyok:** {W['universe']} részvény, {W['years']} év, {W['observations']} havi megfigyelés, "
                    f"célváltozó a következő {W['horizon_days']} nap S&P 500-hoz mért többlethozama. Kalibrálva: {W['created']}.")
        st.dataframe(pd.DataFrame({"Mutató": [FEATURES[f] for f in W["weights"]],
                                   "Becsült hatás (éves)": W["raw"].values(), "t-érték": W["t"].values(),
                                   "Használt súly (zsugorítva)": W["weights"].values()})
                     .style.format({"Becsült hatás (éves)": "{:+.2%}", "t-érték": "{:+.2f}", "Használt súly (zsugorítva)": "{:+.2%}"}),
                     hide_index=True, use_container_width=True)
        o = W["oos"]
        st.markdown(f"Mintán kívüli teszt ({o['test_from']}-tól, {o['test_months']} hónap): átlagos IC {o['ic_mean']:+.3f} "
                    f"(t = {o['ic_t']:.2f}), a hónapok {o['ic_hit']:.0%}-ában volt helyes az irány. "
                    "A súly |t| ≤ 1 esetén nulla, felette a t-értékkel arányosan zsugorodik (|t| = 2: 75%, |t| = 3: 89%).")
        st.markdown("Makroesemények mért többletszórása az S&P 500-on: " +
                    ", ".join(f"{k}: ±{v:.2%} ({W['macro_n'][k]} nap)" for k, v in W["macro"].items()))
        nw = W.get("news")
        if nw:
            st.markdown(f"Hírhangulat (FNSPID, {nw['period']}, {nw['tickers']} cég, {nw['n_obs']} minta): a következő "
                        f"{nw['horizon_days']} nap hatása {nw['move_raw']:+.2%} / egységnyi hangulat (t = {nw['move_t']:.2f}), "
                        f"használt: {nw['move']:+.2%}. Gyorsjelentés előtti hangulat → reakció iránya: {nw['earn_raw']:+.2f} szórás "
                        f"(t = {nw['earn_t']:.2f}, {nw['n_earn']} gyorsjelentés), használt: {nw['earn_tilt']:+.2f}.")
        vr = W.get("vrp")
        if vr:
            st.markdown("Volatilitási prémium (tényleges / implikált variancia): S&P 500 " +
                        ", ".join(f"{k} nap ×{v:.2f}" for k, v in vr["market"].items()) +
                        f"; egyedi részvények ×{vr['stock']:.2f} (" + ", ".join(f"{k} ×{v:.2f}" for k, v in vr["stock_by"].items()) + ").")
        if W.get("erp"):
            st.markdown(f"Piaci kockázati prémium: Damodaran implikált ERP, {W['erp_month']}: {W['erp']:.2%} "
                        "(élesben a legfrissebb havi értéket tölti le).")
    st.markdown("""Adatforrások (mind ingyenes): Yahoo Finance (árfolyamok, opciós láncok, VIX-görbe, részvény-VIX-indexek,
elemzői besorolás- és célármódosítások 2012 óta, EPS-meglepetések 2002 óta), FNSPID hír-adatbázis (Dong et al., 2024,
CC BY 4.0), Fed és BLS makronaptár, Damodaran (NYU Stern) implikált kockázati prémium, Wikipedia S&P 500-lista, nasdaqtrader.com NASDAQ-lista.
Ismert torzítás: a visszamérési minta a ma is jegyzett NASDAQ-részvényekből áll; a közben csődbe ment vagy
kivezetett cégek hiányoznak (túlélési torzítás), ezért a valóságban a célárak elérése valamivel ritkább lehet.""")


