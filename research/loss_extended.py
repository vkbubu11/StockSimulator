"""A célár előtti −20%-os esés modellje csődkockázati jelekkel bővítve (#36) -> reports/veszteseg_bovitett.md. Előtte: python research/downside_cases.py
A #7 eseteit és időrendi tanítását használja; a bővítés a #32 jelei: negatív saját tőke és a készpénz-kifutás, a SEC-beadás utáni naptól."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
from downside_report import kept_difference, out_of_sample
from risk.distress import distress_inputs, simple_rule
from risk.downside import FEATURES, attach_filed, daily_ranks, select
from sim import HERE
from validation.metrics import rate_difference

D, EXTRA, COVER = HERE / "data", ["neg_equity", "runway"], (.75, .5)


def with_distress(d, panel):
    """A #32 jelei minden esethez, ugyanazzal a 40 napos, beadás utáni hozzárendeléssel, mint a #7 bemenetei."""
    parts = []
    for ticker, g in d.groupby("ticker"):
        p = panel[panel["ticker"] == ticker]
        x = attach_filed(g[["day"]].assign(i=g.index), p, columns=("equity", "cash", "cfo_t")).set_index("i") if len(p) else g[[]].assign(equity=np.nan, cash=np.nan, cfo_t=np.nan)
        parts.append(distress_inputs(x["equity"], x["cash"], x["cfo_t"]).set_index(x.index))
    return d.join(pd.concat(parts))


def swaps(d, old, new):
    """Az új modell a régihez képest: kiszűrt veszteség = a régi megtartotta, az új nem, és −20%-ot esett; elvesztett nyertes = ugyanez olyan esetre,
    amely 20%-os esés nélkül érte el a célt. Ismeretlen és eldönthetetlen kimenet egyikbe sem számít."""
    k = d["known"] & ~d["ambiguous"]
    win = k & ~d["failed"] & ~d["loss"]
    return {"filtered_losses": int((old & ~new & k & d["loss"]).sum()), "lost_winners": int((old & ~new & win).sum()),
            "added_losses": int((~old & new & k & d["loss"]).sum()), "regained_winners": int((~old & new & win).sum())}


def extended_ranks(d, base):
    return base.join((d.groupby("day")[EXTRA].rank(pct=True) - .5).fillna(0.).astype("float32"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_parquet(D / "downside_cases.parquet")
    # every candidate of the day stays (as in #7); unknown outcomes are only left out of training and judging
    d = with_distress(d, pd.read_parquet(D / "fund_panel.parquet"))
    base = daily_ranks(d)
    wide = extended_ranks(d, base)
    names = {"logisztikus regresszió": "régi", "döntési fák (GBM)": "régi fák"}
    old, _ = out_of_sample(d, base, names)
    new, coef = out_of_sample(d, wide, {"logisztikus regresszió": "bővített", "döntési fák (GBM)": "bővített fák"})
    test = old["régi"].notna()
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    pts = lambda v: f"{100 * v:+.1f}".replace(".", ",")
    L = ["# Nagy esés a célár előtt: a modell bővítése csődkockázati jelekkel", "", "Készíti: `python research/downside_cases.py`, majd `python research/loss_extended.py`. Esemény: a vételártól legalább 20%-os esés a nettó +10%-os célár vagy a 6 hónapos határidő előtt; "
         "az azonos napi kettős érintés (`ambiguous`) sem tanítópélda, sem kimenet. Az árfolyamrés kezelése a #8 `observe` / #5 `evaluate_trade` szerint. Tesztévek 2017–2026, a #4 időrendi felosztásával.", "",
         f"**A bővítés:** negatív saját tőke és a készpénz-kifutás negyedévekben (#32), a SEC-beadás utáni naptól. A nagy és erős cégek {pct(d.loc[d['strong'] & d['signal'], EXTRA[0]].notna().mean())}-ánál ismert.", ""]
    for title, m in (("Széles kör, jeles napok", d["signal"]), ("Nagy és erős cégek, jeles napok", d["signal"] & d["strong"]), ("Nagy és erős cégek, jeles napok, 2021–2026", d["signal"] & d["strong"] & (d["day"] >= "2021"))):
        z = d[m & test]
        L += [f"## {title}", "", f"{len(z):,} jelölt, ebből −20% előbb: {pct(z.loc[z['known'] & ~z['ambiguous'], 'loss'].mean())}.".replace(",", " ", 1), "",
              "| Modell | Lefedettség | Veszteség a megtartottak közt | Kiszűrt veszteség / elvesztett nyertes a régihez képest | Különbség a régihez (95%) |", "|---|---|---|---|---|"]
        for c in COVER:
            o = select(z, old.loc[z.index, "régi"], c)
            for name, risk in (("régi (#7, logisztikus)", old.loc[z.index, "régi"]), ("bővített, logisztikus", new.loc[z.index, "bővített"]), ("bővített, döntési fák", new.loc[z.index, "bővített fák"])):
                k = select(z, risk, c)
                kk = k & z["known"] & ~z["ambiguous"]
                s = swaps(z, o, k)
                diff = "–" if name.startswith("régi") else "{} ({} – {})".format(*map(pts, (lambda v: (v[0], *v[1]))(kept_difference(z.assign(known=z["known"] & ~z["ambiguous"]), k, o))))
                L.append(f"| {name} | {pct(c)} | {pct(z.loc[kk, 'loss'].mean())} | " + ("–" if name.startswith("régi") else f"{s['filtered_losses'] - s['added_losses']:+d} / {s['lost_winners'] - s['regained_winners']:+d}") + f" | {diff} |")
        rule = simple_rule(z) == 1
        known = z["known"] & ~z["ambiguous"]
        L += ["", "**Csak a #32 egyszerű szabálya** (különbség a többi jelölthöz, epizódonkénti 95%-os határral):", "", "| Ág | Jelölt | −20% előbb | Különbség | Nem érte el a célt | Különbség |", "|---|---|---|---|---|---|"]
        kz = z[known]
        for name, flag in (("negatív tőke vagy < 2 negyedévnyi készpénz", rule[known]), ("csak negatív saját tőke", (kz["neg_equity"] == 1)), ("csak < 2 negyedévnyi készpénz", (kz["runway"] < 2))):
            if not flag.any() or flag.all():
                continue
            cells = []
            for col in ("loss", "failed"):
                v, (lo, hi) = rate_difference(kz.assign(failed=kz[col]), flag)
                cells += [pct(kz.loc[flag, col].mean()), f"{pts(v)} ({pts(lo)} – {pts(hi)})"]
            L.append(f"| {name} | {int(flag.sum())} | " + " | ".join(cells) + " |")
        L.append("")
    w = coef.mean()
    L += ["**Következtetés** (kézzel írt, a 2026-12-18-i futás alapján)", "",
          "1. **A csődkockázati jelek a modellt nem javítják bizonyíthatóan.** Azonos lefedettségnél a megtartottak vesztesége ±1 ponton belül marad, a hibahatárok átlógnak a nullán; a fák a széles körben inkább rontanak.",
          "2. **A nagy és erős cégeknél a szabály csak negatív saját tőkét talál** (jellemzően részvény-visszavásárlás miatt, kevés készpénzű jelölt ott nincs). Ezeknél gyakoribb az átmeneti −20%-os esés (21,0% a 12,6% helyett; 2021–2026-ban 57 esetből 52,6%), de a hibahatár nagyon széles, és a végleges kudarc 2017–2026-ban nem gyakoribb (3,8%); 2021–2026-ban 19,3%, de ott is átlóg a hibahatár a nullán. Csődjelnek ez nem tekinthető.",
          "3. **Mindez ugyanezen adatok átnézése után derült ki.** Kizáró szabály csak akkor lehet belőle, ha a #42-ben előre rögzítve, időrendben is megáll, és a #44 érintetlen mintáján is.", "",
          "**A bővített logisztikus modell új súlyai** (napi rangsor; pozitív = kockázatosabb): " + ", ".join(f"{k} {w[k]:+.2f}".replace(".", ",") for k in EXTRA) + ".", "",
          "A „kiszűrt veszteség / elvesztett nyertes” nettó szám: a régi modellhez képest ennyivel kevesebb nagy esés és ennyivel kevesebb, esés nélkül célba ért eset maradt a megtartottak között, azonos lefedettségnél."]
    out = HERE / "reports" / "veszteseg_bovitett.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
