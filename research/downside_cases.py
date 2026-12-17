"""A #7 és #8 közös esetei -> data/downside_cases.parquet. 2013 óta, minden VIX-jeles nap és minden ötödik nap; volatilitás ≥ 50%,
forgalom ≥ 5M USD, cégérték ≥ 300M USD. Kimenet: strategy.execution.evaluate_trade a közös alapbeállítással, minden jelöltre.
A döntés napján ismert teljes jelöltlista megmarad; known = False, ha a kimenet később ismeretlennek bizonyult (nem érett, hiányzó belépés, hibás árugrás). mature = False: még nyitott eset, a #8 cenzorált becslése használja."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
from risk.competing import AMBIGUOUS, LOSS, NONE, TARGET, first_passage
from risk.downside import attach_filed, price_features
from sim import HERE
from strategy.config import StrategyConfig
from strategy.execution import evaluate_trade, target_multiple
from validation.splits import HOLDOUT_START, complete_sessions

D, F = HERE / "data", ["Open", "High", "Low", "Close", "Volume"]


def main():
    P, macro, panel = pd.read_parquet(D / "prices_all.parquet"), pd.read_parquet(D / "macro.parquet"), pd.read_parquet(D / "fund_panel.parquet")
    P = P.loc[P.index < HOLDOUT_START]
    cal = complete_sessions(P["Close"].drop(columns=["SPY", "^VIX"], errors="ignore"))
    cal = cal[cal.isin(macro.index)]
    full, vix, cfg = cal.union(pd.bdate_range(cal[-1] + pd.Timedelta(days=1), periods=200)), macro["^VIX"].reindex(cal).ffill(), StrategyConfig()
    pick = cal[((vix >= cfg.min_vix) | (np.arange(len(cal)) % 5 == 0)).to_numpy() & (cal >= "2013-01-01")]
    names = pd.read_csv(D / "nasdaq.csv", keep_default_na=False)
    spac = set(names.loc[names["Name"].str.contains("Acquisition|Merger Corp", case=False), "Symbol"])
    parts, skipped = [], {"árugrás": 0, "nem érett": 0, "hiányzó belépés": 0}
    for ticker, g in panel.groupby("ticker"):
        if ticker in spac or ticker not in P["Close"]:
            continue
        x = P.xs(ticker, axis=1, level=1)[F].astype(float).reindex(cal).dropna()
        x = x[(x > 0).all(axis=1)]
        f = price_features(x, macro["^GSPC"].ffill())
        z = f[f.index.isin(pick) & (f["vol63"] >= .5) & (f["turnover"] >= 5e6)].rename_axis("day").reset_index()
        z = attach_filed(z, g)
        z = z[z["mc"] >= 3e8].reset_index(drop=True)
        if z.empty:
            continue
        y = x.reindex(cal)
        O, H, L = (y[k].to_numpy() for k in F[:3])
        bars, jump, out, known, extra = list(zip(x.index, *(x[k] for k in F[:4]))), x.index[x["Close"] > 10 * x["Close"].shift()], [], [], []
        for day in z["day"]:
            i, k = cal.get_loc(day), x.index.searchsorted(day, side="right")
            t = evaluate_trade(bars[k:k + 135], day, full[i:i + 150], cal[-1], cfg)
            end = t["exit_day"] if t["exit_day"] is not None else t["deadline"]
            why = "nem érett" if not t["mature"] else "hiányzó belépés" if t["raw"] == "missing_entry" else "árugrás" if ((jump > day) & (jump <= end)).any() else None
            if why:
                skipped[why] += 1
            known.append(why is None)
            e, n = i + 1, int(min(full.get_loc(t["deadline"]), len(cal) - 1)) - i  # n = observed sessions
            n = n if n > 0 and O[e] > 0 else 0  # no entry yet
            ev, tm, hit = ((v[0] for v in first_passage(H[e:e + n], L[e:e + n], O[e] * target_multiple(cfg) * (1 + cfg.fill_tolerance), O[e] * .8 * (1 + 1e-12), O[e:e + n]))
                           if n else (NONE, 0, 0))
            if t["raw"] == "delisted" and ev == NONE:
                ev, tm = LOSS, n
            if t["mature"] and why is None and t["raw"] != "delisted":
                assert (ev, hit > 0) == ({"target_first": TARGET, "loss_first": LOSS, "ambiguous": AMBIGUOUS, "neither": NONE}[t["first"][2]], t["raw"] == "target"), (ticker, day)
            extra.append((t["mature"], ev, tm if ev != NONE else n, hit, n))
            out.append((t["deadline"], end, t["raw"], *t["first"], t["net"], t["held_drop"], int(full.get_loc(end)) - i))
        o = pd.DataFrame(out, columns=["deadline", "exit_day", "raw", "first10", "first15", "first20", "net", "held_drop", "sessions"])
        o[["mature", "event", "event_time", "target_time", "observed"]] = extra
        parts.append(pd.concat([z, o], axis=1).assign(ticker=ticker, known=known))
    d = pd.concat(parts, ignore_index=True)
    d["failed"], d["loss"], d["ambiguous"] = d["raw"] != "target", d["first20"] == "loss_first", d["first20"] == "ambiguous"
    d["signal"] = d["day"].map(vix) >= cfg.min_vix
    d["strong"] = (d["rank"] >= cfg.min_fund_rank) & (d["mc"] >= cfg.min_market_cap) & (d["vol63"] >= cfg.min_volatility)
    d = d.astype({"mature": bool, **{k: int for k in ("event", "event_time", "target_time", "observed")}})
    d.to_parquet(D / "downside_cases.parquet")
    print("delisted:", int((d["raw"] == "delisted").sum()))
    k = d[d["known"]]
    print(len(d), d["ticker"].nunique(), skipped, "ambiguous", int(k["ambiguous"].sum()), k.groupby(["signal", "strong"])[["loss", "failed"]].agg(["mean", "size"]).round(3).to_string())


if __name__ == "__main__":
    main()
