"""Models that estimate whether a purchase reaches the net +10% within six months (#34). Inputs are known at the decision close."""
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

INPUTS = ["rv", "log_dv", "dd", "rank", "no_rank", "vix", "ret3y", "log_mc", "no_mc"]
SETTINGS = {"logistic": dict(C=.1, max_iter=1000), "trees": dict(max_iter=200, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=400, l2_regularization=10, random_state=0)}


def design(cases):
    """Model inputs; a missing fundamental score or market value gets its own flag (old years have neither), the value a fixed filler."""
    return pd.DataFrame({"rv": cases["rv"], "log_dv": np.log(cases["dv"]), "dd": cases["dd"], "rank": cases["rank"].fillna(-1.), "no_rank": cases["rank"].isna().astype(float),
                         "vix": cases["vix"], "ret3y": cases["ret3y"].clip(-1, 10), "log_mc": np.log(cases["mc"].where(cases["mc"] > 0)).fillna(0.), "no_mc": cases["mc"].isna().astype(float)})[INPUTS]


def build(kind):
    if kind == "logistic":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(**SETTINGS[kind]))
    return HistGradientBoostingClassifier(**SETTINGS[kind])


def fit(kind, cases, reached, weight=None):
    return build(kind).fit(design(cases), np.asarray(reached, int), **({"sample_weight": weight} if kind == "trees" else {"logisticregression__sample_weight": weight}))


def score(model, cases):
    return model.predict_proba(design(cases))[:, 1]


def save(model, path):
    joblib.dump({"inputs": INPUTS, "model": model}, path)


def load(path):
    stored = joblib.load(path)
    if stored["inputs"] != INPUTS:
        raise ValueError("The saved model expects other inputs")
    return stored["model"]
