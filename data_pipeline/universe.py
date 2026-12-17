"""Signal eligibility uses close-of-session information only."""
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

FIELDS = ["Open", "High", "Low", "Close", "Volume"]
STATES = {"member", "excluded", "delisted", "bankrupt"}


def read_events(path):
    events = pd.read_csv(path, keep_default_na=False, dtype=str)
    for col in ("effective", "known"):
        events[col] = pd.to_datetime(events[col], format="%Y-%m-%d", errors="raise")
        if events[col].isna().any():
            raise ValueError(col)
    if not events.state.isin(STATES).all() or events.ticker.str.strip().eq("").any():
        raise ValueError("Invalid membership event")
    if events.duplicated(["ticker", "effective", "known"]).any():
        raise ValueError("Ambiguous membership event")
    return dict(tuple(events.groupby("ticker")))


def membership(days, events):
    # Later effective events supersede late corrections to earlier events.
    state = np.full(len(days), "unknown", dtype=object)
    if events is not None:
        for event in events.sort_values(["effective", "known"]).itertuples():
            state[days >= max(event.effective, event.known)] = event.state
    return state


def cases(ticker, prices, signals, events=None, scores=None, *, tolerance=0.0025):
    """signals is a boolean mask on a complete exchange calendar, including follow-up."""
    days = signals.index
    if not days.is_unique or not days.is_monotonic_increasing:
        raise ValueError("Expected unique, ordered sessions")
    x = prices[FIELDS].reindex(days).astype(float)
    valid = (np.isfinite(x) & (x > 0)).all(axis=1)
    x.loc[~valid] = np.nan
    rv = np.log(x.Close).diff().rolling(63).std() * np.sqrt(252)
    dv = (x.Close * x.Volume).rolling(20).median()
    i = np.flatnonzero(signals & (rv > .05) & (dv >= 1e6))
    if not len(i):
        return pd.DataFrame()
    state = membership(days, events)
    out = pd.DataFrame(dict(day=days[i], ticker=ticker, membership=state[i],
                            rv=rv.iloc[i].values, dv=dv.iloc[i].values,
                            dd=(x.Close / x.Close.rolling(252, min_periods=100).max() - 1).iloc[i].values))
    out["rank"] = np.nan
    if scores is not None:
        ranks = scores.set_index("date")["rank"].sort_index()
        out["rank"] = ranks.reindex(days[i], method="ffill", tolerance=pd.Timedelta(days=40)).values

    def future(values, fill=np.nan):
        padded = np.pad(np.asarray(values), (0, 252), constant_values=fill)
        return sliding_window_view(padded, 252)[i + 1]

    # Outcome information below this point never changes the signal rows.
    terminal = np.zeros(len(days), dtype=bool)
    reason = {}
    if events is not None:
        for event in events.itertuples():
            if event.state in ("bankrupt", "delisted") and event.known <= days[-1]:
                j = days.searchsorted(event.effective)
                if j < len(days):
                    terminal[j] = True
                    reason[j] = event.state
    stop = future(terminal, False)
    # Compare consecutive available closes, including jumps across a gap.
    jumps = x.Close.div(x.Close.ffill().shift()).gt(10)
    breaks = future(jumps.to_numpy(), False)
    bars = future(valid.to_numpy(), False)
    halted = np.logical_or.accumulate(stop | breaks, axis=1)
    observed = bars & ~halted & bars[:, :1]
    elapsed = np.minimum(len(days) - i - 1, 252)
    length = observed.sum(axis=1)
    out["sessions_observed"] = length
    out["mature_126"] = elapsed >= 126
    out["price_break"] = breaks[:, :126].any(axis=1)
    out["gap_126"] = (~bars[:, :126] & np.maximum.accumulate(
        bars[:, :126][:, ::-1], axis=1)[:, ::-1]).any(axis=1) & bars[:, 0]
    out["followup"] = np.select(
        [elapsed == 0, ~bars[:, 0], stop.any(axis=1), breaks.any(axis=1),
         elapsed < 252, ~bars[:, -1], length < 252],
        ["pending", "missing_entry", "terminal", "price_break",
         "pending", "missing", "gap"], default="complete")
    for row in np.flatnonzero(stop.any(axis=1) & bars[:, 0]):
        out.loc[row, "followup"] = reason[i[row] + 1 + stop[row].argmax()]
    out["terminal_126"] = [
        reason[k + 1 + row.argmax()] if row.any() else ""
        for k, row in zip(i, stop[:, :126])
    ]
    entry = future(x.Open)[:, 0]
    high = future(x.High)
    out["mae"] = np.where(observed[:, :126].all(axis=1),
                          future(x.Low)[:, :126].min(axis=1) / entry - 1, np.nan)
    for gain in (5, 10, 15, 20, 30):
        hit = observed & (high >= (entry * (1 + gain / 100) * (1 + tolerance))[:, None])
        out[f"f{gain}"] = np.where(hit.any(axis=1), hit.argmax(axis=1) + 1,
                                  np.where(observed[:, -1], 999, np.nan))
    close = future(x.Close)
    for horizon in (21, 63, 126, 252):
        out[f"e{horizon}"] = np.where(observed[:, horizon - 1], close[:, horizon - 1] / entry - 1, np.nan)
    return out


def summary(rows):
    return {
        "signals": len(rows),
        "membership": rows.membership.value_counts().to_dict(),
        "followup_252": rows.followup.value_counts().to_dict(),
        "pending_126": int((~rows.mature_126).sum()),
        "price_break_126": int(rows.price_break.sum()),
        "gap_126": int(rows.gap_126.sum()),
        "incomplete_126": int(rows.e126.isna().sum()),
        "unknown_target10_126": int((rows.e126.isna() & rows.f10.isna()).sum()),
        "terminal_126": rows.terminal_126[rows.terminal_126 != ""].value_counts().to_dict(),
    }
