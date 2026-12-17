"""Chance that a company reaches the target, learned from earlier cases only, and the threshold below which nothing is bought (#9)."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from validation.calibration import day_picks, platt

INPUTS = ["strong", "not_above_3y", "rank", "log_mc", "vol63", "vix"]  # all known at the decision close


def inputs(cases):
    return pd.DataFrame({"strong": cases["strong"].astype(float), "not_above_3y": (cases["ret3y"] <= 0).astype(float), "rank": cases["rank"].fillna(0.),
                         "log_mc": np.log(cases["mc"]), "vol63": cases["vol63"], "vix": cases["vix"]})[INPUTS]


def day_weight(cases):
    """Every decision day counts the same, however many candidates it had."""
    return (1 / cases.groupby("day")["ticker"].transform("size")).to_numpy()


def group(cases):
    return np.where(cases["strong"], np.where(cases["ret3y"] <= 0, 2, 1), 0)


def group_rate(past, new, prior=20.):
    """Frequency of success in the same company group, pulled towards the wide group by `prior` pseudo-cases per group (cases weighted by day)."""
    w, y, g = day_weight(past), ~past["failed"].to_numpy(bool), group(past)
    scale = len(w) / w.sum()  # weights back to the scale of cases
    base = float(((w * y).sum() * scale + 1) / (len(w) + 2))  # never exactly 0 or 1
    rate = {k: ((w * y)[g == k].sum() * scale + prior * base) / (w[g == k].sum() * scale + prior) for k in (0, 1, 2)}
    return np.array([rate[k] for k in group(new)])


def logistic(train, calibration, new):
    """Logistic regression on the training block, turned into a probability on the calibration block."""
    m = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=500))
    m.fit(inputs(train), ~train["failed"].to_numpy(bool), logisticregression__sample_weight=day_weight(train) * len(train) / day_weight(train).sum())
    score = lambda c: m.predict_proba(inputs(c))[:, 1]
    return platt(score(calibration), ~calibration["failed"], day_weight(calibration))(score(new))


def choose_threshold(past, p, goal=.95, grid=(.8, .85, .9, .925, .95, .975), min_days=20):
    """Lowest threshold whose earlier daily picks reached the target at least `goal` of the time; without evidence for any: None (buy nothing).
    past holds every earlier candidate: a pick with an unknown outcome is no evidence, but it is not replaced by the second best either."""
    for t in grid:
        picks = day_picks(past, p, t)
        picks = picks[picks["known"]]
        if len(picks) >= min_days and (~picks["failed"]).mean() >= goal:
            return t
    return None
