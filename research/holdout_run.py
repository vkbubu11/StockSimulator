"""A végső próba egyetlen futása -> reports/validation.md. Előtte: python research/holdout_data.py
--dry-run: ugyanez a kód a már ismert NASDAQ-mintán; csak a képernyőre ír."""
import sys
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from entry_study import actual_price_factor
from fundamental_study import panel
from sim import HERE
from validation.holdout import FROZEN, FROZEN_ID, GOAL, candidates, lower_bound, missing_bankruptcies, outcomes, verdict, worst_case
from validation.metrics import failure_summary, one_at_a_time, without_year
from validation.splits import complete_sessions

D = HERE / "data"
pct = lambda v: f"{100 * v:.1f}%".replace(".", ",")
pts = lambda v: f"{100 * v:+.1f}".replace(".", ",")
num = lambda v: f"{v:,}".replace(",", " ")


def load(sample):
    """(árak a candidates alakjában, havi pontszám, SPAC-ok, a vizsgált tickerek vagy None)"""
    if sample == "NASDAQ":
        raw, facts, only = pd.read_parquet(D / "prices_all.parquet"), pd.read_parquet(D / "fundamentals.parquet"), None
        names = pd.read_csv(D / "nasdaq.csv", keep_default_na=False)
    else:
        raw, facts = pd.read_parquet(D / f"holdout_{sample}_prices.parquet"), pd.read_parquet(D / f"holdout_{sample}_facts.parquet")
        names, only = pd.read_csv(D / f"holdout_{sample}_names.csv", keep_default_na=False), None
        if sample == "B":  # ranked together with the known NASDAQ companies, judged alone
            only = set(facts["ticker"])
            raw = pd.concat([pd.read_parquet(D / "prices_all.parquet"), raw.drop(columns="SPY", level=1)], axis=1)
            facts = pd.concat([pd.read_parquet(D / "fundamentals.parquet"), facts], ignore_index=True)
    raw = raw[[c for c in raw if not str(c[1]).startswith("^")]]
    raw = raw.loc[raw["Close"]["SPY"].notna()].sort_index(axis=1)
    scores = panel(facts, raw, hindsight=False)[["ticker", "date", "rank", "mc"]].dropna(subset=["rank"])
    close = raw["Close"].astype(float)
    factor = raw["Adj Close"].astype(float) / close
    p = {f: raw[f].astype(float) * factor for f in ("Open", "High", "Low", "Close")} | {"Volume": raw["Volume"].astype(float), "Traded": close * actual_price_factor(raw["Stock Splits"])}
    p = pd.concat(p, axis=1)
    days = complete_sessions(p["Close"].drop(columns="SPY"))
    p = p.loc[days]
    spacs = set(names.loc[names["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
    stocks = p.loc[:, p.columns.get_level_values(1) != "SPY"]
    return stocks, p.xs("SPY", axis=1, level=1), scores, spacs, only


def spy_return(spy, rows):
    """Az SPY hozama ugyanazon ablakokban: a döntés utáni nyitótól a kiszállás napi záróig (díj nélkül)."""
    i = spy.index.get_indexer(rows["day"]) + 1
    return spy["Close"].reindex(rows["exit_day"]).to_numpy() / spy["Open"].to_numpy()[i] - 1


def drawdown(trades, stocks):
    """A számla legnagyobb záróértékes visszaesése pontosan ezekkel az ügyletekkel: minden pénz egy cégben, a nyereség újrabefektetve.
    None, ha bármelyik ügylet kimenete ismeretlen: más cég soha nem lép a helyére."""
    if not trades["known"].astype(bool).all():
        return None
    money = peak = 1.
    worst, paid = 0., 1 + max(FROZEN.fee_rate, FROZEN.minimum_fee / FROZEN.amount)  # 1 USD of shares costs this much
    for r in trades.sort_values("day").itertuples():
        x = stocks.xs(r.ticker, axis=1, level=1).loc[r.day:r.exit_day].iloc[1:]
        for value in [*(money * x["Close"].iloc[:-1].dropna() / x["Open"].iloc[0] / paid), money * (1 + r.net)]:
            peak = max(peak, value)
            worst = max(worst, 1 - value / peak)
        money *= 1 + r.net
    return worst


def section(title, cases, days, stocks, spy):
    full, v = worst_case(cases), verdict(cases)  # every candidate, unknown outcomes against the rule
    known = full[full["known"].astype(bool)]
    mine = known[known["filter"]]
    say = {True: "igen", False: "nem", None: "nem dönthető el"}
    L = [f"## {title}", "", f"{num(len(days))} jeles nap; a szűrt cégek {cases[cases['filter'].astype(bool)]['day'].nunique()} napon adtak vételt ({pct(cases[cases['filter'].astype(bool)]['day'].nunique() / len(days))}). "
         f"Ismeretlen kimenet: {int((~cases['known'].astype(bool)).sum())}, ebből a befagyasztott szabálynál {v.get('unknown', 0)}. Az ítéletben ezek a szabály ellen számítanak (nála bukó, a többinél siker), és a határidőig lekötik a pénzt; az alábbi esettáblában nem szerepelnek.", ""]
    if mine.empty:
        return L + ["Egy eset sem ment át a befagyasztott szűrőn.", ""], v
    L += [f"**Működik-e a 3 éves szűrő?** {say[v['filter_works']]}. **Teljesül-e a 90%-os cél?** {say[v['goal_met']]}, ha az egymás utáni ügyletek függetlenek; e feltevés nélkül, epizódszinten: {say[v['goal_by_episode']]}.", "",
          f"Bukós epizód a befagyasztott szabálynál: {v['failed_episodes']} / {v['episodes']}; a bukós epizódok arányának egzakt, egyoldali 95%-os felső korlátja {pct(v['episode_failure_upper'])}. Ugyanazon válság esetei és ügyletei összefüggnek, ezért bukó nélkül a bootstrap 100–100%-os határa önmagában nem bizonyíték.", "",
          "| Csoport | Eset | Cég | Epizód | Elérte a célt | 95%-os határ | −10 / −15 / −20% előbb* | Átlagos nettó | SPY ugyanakkor |", "|---|---|---|---|---|---|---|---|---|"]
    for name, z in (("befagyasztott szabály", mine), ("eredeti szűrő (3 éves szabály nélkül)", known), ("többi", known[~known["filter"]]), ("befagyasztott szabály, 2020 nélkül", without_year(mine)), ("többi, 2020 nélkül", without_year(known[~known["filter"]]))):
        if z.empty:
            L.append(f"| {name} | 0 | – | – | – | – | – | – | – |")
            continue
        s = failure_summary(z)
        L.append(f"| {name} | {num(s['cases'])} | {s['companies']} | {s['episodes']} | {pct(1 - s['rate'])} | {pct(1 - s['ci'][1])} – {pct(1 - s['ci'][0])} | " + " / ".join(pct((z[f"first{k}"] == "loss_first").mean()) for k in (10, 15, 20))
                 + f" | {pct(z['net'].mean())} | {pct(np.nanmean(spy_return(spy, z)))} |")
    if v["difference"]:
        d, (lo, hi) = v["difference"]
        L += ["", f"A sikertelen arány különbsége (szabály mínusz többi): **{pts(d)} pont ({pts(lo)} – {pts(hi)})**."]
    q = lambda x: " / ".join(pct(x.quantile(k)) for k in (0, .05, .25, .5))
    L += ["", f"Eloszlás a befagyasztott szabálynál, legrosszabb / 5% / 25% / medián: nettó eredmény {q(mine['net'])}; közbenső esés {q(mine['held_drop'])}.", "",
          "**Egyszerre egy cég**", "", "| Szabály | Ügylet | Bukó (az ismeretlennel együtt) | Célárelérés alsó korlátja | Átlagos nettó (ismert) | SPY ugyanakkor (ismert) | A számla legnagyobb visszaesése |", "|---|---|---|---|---|---|---|"]
    for name, z in (("befagyasztott szabály", full[full["filter"]]), ("eredeti szűrő", full.assign(failed=full["failed"] | ~full["known"].astype(bool)))):
        t = one_at_a_time(z)
        sure, fall = t[t["known"].astype(bool)], drawdown(t, stocks)  # an unknown result has no net return to average
        wins = int((~t["failed"]).sum())
        L.append(f"| {name} | {len(t)} | {len(t) - wins} | {pct(lower_bound(wins, len(t)))} | {pct(sure['net'].mean()) if len(sure) else '–'} | {pct(np.nanmean(spy_return(spy, sure))) if len(sure) else '–'} | {'nem számítható' if fall is None else pct(fall)} |")
    bad = mine[mine["failed"]].groupby("ticker").agg(n=("day", "size"), first=("day", "min"), net=("net", "mean"))
    L += ["", "Nem érte el a célt: " + ("; ".join(f"{k} ({r.n} eset, először {r.first:%Y-%m-%d}, nettó {pct(r.net)})" for k, r in bad.iterrows()) if len(bad) else "egy eset sem") + ".", ""]
    return L, v


def stress(cases, stocks):
    mine = cases[cases["filter"].astype(bool)].reset_index(drop=True)
    base = mine[["ticker", "rank", "ret3y", "day", "filter"]]
    L = ["## Stresszteszt, befagyasztott szabály", "", "| Feltétel | Elérte a célt | 95%-os határ | Átlagos nettó | Egyszerre egy cég: bukó / ügylet |", "|---|---|---|---|---|"]
    for name, cfg, delay in (("alap", FROZEN, 0), ("0,5% csúszás vételkor és lejáratkor", replace(FROZEN, slippage=.005), 0), ("kétszeres díj", replace(FROZEN, fee_rate=.009, minimum_fee=14.), 0),
                             ("1%-os teljesülési tolerancia", replace(FROZEN, fill_tolerance=.01), 0), ("egy nappal későbbi belépés", FROZEN, 1)):
        o = outcomes(base, stocks, stocks.index, cfg, delay)
        o = worst_case(o)
        s, t = failure_summary(o), one_at_a_time(o)
        L.append(f"| {name} | {pct(1 - s['rate'])} | {pct(1 - s['ci'][1])} – {pct(1 - s['ci'][0])} | {pct(o.loc[o['known'].astype(bool), 'net'].mean())} | {int(t['failed'].sum())} / {len(t)} |")
    known = mine[mine["known"].astype(bool)]
    hit, net = missing_bankruptcies(known)
    return L + ["", f"**Hiányzó csődök:** ha az összes valódi eset {pct(hit)}-a látatlan, teljes veszteséggel járó csőd lenne, a célárelérés {pct(GOAL)} alá esne; {pct(net)} felett az átlagos nettó eredmény is negatív lenne.", ""]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    dry = "--dry-run" in sys.argv
    vix = pd.read_parquet(D / "macro.parquet")["^VIX"].dropna()
    L = ["# Független ellenőrzés", "", "Készíti: `python research/holdout_data.py`, majd `python research/holdout_run.py`. A terv, amelyet az eredmények előtt rögzítettünk: [docs/holdout_protocol.md](../docs/holdout_protocol.md). "
         f"A szabály azonosítója: `{FROZEN_ID[:12]}`.", "", "\\* Az esetek aránya, amelyek a küszöböt a célár előtt érték el.", ""]
    for sample, title in ([("NASDAQ", "Próbafutás: ismert NASDAQ-cégek")] if dry else [("A", "A minta – NYSE (elsődleges)"), ("B", "B minta – kimaradt NASDAQ-cégek (másodlagos)")]):
        stocks, spy, scores, spacs, only = load(sample)
        cases, days = candidates(stocks, scores, vix, stocks.index, spacs, only)
        cases = outcomes(cases, stocks, stocks.index)
        cases.to_parquet(D / f"holdout_{sample}_cases.parquet")
        text, _ = section(title, cases, days, stocks, spy)
        L += text
        if sample != "B" and cases["filter"].any():
            L += stress(cases, stocks)
    text = "\n".join(L).rstrip() + "\n"
    if not dry:
        (HERE / "reports" / "validation.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
