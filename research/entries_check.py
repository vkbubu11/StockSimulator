"""A #78 és a #79 szabályainak egyetlen ellenőrző futása NYSE-cégeken (#80) -> reports/belepesek_ellenorzese.md
A terv: docs/entries_protocol.md. Előtte: python research/holdout_data.py

python research/entries_check.py --build     # jogosult esetek a NYSE-mintából; csak darabszámokat ír ki
python research/entries_check.py --dry-run   # ugyanez a mérés a már ismert NASDAQ-mintán; csak képernyőre ír
python research/entries_check.py             # az egyetlen futás és a jelentés"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
from joblib import Parallel, delayed
from fundamental_study import panel
from research.long_entries import CFG, D, F, FIRST_YEAR, HERE, choose, eligible_cases, evaluate, one_company, valid
from research.run_weekly_control import FIELDS, experiment
from strategy.long_entries import Breakout, Pullback
from validation.splits import HOLDOUT_START
from validation.weekly import compare

RULES = {"Visszahúzódás": lambda day: Pullback(.05) if day.year < 2025 else Pullback(.1),  # what the NASDAQ study chose for each year
         "Kitörés": lambda day: Breakout(126, 1.5) if day.year < 2019 else Breakout(63, 1.5)}
FILES = {"NYSE": ("entry_cases_nyse", "entry_sessions_nyse", "holdout_A_prices"), "NASDAQ": ("entry_cases", "entry_sessions", "prices_all")}


def build():
    raw, macro = pd.read_parquet(D / "holdout_A_prices.parquet"), pd.read_parquet(D / "macro.parquet")
    raw = raw.loc[raw["Close"]["SPY"].notna()].sort_index(axis=1)
    monthly = panel(pd.read_parquet(D / "holdout_A_facts.parquet"), raw, hindsight=False).dropna(subset=["rank"])
    d, covered = eligible_cases(raw, macro, monthly, pd.read_csv(D / "holdout_A_names.csv", keep_default_na=False))
    d.to_parquet(D / "entry_cases_nyse.parquet")
    covered.to_frame().to_parquet(D / "entry_sessions_nyse.parquet")
    print(f"{len(d)} eset, {d['ticker'].nunique()} cég, {d['day'].min():%Y-%m-%d} – {d['day'].max():%Y-%m-%d}, {len(covered)} tőzsdenap, ebből hiányos {int((~covered).sum())}")


def passes(control, candidate):
    """(interval of the hit rate difference, would the numbers alone meet the conditions of #77). Never a claim: the period is not untouched."""
    v = compare(control, candidate, held_out=True, same_universe=True)
    return v["hit_delta_ci95"], v["improved"]


def measured(sample):
    cases, sessions, prices = (D / f"{f}.parquet" for f in FILES[sample])
    d, covered = pd.read_parquet(cases), pd.read_parquet(sessions)["covered"].loc["2013":]
    P = pd.read_parquet(prices, columns=[str((k, t)) for k in F[:4] for t in sorted(d["ticker"].unique())])
    P = P.loc[P.index < HOLDOUT_START]
    cal = covered.index
    full = cal.union(pd.bdate_range(cal[-1] + pd.Timedelta(days=1), periods=200))
    last = full[full.searchsorted(full[1:len(cal) + 1] + pd.DateOffset(months=CFG.horizon), side="right") - 1]
    test, by_day = cal[(cal.year >= FIRST_YEAR) & (last <= cal[-1])], dict(tuple(d.groupby("day")))

    def entry(name):
        t, _ = choose(d, test, RULES[name])
        r, rc, chance, _ = evaluate(d, by_day, t, RULES[name], covered[test], P, full)
        return dict(rule=r, rank=rc, chance=chance, one=one_company(t))

    def weekly():
        bars = {t: valid(P.xs(t, axis=1, level=1)[list(FIELDS)].astype(float)).reindex(cal) for t in d["ticker"].unique()}
        return experiment(d, bars, cal, {k: bool(v) for k, v in covered.items()})[2]
    *rules, adaptive = Parallel(3)([*(delayed(entry)(name) for name in RULES), delayed(weekly)()])
    return d, test, covered[test], dict(zip(RULES, rules)), adaptive


def text(sample, d, test, covered, rules, weekly):
    pct = lambda v, s="": "–" if v is None or pd.isna(v) else f"{100 * v:{s}.1f}%".replace(".", ",")
    dec = lambda v: f"{v:.2f}".replace(".", ",")
    pp = lambda v: f"{100 * v:+.1f}".replace(".", ",")
    ci = lambda v: "nem számítható" if v is None else f"{pp(v[0])} – {pp(v[1])}"
    row = lambda name, label, q: f"| {name} | {label} | {q['signals']} | {dec(q['average'])} | {pct(q['ideal'])} | {q['empty']} | {q['gap']} | {pct(q['hit'])} | {pct(q['expected_net'], '+')} | {q['severe']} | {q['pending']} / {q['unknown']} |"
    head = ["| Szabály | Választás | Jelzés | Heti átlag | 2–3 jelzéses hét | Üres hét | Leghosszabb szünet (hét) | Célárat elérte | Nettó átlag | Bruttó −40%-nál nagyobb veszteség | Függő / ismeretlen |", "|" + "---|" * 11]
    gate_head = ["| Szabály | Kontroll | Találati különbség (százalékpont, 95%) | Nettó különbség (százalékpont) | Számszerű feltételek teljesülnek |", "|" + "---|" * 5]
    first, gate, single, second, gate2, good = [], [], [], [], [], []
    for name, q in rules.items():
        r, ok = q["rule"], []
        first.append(row(name, "a szabály", r))
        for label, c in (("fundamentális rang", q["rank"]), ("hasonló volatilitású cég", q["chance"])):
            interval, met = passes(c, r)
            ok.append(met)
            first.append(row(name, f"kontroll: {label}", c))
            gate.append(f"| {name} | {label} | {pp(r['hit'] - c['hit'])} ({ci(interval)}) | {pp(r['expected_net'] - c['expected_net'])} | {'igen' if met else 'nem'} |")
        good += [name] * all(ok)
        one = q["one"]
        single.append(f"| {name} | {len(one)} | {int(one['failed'].sum())} | {pct(one['net'].mean(), '+')} | {pct(one['net'].min(), '+')} |")
    for w in weekly:
        a, b = w["fixed"]["metrics"], w["adaptive"]["metrics"]
        name = f"{w['rule'].replace('Pullback', 'Visszahúzódás').replace('Breakout', 'Kitörés')}, küszöb {dec(w['floor'])}"
        main = w["floor_label"] != "minimum"
        interval, met = passes(a, b)
        second += [row(name, "fix küszöb", a), row(name, "adaptív", b)]
        gate2.append(f"| {name} | fix küszöb{'' if main else ' (másodlagos)'} | {pp(b['hit'] - a['hit'])} ({ci(interval)}) | {pp(b['expected_net'] - a['expected_net'])} | {'igen' if met else 'nem'} |")
        good += [f"adaptív: {name}"] * (met and main)
    verdict = ("**Egyik szabály sem teljesítette az előre rögzített számszerű feltételeket.** Egyiket sem javaslom bevezetni." if not good else
               f"**A számszerű feltételeket teljesítette: {'; '.join(good)}.** Ez előzetes eredmény, bevezetéshez nem elég.")
    return "\n".join(["# Az új belépési szabályok ellenőrzése új cégeken (#80)", "", "Készíti: `python research/entries_check.py`. A terv a futás előtt készült: `docs/entries_protocol.md`.", "",
        f"Minta: {sample}, {d['ticker'].nunique()} jogosult cég. Döntési időszak: {test[0]:%Y-%m-%d} – {test[-1]:%Y-%m-%d}, {len(test)} tőzsdenap, hiányos: {int((~covered).sum())}.", "",
        "## Eredmény", "", verdict, "", "**Előzetes, nem igazolás:** a cégek újak, de a piaci időszak ugyanaz, mint a fejlesztésé. Igazolt javulást a mérés semmilyen eredménynél nem állít, és a program szabálya nem változik.", "",
        *([] if good else ["**Nyitott feltétel:** a #80 érintetlen minta hiányában külön próbakereskedési naplót kér. Ezt nem indítottuk el, mert egyik szabály sem teljesítette a feltételeket, és elutasított szabályt nem aktiválunk. A jegy ezért nyitva marad, a feltétel módosításához külön döntés kell.", ""]),
        "## A két belépési szabály (#78)", "", *head, *first, "", *gate_head, *gate, "",
        "## Egyszerre egy cég", "", "A nap legmagasabb pontszámú jelzése, amikor szabad a pénz. Az ismeretlen kimenet bukásnak számít.", "", "| Szabály | Ügylet | Célárat nem érte el | Nettó átlag | Legrosszabb |", "|" + "---|" * 5, *single, "",
        "## Heti adaptív küszöb (#79)", "", *head, *second, "", *gate_head, *gate2, "",
        "## Korlátok", "", *([] if "próbafutás" in sample else ["- Az első futás eredmény előtt megállt egy hibás árfolyamsoron (HUBB, 2021-05-05: a nyitó a napi minimum alatt). Az ilyen nap most hiányzónak számít, ahogy a próbakereskedési naplóban is."]),
        "- Csak ma is jegyzett cégek szerepelnek (#31), ezért az összes arány szépített. A kontrollok ugyanebből a körből valók.",
        "- A különböző cégek ügyletei időben átfednek. Ezt a 26 hetes blokkok kezelik, de a válságok száma ettől nem nő.",
        "- A NYSE-mintát a #12 a fagyasztott szabállyal már egyszer mérte. Ezeket a szabályokat nem.",
        f"- A #44 mintájához és a {HOLDOUT_START:%Y-%m-%d} utáni adatokhoz a mérés nem nyúl.", ""])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    dry = "--dry-run" in sys.argv
    report = text("NASDAQ (próbafutás)", *measured("NASDAQ")) if dry else text("NYSE-törzsrészvények", *measured("NYSE"))
    if not dry:
        (HERE / "reports" / "belepesek_ellenorzese.md").write_text(report, encoding="utf-8", newline="\n")
    print(report)


if __name__ == "__main__":
    build() if "--build" in sys.argv else main()
