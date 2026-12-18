"""Előre jelezhető-e a −20%-os esés a célár előtt? -> reports/lefele_kockazat.md. Előtte: python research/downside_cases.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from risk.downside import FEATURES, FILED, PRICE, at_coverage, daily_ranks, models
from sim import HERE
from validation.metrics import rate_difference
from validation.splits import episodes, walk_forward

FIRST_YEAR, COVER = 2017, (.75, .5, .25)


def out_of_sample(d, X, names=None):
    """Kockázat minden tesztévre, a napi teljes jelöltlistán, kizárólag a tanító blokkból (a kalibráló blokk érintetlen marad a #9-nek)."""
    risk = pd.DataFrame({"fundamentális rangsor": -X["rank"], "volatilitás": X["vol63"], "3 éves árváltozás": X["ret3y"]}).astype(float)
    weight = 1 / d.groupby("day")["ticker"].transform("size")
    coef = []
    for year, train, _, test in walk_forward(d["day"], d["deadline"], FIRST_YEAR):
        train = train & (d["known"] & ~d["ambiguous"]).to_numpy()  # unknown and undecidable outcomes are not training examples
        for name, m in models().items():
            name = names.get(name, name) if names else name
            m.fit(X[train], d["loss"][train], sample_weight=weight[train] / weight[train].mean())
            risk.loc[test, name] = m.predict_proba(X[test])[:, 1]
            if hasattr(m, "coef_"):
                coef.append(pd.Series(m.coef_[0], X.columns, name=year))
    return risk, pd.DataFrame(coef)


def kept_difference(d, a, b, reps=4000):
    """A megtartottak veszteségaránya: a mínusz b, epizódonkénti bootstrap."""
    d, a, b = (v[d["known"]] for v in (d, a, b))
    g = pd.DataFrame({"e": episodes(d["day"]), "al": a & d["loss"], "an": a, "bl": b & d["loss"], "bn": b}).groupby("e").sum().to_numpy(float)
    t = g[np.random.default_rng(0).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    s = g.sum(axis=0)
    return s[0] / s[1] - s[2] / s[3], np.quantile(t[:, 0] / t[:, 1] - t[:, 2] / t[:, 3], [.025, .975])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_parquet(HERE / "data" / "downside_cases.parquet")
    risk, coef = out_of_sample(d, daily_ranks(d))
    test = risk["logisztikus regresszió"].notna()
    risk.assign(day=d["day"], ticker=d["ticker"])[test].to_parquet(HERE / "data" / "downside_risk.parquet")
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    pts = lambda v: f"{100 * v:+.1f}".replace(".", ",")
    num = lambda v: f"{v:,}".replace(",", " ")
    span = lambda v: pct(v[0]) if pct(v[0]) == pct(v[1]) else f"{pct(v[0])}–{pct(v[1])}"
    L = ["# Előre jelezhető-e a nagy esés a célár előtt?", "", "Készíti: `python research/downside_cases.py`, majd `python research/downside_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md).", "",
         f"**Veszteség:** a papír előbb esik 20%-ot a vételár alá, mint hogy elérné a nettó +10%-ot (6 naptári hónap). Tesztévek: {FIRST_YEAR}–2026; minden év előrejelzése csak a legalább két évvel korábban lezárult esetekből tanul.", ""]
    L += ["**Következtetés** (kézzel írt, a 2026-12-17-i futás alapján)", "",
          "1. A −20%-os esést egyik modell sem jelzi jobban a meglévő fundamentális rangsornál: a különbségek hibahatára mindenhol átlóg a nullán, vagy rosszabb a modell. Modellt ezért nem építünk be.",
          "2. A „nagy és erős” kör szűrése valódi védelem: kevesebb a −20%-os esés és a végleges kudarc is.",
          "3. A 3 éves szűrő a végleges kudarcot csökkenti, a széles körben is; a közbenső −20%-os esést nem. Aki használja, annak a nagy átmeneti eséssel számolnia kell.", ""]
    for title, m in (("Széles kör, jeles napok (volatilitás ≥ 50%, cégérték ≥ 300M USD)", d["signal"]), ("Nagy és erős cégek, jeles napok (a program köre)", d["signal"] & d["strong"]),
                     ("Széles kör, jeles napok, 2021–2026", d["signal"] & (d["day"] >= "2021")), ("Nagy és erős cégek, jeles napok, 2021–2026", d["signal"] & d["strong"] & (d["day"] >= "2021"))):
        z, r = d[m & test], risk[m & test]
        o = z[z["known"]]
        base = at_coverage(z, r["fundamentális rangsor"], .5)["kept"]
        L += [f"## {title}", "", f"{num(len(z))} jelölt, ebből {num(len(o))} ismert kimenetű; {o['ticker'].nunique()} cég, {o['day'].nunique()} nap, {len(set(episodes(o['day'])))} epizód. Veszteség: {span((o['loss'].mean(), (o['loss'] | o['ambiguous']).mean()))} ({int(o['ambiguous'].sum())} eldönthetetlen, azonos napi eset: nem veszteségként, illetve veszteségként), nem érte el a célt: {pct(o['failed'].mean())}.", "",
              "| Módszer | PR-AUC | Tényleges lefedettség (50%-os cél) | Veszteség a megtartottak közt 75 / 50 / 25%-nál | Kihagyott nagy bukás (50%) | Téves riasztás (50%) | Nem érte el a célt (50%) | Különbség a fundamentális rangsorhoz, 50% (95%) |", "|---|---|---|---|---|---|---|---|"]
        for name in risk:
            q = {c: at_coverage(z, r[name], c) for c in COVER}
            diff = "–" if name == "fundamentális rangsor" else "{} ({} – {})".format(*map(pts, (lambda v: (v[0], *v[1]))(kept_difference(z, q[.5]["kept"], base))))
            L.append(f"| {name} | {average_precision_score(o['loss'][~o['ambiguous']], r.loc[o.index[~o['ambiguous']], name]):.3f} | ".replace(".", ",") + pct(q[.5]["coverage"]) + " | " + " / ".join(span(q[c]["loss_kept"]) for c in COVER)
                     + f" | {pct(q[.5]['missed'])} | {pct(q[.5]['false_alarm'])} | {pct(q[.5]['failed_kept'])} | {diff} |")
        L.append("")
    L += ["## Egyszerű cégszűrők, jeles napok, 2013–2026", "", "| Szűrő | Eset | Cég | −20% a célár előtt | Különbség a kimaradókhoz (95%) | Nem érte el a célt | Különbség (95%) |", "|---|---|---|---|---|---|---|"]
    sig = d[d["signal"] & d["known"]]
    for name, z, m in (("nagy és erős (a széles körön belül)", sig, sig["strong"]), ("3 éve nem volt olcsóbb (a széles körön belül)", sig, sig["ret3y"] <= 0),
                       ("3 éve nem volt olcsóbb (a nagy és erős cégeken belül)", sig[sig["strong"]], sig.loc[sig["strong"], "ret3y"] <= 0)):
        cells = []
        for c in ("loss", "failed"):
            v, (lo, hi) = rate_difference(z.assign(failed=z[c]), m)
            cells += [pct(z.loc[m, c].mean()), f"{pts(v)} ({pts(lo)} – {pts(hi)})"]
        L.append(f"| {name} | {num(int(m.sum()))} | {z.loc[m, 'ticker'].nunique()} | " + " | ".join(cells) + " |")
    L += ["", "PR-AUC: véletlen sorrendnél a veszteség alaparányával egyenlő. A „megtartott” arány naponta értendő, naponta legalább egy cég marad; a rangsor és a kiválasztás a nap teljes jelöltlistáján készül, a később ismeretlennek bizonyult esetek csak az értékelésből maradnak ki.", "", "## Mi számít a modellben?", "",
          "A logisztikus regresszió átlagos súlyai (napi rangsorok; pozitív = kockázatosabb), és hogy hány tesztévben volt azonos az előjel.", "", "| Bemenet | Mikortól ismert | Súly | Azonos előjel |", "|---|---|---|---|"]
    names = {**PRICE, **FILED}
    for k in coef.mean().abs().sort_values(ascending=False).index:
        same = int((np.sign(coef[k]) == np.sign(coef[k].mean())).sum())
        L.append(f"| {names[k]} | {'a döntés napjának zárása' if k in PRICE else 'a SEC-beadás utáni nap'} | " + f"{coef[k].mean():+.2f}".replace(".", ",") + f" | {same} / {len(coef)} |")
    out = HERE / "reports" / "lefele_kockazat.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
