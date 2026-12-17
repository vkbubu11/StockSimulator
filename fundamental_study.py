"""Fundamentális jelek vizsgálata a következő 3 és 6 hónapra. Futtatás: python fundamental_study.py (a build_fundamentals.py után; ~20 perc)

Minden NASDAQ-cég, hó végi döntés, vétel másnapi záróáron; egy adat csak a beadását követő naptól ismert. 24 fundamentális jel
rangkorrelációja (IC) a következő 63 / 126 nap hozamával. A pontszámba csak az kerül, ami a 2013–2020-as kimeneteken mindkét
időtávon t > 2 (Newey–West) a szakirodalomból vett előjellel; a 2021–2026-os évek az ellenőrzés.
Kimenet: fundamental_report.md, data/fundamental_study.json (a +5–10%-os oldal ezt mutatja), data/fund_scores.parquet (Visszateszt).
Korlátok: csak ma is jegyzett cégek (a csődök hiányoznak); a t > 2 szabály az első eredmények megtekintése után született;
a 2021 utáni éveket a projekt korábbi fejlesztései már látták.
"""
import json

import numpy as np
import pandas as pd
import yfinance as yf

from benchmark import newey_west_t
from entry_study import GAINS, STOPS, VIX_FEAR, net_result, net_returns, outcome, ticker_cases
from fundamentals import BANDS, BIG_MC, BIG_RANK, FUND_FILE, MIN_DV, MIN_PRICE, SCORE, VOLS, WEAK, days, features, latest, market_value, score, split_cum
from sim import HERE

PRICES, SCORES = HERE / "data" / "prices_all.parquet", HERE / "data" / "fund_scores.parquet"
OUT, REPORT = HERE / "data" / "fundamental_study.json", HERE / "fundamental_report.md"
CUT, HOR = pd.Timestamp("2021-01-01"), (63, 126)
SIGNS = dict(sue_ni=1, sue_rev=1, dni_mc=1, rev_g=1, rev_acc=1, gp_a=1, roe_q=1, roa_t=1, cop=1, asset_g=-1, issue=-1, accr=-1, gm_chg=1,
             opm_chg=1, ep=1, sp=1, cfp=1, fcfp=1, bm=1, rd_mc=1, cash_mc=1, burn=-1, lev=-1, fscore=1)  # signs from the literature
NAMES = dict(sue_ni="Eredménymeglepetés", sue_rev="Bevételmeglepetés", dni_mc="Eredményváltozás / piaci érték", rev_g="Bevételnövekedés",
             rev_acc="Bevétel gyorsulása", gp_a="Bruttó nyereség / eszközök", roe_q="Negyedéves ROE", roa_t="Éves ROA",
             cop="Működési cash flow / eszközök", asset_g="Eszköznövekedés (−)", issue="Részvényhígítás (−)", accr="Elhatárolások (−)",
             gm_chg="Bruttó árrés változása", opm_chg="Működési árrés változása", ep="Nyereség / ár", sp="Bevétel / ár", cfp="Cash flow / ár",
             fcfp="Szabad cash flow / ár", bm="Könyv szerinti érték / ár", rd_mc="K+F / piaci érték", cash_mc="Készpénz / piaci érték",
             burn="Készpénzégetés (−)", lev="Eladósodottság (−)", fscore="F-pontszám")


def prices():
    if PRICES.exists():
        return pd.read_parquet(PRICES)
    tk = pd.read_csv(HERE / "data" / "nasdaq.csv", keep_default_na=False)["Symbol"].tolist() + ["SPY", "^VIX"]
    cols, frames = ["Open", "High", "Low", "Close", "Adj Close", "Volume", "Stock Splits"], []
    for i in range(0, len(tk), 100):
        d = yf.download(tk[i:i + 100], start="2011-06-01", auto_adjust=False, actions=True, progress=False, threads=4)
        frames.append(d.loc[:, d.columns.get_level_values(1).isin(d["Close"].columns[d["Close"].notna().any()])][cols].astype("float32"))
    p = pd.concat(frames, axis=1)
    if p["Close"].shape[1] < len(tk) * 0.8:
        raise RuntimeError("Hiányos árfolyam-letöltés (Yahoo-korlát?); próbáld később.")
    p.to_parquet(PRICES)
    return p


def panel(F, P, hindsight=True):
    """Havi jelek és rangsor. Hibás áradat (negatív ár, egy nap alatt 10-szeres ugrás): hindsight=True esetén a papír a teljes időszakból
    kimarad (a 2013–2026-os vizsgálat eredeti eljárása), False esetén csak a hiba napjától, így későbbi hiba nem érinti a korábbi rangsort."""
    ok = P["Close"]["SPY"].notna()
    C, A, V, S = (P[k].astype(float)[ok] for k in ("Close", "Adj Close", "Volume", "Stock Splits"))
    bad = (A <= 0) | (A.pct_change(fill_method=None) > 9)  # bad data: negative price, unadjusted split
    broken = {tk: 0 if hindsight else int(bad[tk].to_numpy().argmax()) for tk in A.columns[bad.any()]}  # ticker -> first row to leave out
    di, idx = days(C.index), C.index
    last = pd.Series(idx, idx).groupby(idx.to_period("M")).last()
    pos, rows = idx.get_indexer(last[last >= "2012-12-01"]), []
    for tk, g in F.groupby("ticker"):
        if tk not in C or broken.get(tk) == 0:
            continue
        cum = split_cum(S[tk])
        feats, shares = features(g, cum)
        if not feats:
            continue
        filed, end = np.array([r["t"] for r in feats]), cum(di[-1])
        c, a = C[tk].to_numpy(), A[tk].to_numpy()
        dv = (C[tk] * V[tk]).rolling(20, min_periods=15).median().to_numpy()
        vol = np.log(A[tk]).diff().rolling(63, min_periods=50).std().to_numpy() * np.sqrt(252)
        for p in pos:
            r = latest(feats, filed, di[p]) if np.isfinite(c[p]) and p < broken.get(tk, len(c)) else None
            price = c[p] * np.exp(end - cum(di[p]))  # as traded that day, without later splits
            if r is None or not (price >= MIN_PRICE and dv[p] >= MIN_DV and np.isfinite(vol[p])):
                continue
            o = dict(r, ticker=tk, date=idx[p], mc=market_value(shares, cum, price, di[p]), vol=vol[p], dv=dv[p])
            for h in HOR:
                if p + 1 + h < len(a):
                    o[f"r{h}"] = a[p + 1 + h] / a[p + 1] - 1
            rows.append(o)
    d = pd.DataFrame(rows)
    for new, k in (("ep", "ni_t"), ("sp", "rev_t"), ("cfp", "cfo_t"), ("fcfp", "fcf_t"), ("bm", "equity"), ("rd_mc", "rd_t"), ("cash_mc", "cash"), ("dni_mc", "dni")):
        d[new] = d[k] / d["mc"]
    d["rank"] = score(d, d["date"])
    for h in HOR:
        d[f"x{h}"] = (d[f"r{h}"] - d.groupby("date")[f"r{h}"].transform("median")).clip(-1, 2)
    return d


def ic(d, s, h, sign=1):
    """Havi rangkorreláció átlaga és Newey–West t-értéke (legalább 50 papíros hónapok)."""
    v = d[[s, f"r{h}", "date"]].dropna().groupby("date")[[s, f"r{h}"]].apply(
        lambda z: z[s].corr(z[f"r{h}"], method="spearman") if len(z) >= 50 else np.nan).dropna() * sign
    return float(v.mean()), float(v.mean() / newey_west_t(v, h // 21 + 1))


def split_periods(d, h):
    """Tanuló évek (a kimenet is 2021 előtti) és ellenőrző évek."""
    return {"2013–2020": d[d["date"] < CUT - pd.Timedelta(days=int(h * 1.5))], "2021–2026": d[d["date"] >= CUT]}


def quintiles(d, h):
    d = d.dropna(subset=["rank", f"r{h}"])
    b = np.minimum((d.groupby("date")["rank"].rank(pct=True) * 5).astype(int), 4)
    g = d.groupby(b)
    return {"excess": g[f"x{h}"].mean().tolist(), "up": g[f"r{h}"].apply(lambda x: float((x > 0).mean())).tolist(),
            "crash": g[f"r{h}"].apply(lambda x: float((x < -0.3).mean())).tolist(), "n": int(len(d)), "ic": ic(d, "rank", h)}


def cases(P, d):
    """Az eladási megbízásos stratégia napi esetei (volatilitás ≥ 50%, forgalom ≥ 1M USD) a legutóbbi hó végi pontszámmal."""
    parts = []
    for tk, g in d.dropna(subset=["rank"]).groupby("ticker"):
        x = ticker_cases(*(P[f][tk].astype(float) for f in ("Open", "High", "Low", "Close", "Volume")))
        if x is None:
            continue
        x = x[(x["rv63"] >= VOLS[0]) & (x["dv20"] >= 1e6)].rename_axis("day").reset_index().astype({"day": "datetime64[ns]"})
        parts.append(pd.merge_asof(x, g[["date", "rank", "mc"]].sort_values("date").astype({"date": "datetime64[ns]"}), left_on="day", right_on="date",
                                   tolerance=pd.Timedelta(days=40)).assign(ticker=tk))
    s = pd.concat(parts).dropna(subset=["rank"]).set_index("day").sort_index(kind="stable")
    s["fear"] = (P["Close"]["^VIX"].ffill().reindex(s.index) >= VIX_FEAR).to_numpy()
    return s


def stat(y):
    return {"n": int(len(y)), "hit": float(y["hit"].mean()), "miss_loss": float(y.loc[~y["hit"], "end_ret"].mean()), "net": net_result(y["strat"], 2000)}


def strategy(s):
    """A +5% / +10%-os megbízás eredménye a leggyengébb cégek nélkül és velük (volatilitás ≥ 80%, 126 nap)."""
    s, out = s[s["rv63"] >= 0.8], {}
    for sn, sig in (("signal", s["fear"].to_numpy()), ("all", np.ones(len(s), bool))):
        for per, m in (("2013–2020", s.index < CUT), ("2021–2026", s.index >= CUT)):
            z = s[sig & m]
            for g in (0.05, 0.1):
                x, keep = outcome(z, g, 126), (z["rank"] >= WEAK).to_numpy()
                out[f"{sn}|{per}|{g}"] = {"no_filter": stat(x), "kept": stat(x[keep]), "dropped": stat(x[~keep]),
                                          "diff_ci": boot_diff(x["strat"][keep], x["strat"][~keep])}
    return out


def big_strong(s):
    """Nagy és erős cégek (pontszám felső 30%-a, legalább 2 mrd USD) a mostani listához képest (volatilitás ≥ 80%, 126 nap)."""
    s, out = s[(s["rv63"] >= 0.8) & (s["rank"] >= WEAK)], {}
    for sn, sig in (("signal", s["fear"].to_numpy()), ("all", np.ones(len(s), bool))):
        for per, m in (("2013–2020", s.index < CUT), ("2021–2026", s.index >= CUT)):
            z = s[sig & m]
            for g in (0.05, 0.1):
                x, b = outcome(z, g, 126), ((z["rank"] >= BIG_RANK) & (z["mc"] >= BIG_MC)).to_numpy()
                crash = lambda y: {"crash": float((y["strat"] < -0.3).mean())}
                out[f"{sn}|{per}|{g}"] = {"list": stat(x) | crash(x), "big": stat(x[b]) | crash(x[b]) | {"stocks": int(z["ticker"][b].nunique())}}
    return out


def ranking(s):
    """Napi lista első 10 / 25 papírja (volatilitás ≥ 80%, gyenge cégek nélkül): fundamentum szerinti sorrend a volatilitás szerintihez képest
    (a modell esélye a múltbeli napokra nincs meg; az esély zömét a volatilitás adja)."""
    s, out = s[(s["rv63"] >= 0.8) & (s["rank"] >= WEAK)], {}
    pos = {k: s.groupby(level=0)[c].rank(ascending=False, method="first").to_numpy() for k, c in (("fund", "rank"), ("vol", "rv63"))}
    for sn, sig in (("signal", s["fear"].to_numpy()), ("all", np.ones(len(s), bool))):
        for per, m in (("2018–2020", (s.index >= "2018") & (s.index < CUT)), ("2021–2026", s.index >= CUT)):
            for g, T in ((0.05, 126), (0.1, 63), (0.1, 126)):
                x = outcome(s, g, T)
                for top in (10, 25):
                    f, v = (x[(pos[k] <= top) & sig & m] for k in ("fund", "vol"))
                    net = lambda y: pd.Series(net_returns(y["strat"], 2000), y.index)
                    out[f"{sn}|{per}|{g}|{T}|{top}"] = {"fund": stat(f), "vol": stat(v), "diff_ci": boot_diff(net(f), net(v))}
    return out


def similar(s):
    """Mire lehet számítani hasonló papíroknál (2021–2026, minden nap): volatilitási sáv × fundamentális sáv, minden célárra és kiszállásra."""
    s, out = s[s.index >= CUT], {}
    vb, fb = np.searchsorted(VOLS, s["rv63"], side="right") - 1, np.searchsorted(BANDS, s["rank"], side="right")
    for g in GAINS:
        for T in STOPS:
            x = outcome(s, g, T)
            for (v, f, m), y in x.groupby([vb, fb, (s["mc"] >= BIG_MC).astype(int).to_numpy()]):
                if len(y) < 300:
                    continue
                out[f"{g}|{T}|{v}|{f}|{m}"] = {"n": int(len(y)), "hit": float(y["hit"].mean()), "miss_loss": float(y.loc[~y["hit"], "end_ret"].mean()),
                                           "strat_q": np.quantile(y["strat"], (np.arange(100) + 0.5) / 100).round(4).tolist()}
    return out


def boot_diff(a, b, reps=2000):
    """Két ügyletcsoport átlagos hozamkülönbsége (a − b; dátumindexű sorozatok), 6 hónapos blokkos bootstrap 95%-os hibahatárral."""
    m = lambda x: x.groupby(x.index.to_period("M")).agg(["sum", "size"])
    t = pd.concat([m(a), m(b)], axis=1).fillna(0).to_numpy(float)
    f = lambda z: z[0] / z[1] - z[2] / z[3] if z[1] and z[3] else np.nan
    rng, n = np.random.default_rng(0), len(t)
    k = min(6, max(1, n // 4))
    bs = [f(t[np.concatenate([np.arange(i, i + k) for i in rng.integers(0, n - k + 1, int(np.ceil(n / k)))])[:n]].sum(0)) for _ in range(reps)]
    return [float(f(t.sum(0))), *np.nanquantile(bs, [0.025, 0.975]).tolist(), n]


def main():
    P = prices()
    d = panel(pd.read_parquet(FUND_FILE), P)
    out = {"created": str(pd.Timestamp.now())[:16], "stocks": int(d["ticker"].nunique()), "cases": int(len(d)), "signals": {}, "quintiles": {}}
    for s, sign in SIGNS.items():
        out["signals"][s] = {per: {str(h): ic(split_periods(d, h)[per], s, h, sign) for h in HOR} for per in ("2013–2020", "2021–2026")}
    picked = [s for s, x in out["signals"].items() if min(x["2013–2020"][str(h)][1] for h in HOR) > 2]
    out["picked"] = picked
    print("kiválasztva 2013–2020 alapján:", picked, "| a pontszámban:", list(SCORE), flush=True)
    if set(picked) != set(SCORE):
        print("FIGYELEM: a kiválasztás eltér a fundamentals.SCORE-tól.")
    for nm, x in (("minden papír", d), ("volatilitás ≥ 80%", d[d["vol"] >= 0.8])):
        out["quintiles"][nm] = {f"{per}|{h}": quintiles(split_periods(x, h)[per], h) for h in HOR for per in ("2013–2020", "2021–2026")}
    d[["ticker", "date", "rank", "mc"]].dropna(subset=["rank"]).to_parquet(SCORES)
    s = cases(P, d)
    out["strategy"], out["big_strong"], out["ranking"], out["similar"] = strategy(s), big_strong(s), ranking(s), similar(s)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    write_report(out)
    for k, v in out["strategy"].items():
        print(k, {a: {m: round(y, 4) for m, y in v[a].items()} for a in ("no_filter", "kept", "dropped")}, np.round(v["diff_ci"], 4))


def write_report(o):
    L = [f"# Fundamentális jelek a következő 3–6 hónapra\n\nKészült: {o['created']}. {o['stocks']:,} NASDAQ-cég, {o['cases']:,} havi eset.\n\n"
         "## Jelek: havi rangkorreláció a hozammal (IC), zárójelben a Newey–West t\n\n| Jel | 3 hó, 2013–2020 | 6 hó, 2013–2020 | 3 hó, 2021–2026 | 6 hó, 2021–2026 | A pontszámban |\n|---|---|---|---|---|---|"]
    for s, x in sorted(o["signals"].items(), key=lambda z: -min(z[1]["2013–2020"][str(h)][1] for h in HOR)):
        L.append(f"| {NAMES[s]} | " + " | ".join(f"{x[p][str(h)][0]:+.3f} ({x[p][str(h)][1]:+.1f})" for p in ("2013–2020", "2021–2026") for h in HOR)
                 + f" | {'igen' if s in o['picked'] else ''} |")
    for nm, q in o["quintiles"].items():
        L.append(f"\n## Pontszám szerinti ötödök, {nm} (leggyengébb → legerősebb)\n\n| Időszak | Nap | Többlethozam a mediánhoz | Emelkedett | 30%-nál többet esett | IC (t) | Esetek |\n|---|---|---|---|---|---|---|")
        for k, v in q.items():
            f = lambda a, p: " / ".join(f"{y:{p}}" for y in v[a])
            L.append(f"| {k.split('|')[0]} | {k.split('|')[1]} | {f('excess', '+.1%')} | {f('up', '.0%')} | {f('crash', '.0%')} | {v['ic'][0]:+.3f} ({v['ic'][1]:+.1f}) | {v['n']:,} |")
    L.append(f"\n## A +5% / +10%-os stratégia a leggyengébb {WEAK:.0%} kihagyásával (volatilitás ≥ 80%, forgalom ≥ 1M USD, 6 hónap, 2000 USD, díjakkal)\n\n"
             "| Napok | Időszak | Cél | Nettó szűrő nélkül | Nettó szűrővel | Nettó, kihagyottak | Találat nélküle / vele | Bukás nélküle / vele | Különbség [95%] |\n|---|---|---|---|---|---|---|---|---|")
    for k, v in o["strategy"].items():
        (sn, per, g), a, b, c, e = k.split("|"), v["no_filter"], v["kept"], v["dropped"], v["diff_ci"]
        L.append(f"| {'VIX-jel' if sn == 'signal' else 'minden nap'} | {per} | +{float(g):.0%} | {a['net']:+.2%} | {b['net']:+.2%} | {c['net']:+.2%} | {a['hit']:.1%} / {b['hit']:.1%} | "
                 f"{a['miss_loss']:+.0%} / {b['miss_loss']:+.0%} | {e[0]:+.2%} [{e[1]:+.2%}, {e[2]:+.2%}] |")
    L.append(f"\n## Nagy és erős cégek (pontszám felső {1 - BIG_RANK:.0%}, legalább {BIG_MC / 1e9:.0f} mrd USD) a listához képest (volatilitás ≥ 80%, 126 nap)\n\n"
             "| Napok | Időszak | Cél | Nettó: lista / nagy és erős | Találat | 30%+ bukás | Cégek |\n|---|---|---|---|---|---|---|")
    for k, v in o["big_strong"].items():
        (sn, per, g), a, b = k.split("|"), v["list"], v["big"]
        L.append(f"| {'VIX-jel' if sn == 'signal' else 'minden nap'} | {per} | +{float(g):.0%} | {a['net']:+.2%} / {b['net']:+.2%} | {a['hit']:.1%} / {b['hit']:.1%} | {a['crash']:.1%} / {b['crash']:.1%} | {b['stocks']} |")
    L.append("\nA szabályt 24 változat közül a 2013–2020-as, VIX-jeles évek +10%-os eredménye alapján választottuk (research/big_strong.py); hibahatárok ott.")
    L.append("\n## A napi lista sorrendje: fundamentum szerint vagy volatilitás szerint (gyenge cégek nélkül, nettó / ügylet)\n\n"
             "| Napok | Időszak | Cél | Kiszállás | Első | Nettó: fundamentum / volatilitás | Bukás: fundamentum / volatilitás | Különbség [95%] |\n|---|---|---|---|---|---|---|---|")
    for k, v in o["ranking"].items():
        (sn, per, g, T, top), a, b, e = k.split("|"), v["fund"], v["vol"], v["diff_ci"]
        L.append(f"| {'VIX-jel' if sn == 'signal' else 'minden nap'} | {per} | +{float(g):.0%} | {T} nap | {top} | {a['net']:+.2%} / {b['net']:+.2%} | "
                 f"{a['miss_loss']:+.0%} / {b['miss_loss']:+.0%} | {e[0]:+.2%} [{e[1]:+.2%}, {e[2]:+.2%}] |")
    L.append("\nA sorrendet 6 rangsorolási mód közül a 2018–2020-as évek alapján választottuk; a 2021–2026-os sorok az ellenőrzés.")
    L.append("\n" + __doc__[__doc__.index("Korlátok:"):])
    REPORT.write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    main()
