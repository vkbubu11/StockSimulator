"""Csődkockázat a beadott pénzügyi számokból -> reports/csodkockazat.md. Előtte: python research/distress_data.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from risk.distress import RATIOS, caught, panel, simple_rule
from sim import HERE
from validation.splits import walk_forward

D, FIRST_YEAR = HERE / "data", 2014


def model_risk(p):
    """Logisztikus regresszió évente, kizárólag a tesztév előtt lezárult, ismert kimenetű sorokból."""
    raw, risk = p[list(RATIOS)], pd.Series(np.nan, p.index)
    for _, train, cal, test in walk_forward(p["day"], p["day"] + pd.Timedelta(days=365), FIRST_YEAR):
        fit = (train | cal) & p["known"].to_numpy()
        low, high, mid = raw[fit].quantile(.01), raw[fit].quantile(.99), raw[fit].median()  # earlier rows only
        x = raw.clip(low, high, axis=1).fillna(mid)
        if p.loc[fit, "event"].nunique() < 2:
            continue
        m = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=1000, class_weight="balanced")).fit(x[fit], p.loc[fit, "event"])
        risk[test] = m.predict_proba(x[test])[:, 1]
    return risk


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    facts, events = pd.read_parquet(D / "distress_facts.parquet"), pd.read_parquet(D / "bankruptcy_events.parquet")
    end = min(facts["filed"].max(), events["filed"].max())
    p = panel(facts, events, end)
    p = p[p["mature"] & (p["day"] >= "2010-01-01")].reset_index(drop=True)
    p["risk"], p["rule"] = model_risk(p), simple_rule(p)
    t = p[p["risk"].notna()]
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    num = lambda v: f"{v:,}".replace(",", " ")
    L = ["# Csődkockázat a beadott pénzügyi számokból", "", "Készíti: `python research/distress_data.py`, majd `python research/distress_report.py`. Forrás: SEC companyfacts (minden XBRL-beadó, a megszűntek is) és 8-K bejelentések 1.03-as tétellel.", "",
         f"**Esemény:** 1.03-as 8-K a döntés utáni napoktól hat naptári hónapon belül. **Ismeretlen:** nincs ilyen bejelentés, de a cég a következő évben semmilyen számot nem adott be. Döntés: a negyedéves számok első beadása utáni nap. Tesztévek {FIRST_YEAR}–, évente csak korábban lezárult sorokból tanulva.", "",
         f"{num(len(p))} döntés, {num(p['cik'].nunique())} cég; csődbejelentés a 6 hónapban: {int(p['event'].sum())}, ismeretlen kimenet: {num(int((~p['known']).sum()))} ({pct((~p['known']).mean())}).", "",
         "**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)", "",
         "1. **Hat hónapos csőd ritka:** a legalább 2 milliárd dolláros eszközű cégeknél a döntések kb. 0,2%-át követte csődbejelentés.",
         "2. **Pénzügyi számokból csak zajosan jelezhető előre.** Az egyszerű szabály (negatív saját tőke vagy két negyedévnél rövidebb készpénz-kifutás) a csődök kb. felét előre jelzi, de a riasztások 98%-a téves. A logisztikus regresszió ugyanennyi riasztással nem jobb; a legkockázatosabb 1% a nagy cégeknél a csődök ötödét fogja meg, 96%-os téves riasztással.",
         "3. **A programnak ezért nem önálló kizáró szabály, hanem kiegészítő jelző lehet** a #36 veszteségmodelljében; ott kell mérni, hogy a −20%-os esések közül mennyit szűr ki, és hány nyertest veszít.",
         "4. **Korlátok:** az 1.03-as 8-K-t leányvállalatok és alapok is beadják; csak XBRL-beadók szerepelnek (kb. 2009 óta); a csendben megszűnt cégek (2,4%) ismeretlenek, ezek egy része nem jelentett csődöt is takarhat.", ""]
    for title, m in (("Minden cég", pd.Series(True, t.index)), ("Legalább 500 millió USD eszköz", t["log_assets"] >= np.log(5e8)), ("Legalább 2 milliárd USD eszköz", t["log_assets"] >= np.log(2e9))):
        z = t[m]
        rule = caught(z, z["rule"] == 1)
        top = z["risk"] >= z["risk"].quantile(1 - rule["alarms"] / max(z["known"].sum(), 1)) if rule["alarms"] else pd.Series(False, z.index)
        L += [f"## {title}", "", f"{num(len(z))} döntés, {int(z['event'].sum())} csődbejelentés ({pct(z.loc[z['known'], 'event'].mean())} az ismert kimenetűek között).", "", "| Módszer | Riasztás | Felismert csőd | Téves riasztás |", "|---|---|---|---|"]
        for name, alarm in (("egyszerű szabály: negatív tőke vagy < 2 negyedévnyi készpénz", z["rule"] == 1), ("logisztikus regresszió, ugyanannyi riasztással", top),
                            ("logisztikus regresszió, a legkockázatosabb 1%", z["risk"] >= z["risk"].quantile(.99))):
            c = caught(z, alarm)
            L.append(f"| {name} | {num(c['alarms'])} | {pct(c['caught'])} ({int(round(c['caught'] * c['events']))} / {c['events']}) | {pct(c['false_alarm'])} |")
        L.append("")
    out = HERE / "reports" / "csodkockazat.md"
    out.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
