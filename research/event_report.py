"""Céges események és hírek hatása a célár elérésére és a nagy esésre (#40) -> reports/esemenyek.md
Előtte: a #33 tanítómintája és python research/event_data.py. A hírek: data/news_daily.csv (FNSPID, CC BY 4.0, 2018–2023, szűk cégkör)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import pandas as pd
from data_pipeline.training import splits
from model_compare import pool
from risk.events import EVENTS, INPUTS, features
from risk.models import build, design
from sim import HERE
from validation.splits import episodes

D, FIRST_YEAR = HERE / "data", 2016


def compare(d, X, E, label, kind):
    """Brier a teszteseteken: alapbemenetek, majd ugyanaz az eseményekkel; évente csak a korábban lezárult esetekből tanulva."""
    y = d[label]
    p = pd.DataFrame(np.nan, d.index, ["alap", "eseményekkel"])
    for _, train, _, test in splits(d, FIRST_YEAR):
        train, test = train & y.notna().to_numpy(), test & y.notna().to_numpy()
        if not test.any() or y[train].nunique() < 2:
            continue
        for name, x in (("alap", X), ("eseményekkel", X.join(E))):
            m = build(kind).fit(x[train], y[train].astype(int))
            p.loc[test, name] = m.predict_proba(x[test])[:, 1]
    t = p.dropna().index
    err = (p.loc[t] - y[t].astype(float).to_numpy()[:, None]) ** 2
    g = err.assign(e=episodes(d.loc[t, "day"]), dd=err["eseményekkel"] - err["alap"], n=1.).groupby("e")[["dd", "n"]].sum().to_numpy()
    b = g[np.random.default_rng(0).integers(0, len(g), (4000, len(g)))].sum(axis=1)
    return len(t), err.mean(), (g[:, 0].sum() / g[:, 1].sum(), *np.quantile(b[:, 0] / b[:, 1], [.025, .975]))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pool(D / "training-v1")
    sessions = pd.read_parquet(D / "macro.parquet")["^GSPC"].dropna().index
    d = d[d["day"].isin(sessions)]
    filings, news = pd.read_parquet(D / "sec_events.parquet"), pd.read_csv(D / "news_daily.csv")
    E = features(d, filings, news, sessions).astype(float)
    M = E.fillna({"days_since_earnings": 999., "sentiment_5": 0.}).fillna(0.)  # model input: no report known / no news is a value of its own
    d["target"], d["loss20"] = (d["status"] == "target").where(d["known"]), d["loss20"].astype("Float64").astype(float)
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    num = lambda v, k=4: f"{v:+.{k}f}".replace(".", ",")
    late = d["day"] >= pd.Timestamp(FIRST_YEAR, 1, 1)
    have = d["ticker"].isin(set(filings["ticker"]))
    L = ["# Céges események és hírek hatása", "", "Készíti: `python research/event_data.py`, majd `python research/event_report.py`. Esetek: a #33 mintájának jeles napi, volatilis, likvid jelöltjei.", "",
         "**Időbélyeg:** a SEC befogadási ideje; 16:00 (New York) után vagy tőzsdeszünnapon beadott bejelentés csak a következő tőzsdenap zárásától számít. A módosítás (…/A) nem írja át az eredeti eseményt, ugyanaz a beadás egyszer számít. "
         "A hír napja ismert, az órája nem, ezért a következő tőzsdenaptól számít.", "", "## Lefedettség", "",
         "- **A ticker → CIK megfeleltetés a SEC mai listájából jön.** Ha egy tickert korábban más cég használt, a régi döntésekhez az új cég beadásai kerülhetnek; ezt ingyenes forrásból nem tudjuk teljesen kizárni (#31).",
         f"- SEC-beadás a jelölt cégre: {pct(have[late].mean())} (2016 óta), {pct(have.mean())} (mindig). A 8-K tételszámai 2004 augusztusa óta léteznek.",
         f"- Hír az előző 5 napban: a jelöltek {int((E['news_5'] > 0).sum())} esetében. Az ingyenes hírminta (FNSPID, 2018–2023) {news['ticker'].nunique()} céget fed le, ezek közül {len(set(news['ticker']) & set(d['ticker']))} volt valaha jelölt; a hírek hatása ezért ezen a cégkörön nem mérhető.", "",
         "## Egy-egy esemény mellett (2016 óta, ismert kimenetű jelöltek)", "", "| Esemény | Jelölt | Elérte a célt | −20% előbb |", "|---|---|---|---|"]
    k = d[late & d["known"]]
    names = {"earnings_recent": "gyorsjelentés az előző 5 napban", "filings_21": "8-K az előző 21 napban", "offering_63": "részvénykibocsátási dokumentum (424B, S-1, S-3), 63 nap",
             "officer_change_63": "vezetőváltás (5.02), 63 nap", "delisting_notice_126": "kivezetési figyelmeztetés (3.01), 126 nap", "non_reliance_252": "visszavont beszámoló (4.02), 252 nap",
             "earnings_ahead": "gyorsjelentés várható kb. egy hónapon belül"}
    for col, name in names.items():
        on = E.loc[k.index, col] > 0
        for flag, label in ((on, name), (~on, "  nélküle")):
            z = k[flag]
            L.append(f"| {label} | " + f"{len(z):,}".replace(",", " ") + f" | {pct(z['target'].mean()) if len(z) else '–'} | {pct(z['loss20'].mean()) if len(z) else '–'} |")
    L += ["", "Ezek egymással összefüggő esetek; a különbség önmagában nem okhatás.", "", "## Javít-e a modellen?", "",
          f"Ugyanaz a #34 modell (bemenetek: {', '.join(design(d.head(1)).columns)}), egyszer az eseményekkel kiegészítve. Tesztévek {FIRST_YEAR}–2026, évente csak a korábban lezárult esetekből tanulva. Negatív különbség: az események javítanak.", "",
          "| Kérdés | Modell | Teszteset | Brier, alap | Brier, eseményekkel | Különbség (95%, epizódonként) |", "|---|---|---|---|---|---|"]
    X = design(d)
    for label, q in (("target", "célár 6 hónapon belül"), ("loss20", "−20% a célár előtt")):
        for kind, kn in (("logistic", "logisztikus"), ("trees", "döntési fák")):
            n, b, (v, lo, hi) = compare(d, X, M, label, kind)
            L.append(f"| {q} | {kn} | {n:,} | ".replace(",", " ") + f"{b['alap']:.4f} | {b['eseményekkel']:.4f} | ".replace(".", ",") + f"{num(v)} ({num(lo)} – {num(hi)}) |")
    L += ["", "**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)", "",
          "1. **Az események nem javítják a modellt:** a Brier-különbségek a negyedik tizedesjegyben vannak, és a hibahatárok átlógnak a nullán (a célár-modellnél inkább rontanak).",
          "2. **Két esemény mellett rosszabb a kimenet:** a visszavont beszámoló (4.02) után 84,6% a célárelérés és 34,8% a −20% előbb, a friss részvénykibocsátási dokumentum mellett 88,4% és 29,3%; a többi jelöltnél kb. 90% és 25%. Ezek ritkák és összefüggő esetek; a #42-ben előre rögzített kizárási jelöltként érdemes vizsgálni őket, bizonyítéknak nem elegendők.",
          "3. **Hírekből ingyenes forrással ez a kérdés nem vizsgálható:** a jogszerűen használható minta nem fedi le a jelölt cégeket.", ""]
    out = HERE / "reports" / "esemenyek.md"
    out.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
