"""Long jelöltek kockázata időrendi teszten (#70) -> reports/long_kockazat.md. Előtte: python research/downside_cases.py

Nem csak a találati arányt méri, hanem a veszteség nagyságát, a nettó várható értéket és a lekötött időt is. Minden tesztév
előrejelzése csak olyan ügyletekből tanul, amelyek a kalibráló évek előtt lezárultak; a bemenetek a döntés napjának zárásakor ismertek."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from risk.downside import daily_ranks, models, select
from sim import HERE
from validation.calibration import brier, platt
from validation.holdout import FROZEN
from validation.metrics import one_at_a_time
from validation.splits import HOLDOUT_START, episodes, non_overlapping, walk_forward

FIRST_YEAR, SEVERE, KEEP = 2017, -.40, .5
CONTROL = "fundamentális rangsor (kontroll)"


def outcomes(cases):
    """Net result with a delisting as a total loss, the severe-loss flag, and the sessions the money was tied up."""
    net = cases["net"].where(cases["raw"] != "delisted", -1.)
    return cases.assign(net=net, severe=net <= SEVERE, hit=cases["raw"] == "target")


def forecasts(d, first_year=FIRST_YEAR):
    """Scores for every test year: lower risk = preferred. p_* are calibrated on the two years before the test year."""
    x, w = daily_ranks(d), 1 / d.groupby("day")["ticker"].transform("size")
    known = d["known"].to_numpy(bool)
    out = pd.DataFrame(index=d.index, dtype=float)
    for year, train, cal, test in walk_forward(d["day"], d["deadline"], first_year):
        train, cal = train & known, cal & known & d["signal"].to_numpy(bool)
        test = test & d["signal"].to_numpy(bool)
        if not test.any():
            continue
        out.loc[test, CONTROL] = -x.loc[test, "rank"]
        for target, column in (("a célár esélye", "hit"), ("a súlyos veszteség esélye", "severe")):
            for name, m in models().items():
                m.fit(x[train], d.loc[train, column], sample_weight=w[train] / w[train].mean())
                raw = m.predict_proba(x[test])[:, 1]
                out.loc[test, f"{target}, {name}"] = raw if column == "severe" else -raw
                out.loc[test, f"p_{column}, {name}"] = platt(m.predict_proba(x[cal])[:, 1], d.loc[cal, column], w[cal])(raw)
                out.loc[test, f"base_{column}"] = np.average(d.loc[cal, column], weights=w[cal])
        for column, name, sign in (("net", "várható nettó hozam, lineáris", -1), ("sessions", "várható lekötött idő, lineáris", 1)):
            out.loc[test, name] = sign * Ridge(alpha=100.).fit(x[train], d.loc[train, column], sample_weight=w[train]).predict(x[test])
    return out


def measure(cases, score, keep=KEEP):
    """Each day the better half by score, then one trade per company at a time. Unknown outcomes are only counted."""
    k = cases[select(cases, score, keep)]
    k = k[non_overlapping(k)]
    return k[k["known"]], int((~k["known"]).sum())


def difference(a, b, column, reps=4000):
    """Mean of column in a minus b; 95% interval from resampling whole market episodes shared by the two."""
    z = pd.concat([a.assign(side=0), b.assign(side=1)])
    g = z.assign(e=episodes(z["day"]), v=z[column].astype(float)).pivot_table(index="e", columns="side", values="v", aggfunc=["sum", "count"]).fillna(0).to_numpy()
    f = lambda t: t[..., 0] / t[..., 2] - t[..., 1] / t[..., 3]
    t = g[np.random.default_rng(0).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    t = t[(t[:, 2] > 0) & (t[:, 3] > 0)]
    return float(f(g.sum(axis=0))), *np.quantile(f(t), [.025, .975])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = outcomes(pd.read_parquet(HERE / "data" / "downside_cases.parquet"))
    if (d["day"] >= HOLDOUT_START).any():
        raise ValueError("Holdout days must not be used")
    score = forecasts(d)
    tested = score[CONTROL].notna()
    methods = [c for c in score if not c.startswith(("p_", "base_"))]
    pct = lambda v, s="": "–" if pd.isna(v) else f"{100 * v:{s}.1f}%".replace(".", ",")
    num = lambda v: f"{v:,}".replace(",", " ")
    dif = lambda v, unit=100: "{} ({} – {})".format(*(f"{unit * x:+.1f}".replace(".", ",") for x in v))
    scopes = {"Széles kör": tested, "Nagy és erős cégek": tested & d["strong"], "A fagyasztott szabály köre": tested & d["strong"] & (d["ret3y"] <= 0)}

    L = ["# Long jelöltek kockázata időrendi teszten (#70)", "", "Készíti: `python research/downside_cases.py`, majd `python research/long_risk.py`. Definíciók: [docs/metrics.md](../docs/metrics.md).", "",
         f"Belépés a jelzés utáni nyitón, nettó +10% célár, 6 naptári hónap, 0,45% és legalább 7 USD díj oldalanként, {FROZEN.amount:.0f} USD. **Súlyos veszteség:** a lezárt ügylet nettó hozama legfeljebb {pct(SEVERE)}. A kivezetés −100%-nak számít.", "",
         f"Tesztévek: {d.loc[tested, 'day'].dt.year.min()}–{d.loc[tested, 'day'].dt.year.max()}, csak VIX-jeles napok. A tanító és a kalibráló ügyletek a következő blokk kezdete előtt lezárultak. A mérésben egy cég új ügylete csak az előző lezárása után számít.", "",
         "**Következtetés** (kézzel írt, a 2026-12-25-i futás alapján)",
         "",
         "1. **Egyik új sorrend sem jobb a fundamentális rangsornál.** A nettó várható értékben egyik körben sincs a hibahatáron túli javulás.",
         "2. **A célár esélyére vagy a gyors kilépésre rendezés többe kerül.** A széles körben 4–6 nappal rövidebb a lekötött idő, de 1,3–2,5 százalékponttal több a súlyos veszteség.",
         "3. **A becsült veszteségesély nem jelez előre.** A legkockázatosabbnak mondott ötödben a súlyos veszteség ritkább volt az átlagnál, és a Brier-érték rosszabb, mint ha mindenki a korábbi gyakoriságot kapná.",
         "4. **Az esés mélysége belépéskor nem látszik, utólag viszont döntő.** A nagy és erős cégek ügyleteinek 20%-a előbb 20%-ot esett. Ezek 72%-a így is elérte a célárat, a többi átlagosan 25%-ot vesztett.",
         "5. **A fagyasztott szabály marad.** A körében nem volt súlyos veszteség, de ezt a szűrőt ugyanezen a mintán választottuk, és a független NYSE-próbán 14 ügyletből 2 elbukott.",
         "",
         "Az egyszerre egy céget tartó táblában a lekötött idő szerinti sorrend 33 ügyletből 2, a kontroll 26-ból 4 sikertelent adott. Ez néhány ügylet különbsége a hat próbált módszer legjobbjánál, ezért nem bizonyíték.",
         "",
         "## Belépéskor ismert adatok: a napi jelöltek jobbik fele", "",
         "Minden módszer ugyanabból a napi listából, azonos lefedettséggel választ. A különbség a kontrollhoz képest értendő, a zárójelben a 95%-os tartomány teljes piaci epizódok újramintázásából.", ""]
    for title, mask in scopes.items():
        z = d[mask]
        n = measure(z, score.loc[mask, CONTROL], 1.)[0]
        L += [f"### {title}", "", f"{num(len(z))} jelölt, {z['ticker'].nunique()} cég, {z['day'].nunique()} nap, {len(set(episodes(z['day'])))} epizód, ismeretlen kimenet {int((~z['known']).sum())}. Átfedés nélkül {num(len(n))} ügylet: nettó átlag {pct(n['net'].mean(), '+')}, célár {pct(n['hit'].mean())}, súlyos veszteség {pct(n['severe'].mean())}.", "",
              "| Sorrend alapja | Ügylet | Célárat elérte | Súlyos veszteség | Különbség (százalékpont) | Nettó várható érték | Különbség (százalékpont) | Lekötött idő (tőzsdenap) | Különbség (nap) |", "|---|---|---|---|---|---|---|---|---|"]
        base = measure(z, score.loc[mask, CONTROL])[0]
        for m in methods:
            k = base if m == CONTROL else measure(z, score.loc[mask, m])[0]
            cells = ["–"] * 3 if m == CONTROL else [dif(difference(k, base, c), u) for c, u in (("severe", 100), ("net", 100), ("sessions", 1))]
            L.append(f"| {m} | {num(len(k))} | {pct(k['hit'].mean())} | {pct(k['severe'].mean())} | {cells[0]} | {pct(k['net'].mean(), '+')} | {cells[1]} | {k['sessions'].mean():.0f} | {cells[2]} |")
        L.append("")

    L += ["## Egyszerre egy cég", "", "A nap első helyezettje, amikor szabad a pénz.", "", "| Kör | Sorrend alapja | Ügylet | Célárat nem érte el | Súlyos veszteség | Nettó átlag | Legrosszabb | Lekötött idő átlaga |", "|---|---|---|---|---|---|---|---|"]
    for title, mask in list(scopes.items())[1:]:
        for m in methods:
            z = d[mask]
            t = one_at_a_time(z.assign(rank=-score.loc[mask, m], failed=~z["hit"]))
            t = t[t["known"]]
            L.append(f"| {title} | {m} | {len(t)} | {int(t['failed'].sum())} | {int(t['severe'].sum())} | {pct(t['net'].mean(), '+')} | {pct(t['net'].min(), '+')} | {t['sessions'].mean():.0f} |")

    L += ["", "## Kalibráció", "", "Az esélyek a tesztév előtti két év lezárt ügyletein kalibráltak. Az alap mindenkire ugyanezt a korábbi gyakoriságot mondja. Kisebb Brier-érték jobb.", "",
          "| Kör | Kérdés | Modell | Ügylet | Becslés átlaga | Tény | Brier | Brier, alap | Legmagasabb ötöd: becslés / tény |", "|---|---|---|---|---|---|---|---|---|"]
    for title, mask in scopes.items():
        z = d[mask & d["known"]]
        z = z[non_overlapping(z)]
        for column, question in (("hit", "eléri a célárat"), ("severe", "súlyos veszteség")):
            for name in models():
                p, y = score.loc[z.index, f"p_{column}, {name}"], z[column]
                top = p.rank(method="first", pct=True) > .8
                L.append(f"| {title} | {question} | {name} | {num(len(z))} | {pct(p.mean())} | {pct(y.mean())} | {brier(p, y):.4f} | {brier(score.loc[z.index, f'base_{column}'], y):.4f} | {pct(p[top].mean())} / {pct(y[top].mean())} |".replace("0.", "0,"))

    L += ["", "## Csak utólag ismert események", "", "Ezek a belépéskor nem láthatók, ezért kiválasztásra nem használhatók. Azt írják le, hogyan zárulnak az ügyletek.", "",
          "| Kör | Lefolyás | Ügylet | Arány | Nettó átlag | Medián lekötött idő | Végül elérte a célárat |", "|---|---|---|---|---|---|---|"]
    for title, mask in scopes.items():
        z = d[mask & d["known"]]
        z = z[non_overlapping(z)]
        fell = z["first20"] == "loss_first"
        for name, m in (("célár 20%-os esés nélkül", z["hit"] & ~fell), ("előbb 20%-os esés", fell), ("– ebből végül célár", fell & z["hit"]), ("– ebből lejárt vagy kivezették", fell & ~z["hit"]), ("lejárt 20%-os esés nélkül", ~z["hit"] & ~fell)):
            q = z[m]
            L.append(f"| {title} | {name} | {num(len(q))} | {pct(len(q) / len(z))} | {pct(q['net'].mean(), '+')} | {'–' if q.empty else f'{q.sessions.median():.0f}'} | {pct(q['hit'].mean())} |")
    L += ["", "## Korlátok", "",
          "- **#31:** nincs teljes, történelmi részvénylista. A minta ma is jegyzett NASDAQ-cégekből áll, a kivezetett és csődbe ment papírok hiányoznak, ezért a súlyos veszteség aránya valószínűleg alulbecsült.",
          "- A 3 éves árszűrőt a 2013–2026-os minta átnézése után választottuk. A fagyasztott szabály köre ezért nem független próba.",
          f"- A #44 mintájához (2027-től) és a {HOLDOUT_START:%Y-%m-%d} utáni döntésekhez a mérés nem nyúl.",
          "- Hat módszert vetettünk össze három körben. Ennyi próbából egy-egy kedvező sor véletlenül is előfordul.", ""]
    out = HERE / "reports" / "long_kockazat.md"
    out.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
