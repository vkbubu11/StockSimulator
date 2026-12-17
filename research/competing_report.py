"""Célár vagy −20% előbb: versengő kimenetek, és összevetés a program szimulációjával -> reports/versengo_kimenetek.md
Előtte: python research/downside_cases.py. A szimuláció 3000 véletlen eseten fut, kb. 10 perc."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from risk.competing import AMBIGUOUS, LOSS, NONE, TARGET, cumulative_incidence, first_passage
from sim import HERE, MKT_TENORS, final_prob, load_weights
from strategy.config import StrategyConfig
from strategy.execution import target_multiple
from validation.splits import episodes, walk_forward

D, H, SAMPLE, MIN_COHORT = HERE / "data", 129, 1500, 200  # six calendar months are at most 129 sessions


def simulate(task):
    """A döntés napjáig ismert árakból: P(célár előbb), P(−20% előbb), P(célár valaha), és az utóbbi a program végső kalibrációjával."""
    from scan import simulate_ticker
    ticker, frame, W, rv = task
    try:
        found = simulate_ticker((ticker, frame, W))
        if found is None:
            return [np.nan] * 4
        price, _, sim = found
        cfg = StrategyConfig()
        ev, _, hit = first_passage(sim["high"], sim["low"], price * target_multiple(cfg) * (1 + cfg.fill_tolerance), price * .8)
        raw, spec = float((hit > 0).mean()), W.get("final_prob", {}).get("touch")
        return [float((ev == TARGET).mean() + (ev == AMBIGUOUS).mean() / 2), float((ev == LOSS).mean() + (ev == AMBIGUOUS).mean() / 2), raw,
                float(final_prob(raw, None, 126, rv, spec)) if spec else raw]
    except Exception:
        return [np.nan] * 4


def curves(z):
    t = np.where(z["complete"] & (z["event"] == NONE), H, z["event_time"])
    first = cumulative_incidence(t, z["event"], H)
    raw = cumulative_incidence(np.where(z["target_time"] > 0, z["target_time"], np.where(z["complete"], H, z["observed"])), np.where(z["target_time"] > 0, TARGET, NONE), H)
    return first, raw["target"]


def cohorts(d):
    """Minden tesztév esetének becslése: a korábban lezárult jeles esetek gyakorisága ugyanabban a csoportban (kis csoportnál a széles körben)."""
    p = pd.DataFrame(np.nan, d.index, ["first", "loss", "raw"])
    group = d["strong"].astype(int) * (1 + (d["ret3y"] <= 0).astype(int))
    for _, train, cal, test in walk_forward(d["day"], d["deadline"], 2017):
        past = train | cal
        for g in (0, 1, 2):
            rows = past & (group == g)
            c = d[rows if rows.sum() >= MIN_COHORT else past]
            p.loc[test & (group == g)] = [(c["event"] == TARGET).mean() + (c["event"] == AMBIGUOUS).mean() / 2, (c["event"] == LOSS).mean() + (c["event"] == AMBIGUOUS).mean() / 2, (c["target_time"] > 0).mean()]
    return p


def brier_difference(y, a, b, day, reps=4000):
    g = pd.DataFrame({"e": episodes(day), "d": (a - y) ** 2 - (b - y) ** 2, "n": 1.}).groupby("e").sum().to_numpy()
    t = g[np.random.default_rng(0).integers(0, len(g), (reps, len(g)))].sum(axis=1)
    return g[:, 0].sum() / g[:, 1].sum(), np.quantile(t[:, 0] / t[:, 1], [.025, .975])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    everything = pd.read_parquet(D / "downside_cases.parquet")
    done, everything = everything[everything["known"]], everything[everything["observed"] > 0]
    pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
    L = ["# Célár vagy 20%-os esés: melyik jön előbb?", "", "Készíti: `python research/downside_cases.py`, majd `python research/competing_report.py`. Definíciók: [docs/metrics.md](../docs/metrics.md). Célár: nettó +10%, 6 naptári hónap.", "",
         "## Mért gyakoriságok", "", "Aalen–Johansen-becslés. A még nyitott vagy hibás árugrás miatt megszakadt esetek az utolsó megbízható napjukig számítanak (cenzorálás), a hiányzó belépésűek kimaradnak; a lezárult, esemény nélküliek az „egyik sem” oszlopba kerülnek. Az első négy arány összege mindig 100%.", "",
         "| Csoport | Eset (ebből nyitott) | Célár előbb | −20% előbb | Azonos nap, nem tudni | Egyik sem | Célár bármikor | Célár 21 / 63 napon belül | Medián nap a célig |", "|---|---|---|---|---|---|---|---|---|"]
    s, g, f = everything["signal"], everything["strong"], everything["ret3y"] <= 0
    for name, m in (("széles kör, jeles napok", s), ("nagy és erős, jeles napok", s & g), ("nagy és erős + 3 éves szűrő, jeles napok", s & g & f), ("nagy és erős + 3 éves szűrő, 2021–2026", s & g & f & (everything["day"] >= "2021")),
                    ("nagy és erős, jel nélkül", ~s & g)):
        z = everything[m]
        first, raw = curves(z)
        e = first.iloc[-1]
        L.append(f"| {name} | " + f"{len(z):,} ({int((~z['complete']).sum()):,}) | ".replace(",", " ") + " | ".join(pct(e[k]) for k in ("target", "loss", "ambiguous", "none"))
                 + f" | {pct(raw.iloc[-1])} | {pct(raw.iloc[21])} / {pct(raw.iloc[63])} | {int((raw >= raw.iloc[-1] / 2).idxmax())} |")
    L += ["", "A „Célár bármikor” a nyers célárelérés: akkor is siker, ha a papír közben 20%-ot esett. A „Célár előbb” csak az esés nélküli utat számolja.", ""]

    d = done[done["signal"]].reset_index(drop=True)
    p, r = cohorts(d), np.random.default_rng(0)
    known = p["first"].notna()
    pick = {name: np.sort(r.choice(np.flatnonzero(known & m), min(SAMPLE, int((known & m).sum())), replace=False)) for name, m in (("széles kör", pd.Series(True, d.index)), ("nagy és erős", d["strong"]))}
    need = sorted(set(np.concatenate(list(pick.values()))))
    C, macro, W = pd.read_parquet(D / "prices_all.parquet")["Close"].astype(float), pd.read_parquet(D / "macro.parquet"), load_weights()
    ctx = pd.concat([C["SPY"], macro[[c for c in [*MKT_TENORS, "^IRX"] if c in macro]].reindex(C.index)], axis=1)
    ctx = ctx[ctx["SPY"].notna()]
    tasks = []
    for i in need:
        day, tk = d.at[i, "day"], d.at[i, "ticker"]
        w = ctx.loc[day - pd.DateOffset(years=5):day]
        tasks.append((tk, w.join(C[tk]), W, d.at[i, "vol63"]))
    with ProcessPoolExecutor(6) as ex:
        S = pd.DataFrame(list(ex.map(simulate, tasks, chunksize=20)), index=need, columns=["first", "loss", "raw", "raw_cal"])
    L += ["**Következtetés** (kézzel írt, a 2026-12-17-i futás alapján): a 3 éves szűrő után szinte minden eset eléri a célt, de kb. minden nyolcadik előbb 20%-ot esik. Aki 20%-nál eladna, annál ezek veszteségként zárulnának. "
          "A célig vezető idő fele esetben legfeljebb két hét.", ""]
    L += ["## Összevetés a program szimulációjával", "", f"Véletlenszerűen kiválasztott jeles napi esetek, 2017–2026. A szimuláció a napi előszűrés modellje (GARCH, faktormodell, VIX-görbe, makroesemények), csak a döntés napjáig ismert árakkal, TimesFM nélkül. "
          "A gyakoriság ugyanannak a cégcsoportnak a korábbi években mért aránya. Brier-pontszám: kisebb a jobb.", "",
          "| Kör | Kérdés | Tényleg | Szimuláció átlaga | Gyakoriság átlaga | Brier szimuláció | Brier gyakoriság | Különbség (95%) |", "|---|---|---|---|---|---|---|---|"]
    num = lambda v: f"{v:+.3f}".replace(".", ",")
    for name, i in pick.items():
        i = [k for k in i if S.loc[k].notna().all()]
        z = d.loc[i]
        half = (z["event"] == AMBIGUOUS) / 2
        for q, y, a, b in (("célár a −20% előtt", (z["event"] == TARGET) + half, S.loc[i, "first"], p.loc[i, "first"]), ("−20% a célár előtt", (z["event"] == LOSS) + half, S.loc[i, "loss"], p.loc[i, "loss"]),
                           ("célár bármikor, nyers szimuláció", (z["target_time"] > 0) * 1., S.loc[i, "raw"], p.loc[i, "raw"]), ("célár bármikor, a program kalibrációjával", (z["target_time"] > 0) * 1., S.loc[i, "raw_cal"], p.loc[i, "raw"])):
            v, (lo, hi) = brier_difference(y, a, b, z["day"])
            L.append(f"| {name} ({len(i)}) | {q} | {pct(y.mean())} | {pct(a.mean())} | {pct(b.mean())} | " + f"{((a - y) ** 2).mean():.3f} | {((b - y) ** 2).mean():.3f} | ".replace(".", ",") + f"{num(v)} ({num(lo)} – {num(hi)}) |")
    L += ["", "Pozitív különbség: a gyakoriság pontosabb. Az azonos napi, eldönthetetlen esetek fele-fele arányban számítanak. A szimuláció a döntés napi záróárból indul, a mérés a másnapi nyitóból. "
          "A program súlyait a teljes múlton kalibráltuk, ami a szimulációnak kedvez."]
    L += ["", "**Következtetés** (kézzel írt): jeles napokon a szimuláció mindkét körben óvatosabb a valóságnál, a nagy és erős cégeknél a legjobban. A mért gyakoriság Brier-pontszáma általában kisebb, de a különbség epizódonként számolva nem bizonyított. "
          "A szimuláció lecserélését ez nem indokolja; a #9-ben a kettő együtt vizsgálandó."]
    S.to_parquet(D / "competing_sim.parquet")
    out = HERE / "reports" / "versengo_kimenetek.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
