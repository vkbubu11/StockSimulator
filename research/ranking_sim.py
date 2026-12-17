"""A program szimulációja TimesFM nélkül és azzal, a #9 eseteire -> data/ranking_sim.parquet. Előtte: python research/downside_cases.py
Minden jeles napi nagy és erős eset, és a kalibráláshoz naponta legfeljebb 10 véletlen eset a széles körből. Kb. 20 perc."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np
import pandas as pd
import tfm_bridge
from risk.competing import first_passage
from sim import HERE, MKT_TENORS, daily_variance, load_weights, tfm_curve
from strategy.config import StrategyConfig
from strategy.execution import target_multiple
from validation.splits import HOLDOUT_START

D = HERE / "data"


def reach(task):
    """A célár elérésének nyers szimulált esélye a döntés napjáig ismert árakból."""
    from scan import simulate_ticker
    try:
        price, _, sim = simulate_ticker(task)
        cfg = StrategyConfig()
        _, _, hit = first_passage(sim["high"], sim["low"], price * target_multiple(cfg) * (1 + cfg.fill_tolerance), 0.)
        return float((hit > 0).mean())
    except Exception:  # too short a history or a failed fit: no estimate for this case
        return np.nan


def main():
    d = pd.read_parquet(D / "downside_cases.parquet", columns=["day", "ticker", "deadline", "known", "signal", "strong"])
    d = d[d["signal"] & (d["deadline"] < HOLDOUT_START)]  # strong candidates also without a known outcome
    wide = d[~d["strong"] & d["known"]].sample(frac=1, random_state=0).groupby("day").head(10)
    d = pd.concat([d[d["strong"]], wide]).sort_values(["day", "ticker"]).reset_index(drop=True)
    P, macro, W = pd.read_parquet(D / "prices_all.parquet"), pd.read_parquet(D / "macro.parquet"), load_weights()
    P = P[P["Close"]["SPY"].notna()]
    C = P["Close"].astype(float)
    ctx = pd.concat([C["SPY"], macro[[c for c in [*MKT_TENORS, "^IRX"] if c in macro]].reindex(C.index)], axis=1)
    frames = [ctx.loc[r.day - pd.DateOffset(years=5):r.day].join(C[r.ticker]) for r in d.itertuples()]
    curves = [None] * len(d)
    if tfm_bridge.available() and "tfm" in W:
        ohlc = [P[f].astype(float) for f in ("Open", "High", "Low", "Close")]
        spy = daily_variance(*(x["SPY"] for x in ohlc))
        vix = (macro["^VIX"].reindex(C.index).ffill() / 100) ** 2 / 252
        idx, inputs, var = [], [], {}
        for i, r in enumerate(d.itertuples()):
            if r.ticker not in var:
                x = [f[r.ticker] for f in ohlc]
                var[r.ticker] = daily_variance(*x)[x[3].notna()]
            v = var[r.ticker].loc[:r.day]
            if len(v) >= tfm_bridge.CTX:
                idx.append(i)
                inputs.append(tfm_bridge.build_context(v.to_numpy(), vix.reindex(v.index).to_numpy(), spy.reindex(v.index).ffill().bfill().to_numpy()))
        cum = np.cumsum(tfm_bridge.forecast(*map(list, zip(*inputs)), timeout=7200), axis=1)
        for i, c in zip(idx, cum):
            curves[i] = tfm_curve(c, W["tfm"]["level"])
    with ProcessPoolExecutor(6) as ex:
        d["garch"] = list(ex.map(reach, [(t, f, W) for t, f in zip(d["ticker"], frames)], chunksize=20))
        d["tfm"] = list(ex.map(reach, [(t, f, W, c) if c else None for t, f, c in zip(d["ticker"], frames, curves)], chunksize=20))
    d[["day", "ticker", "garch", "tfm"]].to_parquet(D / "ranking_sim.parquet")
    print(len(d), d[["garch", "tfm"]].describe().round(3).to_string())


if __name__ == "__main__":
    main()
