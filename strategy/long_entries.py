"""Két napi zárásos long belépési szabály (#78): visszahúzódás emelkedő trendben, és forgalommal megerősített kitörés.

Every input is known at the close of the decision day; the purchase is at the next open. The rules only choose entries: who is
eligible, the costs and the exit are the caller's and must be the same for every strategy compared. Research only, not the frozen rule."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

LOOKBACKS = (63, 126, 252)
COLUMNS = ["close", "sma50", "sma200", "depth", "volume_ratio", "vol63", "turnover", *(f"high{n}" for n in LOOKBACKS)]


@dataclass(frozen=True)
class Pullback:
    min_depth: float  # fall from the highest close of the last 20 sessions
    min_vol: float = 0.


@dataclass(frozen=True)
class Breakout:
    lookback: int  # close above every close of this many earlier sessions
    min_ratio: float  # today's volume / average of the 20 sessions before it
    min_vol: float = 0.


def features(bars):
    """Daily inputs of one stock from its Close and Volume, each row using only that session and earlier ones."""
    c, v = bars["Close"], bars["Volume"]
    f = pd.DataFrame({"close": c, "sma50": c.rolling(50).mean(), "sma200": c.rolling(200).mean(), "depth": 1 - c / c.rolling(20).max(),
                      "volume_ratio": v / v.shift().rolling(20).mean(), "vol63": np.log(c).diff().rolling(63).std() * np.sqrt(252),
                      "turnover": (c * v).rolling(20).median()})
    for n in LOOKBACKS:
        f[f"high{n}"] = c.shift().rolling(n).max()
    return f.replace([np.inf, -np.inf], np.nan)


def score(frame, rule):
    """Higher is better, NaN where the rule gives no signal. A missing input never gives a signal."""
    vol = frame["vol63"] >= rule.min_vol
    if isinstance(rule, Pullback):  # depth in units of the stock's own usual 20-day move
        ok = vol & (frame["close"] > frame["sma200"]) & (frame["sma50"] > frame["sma200"]) & (frame["depth"] >= rule.min_depth)
        value = frame["depth"] / (frame["vol63"] * np.sqrt(20 / 252))
    else:
        ok = vol & (frame["close"] > frame[f"high{rule.lookback}"]) & (frame["volume_ratio"] >= rule.min_ratio)
        value = frame["volume_ratio"]
    return value.where(ok)


def reason(row, rule):
    pct = lambda x: f"{100 * x:.1f}%".replace(".", ",")
    if isinstance(rule, Pullback):
        return (f"Emelkedő trendben visszahúzódott: a záróár {pct(row['depth'])}-kal van a 20 napos csúcs alatt, "
                f"de {pct(row['close'] / row['sma200'] - 1)}-kal a 200 napos átlag fölött.")
    return (f"Kitörés: a záróár magasabb az előző {rule.lookback} tőzsdenap minden záróáránál, "
            f"a forgalom a szokásos {row['volume_ratio']:.1f}-szerese.".replace(".", ",", 1))


def signals(day, frame, rule):
    """Ranked signals of one close: frame has one row per eligible ticker with COLUMNS. Ties go to the earlier ticker."""
    s = score(frame, rule)
    t = frame.assign(score=s)[s.notna()].sort_values(["score", "ticker"], ascending=[False, True])
    return pd.DataFrame({"day": pd.Timestamp(day), "ticker": t["ticker"], "score": t["score"],
                         "reason": [reason(r, rule) for _, r in t.iterrows()]}).reset_index(drop=True)
