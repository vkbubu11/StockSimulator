"""Risk of a 20% fall before the target (docs/metrics.md, section 4): inputs known at the decision close, and the compared models."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

# every input with the moment it becomes known; a larger value is not necessarily riskier
PRICE = {  # known at the close of the decision day, computed from that day's and earlier bars only
    "vol63": "volatilitás, 63 nap", "down_vol": "lefelé irányuló volatilitás, 63 nap", "down_share": "a lefelé irányuló rész aránya, 252 nap",
    "gap_vol": "éjszakai (nyitási) ugrások szórása, 126 nap", "gap_down": "−5% alatti nyitási rések száma, 252 nap", "worst_day": "legrosszabb nap, 252 nap",
    "beta": "piaci béta, 252 nap", "drawdown": "távolság a 252 napos csúcstól", "ret63": "63 napos hozam", "ret252": "252 napos hozam",
    "ret3y": "756 napos árváltozás", "turnover": "20 napos medián forgalom"}
FILED = {  # known from the day after the SEC filing that reports the quarter (column t = filing day)
    "issue": "részvényhígítás, 1 év", "burn": "készpénzégetés", "lev": "eladósodottság", "cash_mc": "készpénz / cégérték", "accr": "elhatárolások",
    "asset_g": "eszköznövekedés", "cop": "működési cash flow / eszközök", "roa_t": "éves ROA", "fscore": "F-pontszám", "mc": "cégérték", "rank": "fundamentális pontszám"}
FEATURES = [*PRICE, *FILED]
EPOCH = pd.Timestamp("1970-01-01")


def price_features(bars, market):
    """bars: Open, High, Low, Close, Volume per session; market: index closes. Row d uses nothing after d."""
    c, r = bars["Close"], np.log(bars["Close"]).diff()
    gap = np.log(bars["Open"] / c.shift())
    m = np.log(market).diff().reindex(bars.index).fillna(0)
    down, year = r.clip(upper=0) ** 2, np.sqrt(252)
    return pd.DataFrame({
        "vol63": r.rolling(63).std() * year, "down_vol": np.sqrt(down.rolling(63).mean()) * year,
        "down_share": down.rolling(252, min_periods=120).sum() / (r ** 2).rolling(252, min_periods=120).sum(),
        "gap_vol": gap.rolling(126, min_periods=60).std() * year, "gap_down": (gap < -.05).astype(float).rolling(252, min_periods=120).sum(),
        "worst_day": r.rolling(252, min_periods=120).min(),
        "beta": r.rolling(252, min_periods=120).cov(m) / m.rolling(252, min_periods=120).var(),
        "drawdown": c / c.rolling(252, min_periods=120).max() - 1, "ret63": c / c.shift(63) - 1, "ret252": c / c.shift(252) - 1,
        "ret3y": c / c.shift(756) - 1, "turnover": (c * bars["Volume"]).rolling(20).median()})


def attach_filed(cases, panel, max_age=40):
    """Latest monthly fundamentals of one company, at most max_age days old; refuses rows whose filing was not known by then."""
    p = panel.sort_values("date")
    if (p["date"] <= EPOCH + pd.to_timedelta(p["t"], unit="D")).any():
        raise ValueError("Fundamentals dated before their filing became known")
    p = p[["date", *FILED]].astype({"date": "datetime64[ns]"})
    return pd.merge_asof(cases.astype({"day": "datetime64[ns]"}).sort_values("day"), p, left_on="day", right_on="date",
                         tolerance=pd.Timedelta(days=max_age)).drop(columns="date")


def daily_ranks(cases):
    """Rank of every input among the companies of the same day, centred; a missing input is neutral (0)."""
    return (cases.groupby("day")[FEATURES].rank(pct=True) - .5).fillna(0.).astype("float32")


def models():
    return {"logisztikus regresszió": LogisticRegression(C=.01, max_iter=500),
            "döntési fák (GBM)": HistGradientBoostingClassifier(max_iter=150, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=500,
                                                                 l2_regularization=10, random_state=0)}


def at_coverage(cases, risk, keep):
    """Keep the `keep` share of each day's companies with the lowest risk (at least one; ties by ticker).
    missed = big losses among the kept, as a share of all big losses; false_alarm = dropped companies without a big loss, as a share of the dropped."""
    d = cases.assign(risk=np.asarray(risk)).sort_values(["day", "risk", "ticker"])
    kept = d.groupby("day").cumcount() < np.maximum(1, np.floor(keep * d.groupby("day")["ticker"].transform("size")))
    loss, out = d["loss"].astype(bool), ~kept
    return {"coverage": float(kept.mean()), "loss_kept": float(loss[kept].mean()), "missed": float((loss & kept).sum() / max(loss.sum(), 1)),
            "false_alarm": float((~loss & out).sum() / max(out.sum(), 1)), "failed_kept": float(d["failed"][kept].mean()), "kept": kept.reindex(cases.index)}
