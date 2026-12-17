"""Deterministic selection for one row per symbol at a single decision close."""
import numpy as np
import pandas as pd

from .config import StrategyConfig


def three_year_return(closes):
    """Use the same 756-session lag for a scan and an as-of historical slice."""
    if len(closes) <= 756:
        return pd.Series(np.nan, index=closes.columns)
    return closes.iloc[-1] / closes.iloc[-757].where(closes.iloc[-757] > 0) - 1


def company_mask(frame, cfg):
    keep = pd.Series(True, index=frame.index)
    for column, minimum in (("fund", cfg.min_fund_rank), ("mc", cfg.min_market_cap)):
        if minimum:
            keep &= np.isfinite(frame[column]) & (frame[column] >= minimum)
    if cfg.require_not_above_3y:
        keep &= np.isfinite(frame.ret3y) & (frame.ret3y <= 0)
    return keep.fillna(False)


def select_snapshot(frame, vix, spacs, cfg: StrategyConfig):
    """Return ordered rows and a ticker-indexed series of first exclusion reasons.

    A missing probability can only break a tie via ticker in fundamental mode.
    A missing SPAC registry is distinct from an explicitly empty registry.
    """
    t = frame.copy()
    if t.ticker.isna().any() or t.ticker.duplicated().any():
        raise ValueError("Expected one non-null row per ticker")
    t = t.reset_index(drop=True)
    for col in ("price", "dv20", "rv63", "fund", "mc", "ret3y", "p"):
        values = pd.to_numeric(t.get(col, np.nan), errors="coerce")
        t[col] = np.where(np.isfinite(values), values, np.nan)
    t.loc[~t.p.between(0, 1), "p"] = np.nan
    reason = pd.Series("", index=t.index, dtype=object)

    def reject(mask, code):
        reason.loc[reason.eq("") & mask] = code

    if pd.isna(vix) or not np.isfinite(vix):
        reject(True, "missing_vix")
    elif vix < cfg.min_vix:
        reject(True, "no_signal")
    reject(~(t.price.gt(0) & t.price.ge(cfg.min_price)), "price")
    reject(~t.rv63.ge(cfg.min_volatility), "volatility")
    reject(~t.dv20.ge(cfg.min_daily_turnover), "turnover")
    if cfg.exclude_spacs:
        if spacs is None:
            reject(True, "missing_spac_registry")
        else:
            reject(t.ticker.isin(spacs), "spac")
    reject(~company_mask(t, cfg), "company")
    if cfg.ranking == "probability":
        reject(t.p.isna(), "missing_probability")
        keys = ["p", "ticker"]
    elif cfg.ranking == "fund_then_ticker":
        keys = ["fund", "ticker"]
    else:
        keys = ["fund", "p", "ticker"]
    ranked = t.loc[reason.eq("")].sort_values(keys, ascending=[False] * (len(keys)-1) + [True])
    reason.loc[ranked.index[cfg.top_n:]] = "outside_top"
    reason.index = t.ticker
    return ranked.head(cfg.top_n).reset_index(drop=True), reason[reason.ne("")].sort_index()
