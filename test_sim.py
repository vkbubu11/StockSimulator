import numpy as np
import pandas as pd

from backtest import apply, platt_fit, reliability, scheme_weights, walk_forward
from scan import GRID, scan_ticker
from selective import cp_upper, sgr_threshold
from stack import G_EDGES, best_verdicts, cell_verdicts, guaranteed_verdicts, verdict_thresholds
from calibrate import news_at, pooled_ols, shrink, vrp_measure
from sim import (EVENT_COLS, DTC_CENTER, classify_insiders, insider_at, short_at, factor_fit, find_verdict, vol_bucket, HAR_LAGS, daily_variance, har_curve, har_features, har_fit, har_targets, FEATURES, TECH, analyst_at, calibrate_prob, earnings_rows, scale_vols, surprise_at, target_probs, const_vol, custom_events, fit_garch, garch_expected, implied_total_var, indicators,
                 macro_events, news_sentiment, parse_news, parse_research, simulate, simulate_full, trading_days)


def test_simulate():
    paths, touch, end = simulate(100, 105, 10, 0.0, const_vol(1e-9), n=100)
    assert np.allclose(paths, 100, atol=1e-3) and touch == 0 and end == 0
    _, t1, _ = simulate(100, 105, 60, 0.1 / 252, const_vol(0.02))
    _, t2, _ = simulate(100, 115, 60, 0.1 / 252, const_vol(0.02))
    assert 0 < t2 < t1 < 1
    _, t3, _ = simulate(100, 115, 60, 0.0, const_vol(0.02), [(10, 0.5, 0, False)])  # big certain jump always touches
    assert t3 == 1
    _, below, _ = simulate(100, 90, 60, 0.0, const_vol(0.02))
    assert 0 < below < 1
    # market jump reaches the stock through beta: beta 0 -> no effect, beta 1 -> always touches
    _, none, _ = simulate(100, 130, 20, 0.0, const_vol(1e-6), [(5, 0.5, 0, True)], market=const_vol(1e-6), beta=0.0)
    _, full, _ = simulate(100, 130, 20, 0.0, const_vol(1e-6), [(5, 0.5, 0, True)], market=const_vol(1e-6), beta=1.0)
    assert none == 0 and full == 1


def test_garch_and_fat_tails():
    rng = np.random.default_rng(1)
    r = pd.Series(rng.standard_t(4, 1500) * 0.01 / np.sqrt(2))
    g = fit_garch(r)
    assert g["nu"] < 15 and 0 < g["h1"] < 1e-3  # recovers fat tails and a sane daily variance
    e = garch_expected(g, 50)
    assert len(e) == 50 and np.all(e > 0)
    paths, _, _ = simulate(100, 120, 60, 0.0, g, n=4000)
    lr = np.log(paths[:, -1] / 100)
    kurt = ((lr - lr.mean()) ** 4).mean() / lr.var() ** 2
    assert kurt > 3  # heavier tails than normal


def test_trading_days():
    d = trading_days("2026-12-21", "2027-01-08")
    assert pd.Timestamp("2026-12-25") not in d and pd.Timestamp("2027-01-01") not in d
    assert pd.Timestamp("2026-12-24") in d
    assert pd.Timestamp("2027-03-26") not in trading_days("2027-03-22", "2027-03-31")  # Good Friday 2027


def test_implied_var_and_events():
    curve = [(10, 0.2), (40, 0.3)]
    assert np.isclose(implied_total_var(curve, 10), 0.04 * 10 / 252)
    assert np.isclose(implied_total_var(curve, 80), 0.09 * 80 / 252)  # flat beyond the last expiry
    mid = implied_total_var(curve, 25)
    assert 0.04 * 25 / 252 < mid < 0.09 * 25 / 252
    today, end = pd.Timestamp("2026-12-11"), pd.Timestamp("2027-03-12")
    m = macro_events(today, end, {"FOMC kamatdöntés": 0.005})
    assert len(m) > 5 and m["Piaci"].all() and (m["Dátum"] > today).all()
    assert m.loc[m["Esemény"] == "FOMC kamatdöntés", "Ugrás szórás"].eq(0.005).all()
    own = custom_events([{"Dátum": "2027-01-15", "Név": "x", "Várható hatás %": 5, "Bizonytalanság %": None},
                         {"Dátum": "2030-01-01", "Név": "out", "Várható hatás %": 5, "Bizonytalanság %": 1}], today, end)
    assert len(own) == 1 and np.isclose(own["Ugrás átlag"].iloc[0], np.log(1.05)) and own["Ugrás szórás"].iloc[0] == 0


def test_indicators():
    up = pd.Series(np.linspace(50, 150, 300))
    tilt, df = indicators(up, {f: 0.01 for f in FEATURES})
    assert df.set_index("Mutató").loc[TECH["rev21"], "Jelzés"] > 0 and df.set_index("Mutató").loc[TECH["vol63"], "Jelzés"] >= 0
    assert tilt > 0 and len(df) == len(TECH)
    short, _ = indicators(up.iloc[:30], {f: 0.01 for f in FEATURES})  # too short for SMA200: must not crash
    assert np.isfinite(short)


def test_calibration_math():
    rng = np.random.default_rng(0)
    idx = pd.MultiIndex.from_product([pd.date_range("2015-01-01", periods=120, freq="ME"), range(40)])
    X = pd.DataFrame(rng.choice([-1.0, 0.0, 1.0], (len(idx), len(FEATURES))), index=idx, columns=list(FEATURES))
    data = X.assign(y=0.3 * X["mom"] + rng.normal(0, 0.5, len(idx)))
    b, t = pooled_ols(data)
    w = dict(zip(FEATURES, shrink(b, t)))
    assert abs(w["mom"] - 0.3) < 0.05 and t[list(FEATURES).index("mom")] > 5  # real effect found
    assert all(abs(w[f]) < 0.03 for f in FEATURES if f != "mom")             # noise shrunk toward zero


def test_analyst_and_surprise_no_lookahead():
    ud = pd.DataFrame({"Firm": ["A", "B", "A", "C"], "Action": ["up", "down", "up", "up"],
                       "currentPriceTarget": [100.0, 120.0, 130.0, 500.0], "priorPriceTarget": [90.0, 125.0, 100.0, 0.0]},
                      index=pd.to_datetime(["2024-01-01", "2024-03-01", "2024-03-10", "2024-06-01"]))
    a = analyst_at(ud, pd.Timestamp("2024-03-15"), 100.0)
    assert np.isclose(a["target_up"], 0.25)          # latest per firm: A 130, B 120 -> 125; C is in the future
    assert a["target_rev"] == 0 and a["rating_rev"] == 1 / 3  # March: A raised, B lowered; 90 days: 2 up, 1 down
    ed = pd.DataFrame({"Reported EPS": [1.0, 1.1, np.nan], "Surprise(%)": [10.0, -80.0, np.nan]},
                      index=pd.to_datetime(["2024-01-25", "2024-04-25", "2024-07-25"]))
    assert surprise_at(ed, pd.Timestamp("2024-04-25")) == 0.10  # same-day report is not known yet
    assert surprise_at(ed, pd.Timestamp("2024-04-26")) == -0.5  # clipped
    assert surprise_at(ed, pd.Timestamp("2024-09-01")) == 0.0   # older than 91 days


def test_news_at():
    g = pd.DataFrame({"n": [2, 1], "sent_sum": [1.0, -1.0]}, index=pd.to_datetime(["2024-01-01", "2024-01-08"]))
    assert np.isnan(news_at(g, pd.Timestamp("2024-01-01")))      # only news strictly before the date counts
    v = news_at(g, pd.Timestamp("2024-01-09"))
    k1, k2 = np.exp(-8 / 7), np.exp(-1 / 7)
    assert np.isclose(v, (k1 * 1.0 - k2) / (k1 * 2 + k2))


def test_target_probs_and_scaling():
    paths = np.array([[101, 106, 103], [99, 98, 97], [104, 103, 107]], float)
    curve, end = target_probs(paths, 100, 105)
    assert np.allclose(curve, [0, 1 / 3, 2 / 3]) and end == 1 / 3  # hit curve never decreases
    curve, end = target_probs(paths, 100, 98)
    assert np.allclose(curve, [0, 1 / 3, 1 / 3]) and end == 1 / 3
    # vol scaling makes the expected cumulative variance follow the (premium-corrected) implied curve
    gm, gi = const_vol(0.01), const_vol(0.01)
    ev = pd.DataFrame(columns=EVENT_COLS + ["Nap"])
    scale_vols(gm, gi, ev, 63, [(21, 0.2), (63, 0.2)], [(21, 0.3)], {"market": {"21": 0.8, "63": 0.8}, "stock": 0.9}, 1.0, 0.0)
    assert np.isclose((gm["c"] * 1e-4).sum(), 0.8 * 0.04 * 63 / 252)
    assert np.isclose((gm["c"] * 1e-4).sum() + (gi["c"] * 1e-4).sum(), 0.9 * 0.09 * 63 / 252)


def test_intraday_simulation():
    g = const_vol(0.02)
    sim = simulate_full(100, 60, 0.0, g, [(10, 0.0, 0.05, False)], n=3000, intraday={"overnight": 0.4, "bridge": 0.6})
    c, h, l = sim["close"], sim["high"], sim["low"]
    assert (h >= c - 1e-9).all() and (l <= c + 1e-9).all() and (h >= l).all()
    _, p_close, _ = simulate(100, 110, 60, 0.0, g, n=3000)
    _, p_intra, _ = simulate(100, 110, 60, 0.0, g, n=3000, intraday={"overnight": 0.4, "bridge": 0.6})
    assert p_intra > p_close  # touching intraday is easier than closing beyond the target
    # all variance overnight and none in the session: open == close, so the day's range collapses to the close
    sim0 = simulate_full(100, 20, 0.0, g, n=500, intraday={"overnight": 1.0, "bridge": 0.0})
    assert np.allclose(sim0["high"], sim0["close"]) and np.allclose(sim0["low"], sim0["close"])


def test_walk_forward_no_lookahead():
    ref = pd.Timestamp("2024-01-01")
    d = pd.to_datetime(["2023-01-01", "2020-01-01", "2016-01-01"])
    assert np.allclose(scheme_weights(d, ref, None), 1)
    assert list(scheme_weights(d, ref, 3)) == [1.0, 0.0, 0.0]  # 2020 is 4 years back
    assert np.isclose(scheme_weights(d, ref, -2)[0], 0.5 ** (365 / 365.25 / 2))
    rng = np.random.default_rng(5)
    dates = pd.to_datetime(rng.integers(pd.Timestamp("2013-01-01").value, pd.Timestamp("2024-12-31").value, 30000))
    p = rng.uniform(0.05, 0.95, len(dates))
    A = pd.DataFrame({"date": dates, "h": 252, "p_touch": p, "y_touch": (rng.uniform(size=len(p)) < p).astype(int)})
    A["resolved"] = A["date"] + pd.Timedelta(days=370)
    wf = walk_forward(A, "touch", None)
    assert wf["date"].min() >= pd.Timestamp("2018-01-01")
    assert abs(wf["p_cal"].mean() - wf["p_touch"].mean()) < 0.02  # already calibrated input stays put


def test_har():
    idx = pd.bdate_range("2015-01-01", periods=1500)
    rng = np.random.default_rng(2)
    sig = 0.01 * np.exp(0.5 * np.sin(np.arange(len(idx)) / 60))  # slowly moving volatility
    c = pd.Series(100 * np.exp(np.cumsum(sig * rng.standard_normal(len(idx)))), index=idx)
    o = c.shift(1).fillna(100) * np.exp(0.5 * sig * rng.standard_normal(len(idx)))
    h, l = np.maximum(o, c) * 1.002, np.minimum(o, c) / 1.002
    v = daily_variance(o, h, l, c)
    assert v.iloc[1:].gt(0).all() and np.isnan(v.iloc[0])  # day one has no previous close
    f = har_features(v)
    rows = pd.concat([f.assign(y=har_targets(c, T), T=T) for T in (21, 63)]).dropna()
    m = har_fit(rows)
    assert set(m) == {"21", "63"} and sum(m["21"]["coef"][1:]) > 0.5  # volatility is persistent
    curve = har_curve(m, f.iloc[-1])
    assert [T for T, _ in curve] == [21, 63] and all(0.05 < vol < 0.5 for _, vol in curve)
    assert har_curve(m, None) == [] and har_curve({}, f.iloc[-1]) == []


def test_verdict_thresholds():
    rng = np.random.default_rng(4)
    p = rng.uniform(0, 1, 50000)
    y = (rng.uniform(size=p.size) < p).astype(int)  # perfectly calibrated forecasts
    v = verdict_thresholds(p, y)
    assert 0.79 <= v["yes_from"] <= 0.81 and 0.19 <= v["no_until"] <= 0.21  # hit rate over [t, 1] is (1 + t) / 2
    assert v["yes_correct"] >= 0.9 and v["no_correct"] >= 0.9 and v["covered_correct"] >= 0.9
    none = verdict_thresholds(np.full(1000, 0.5), rng.integers(0, 2, 1000))
    assert none["yes_from"] is None and none["no_until"] is None and none["coverage"] == 0


def test_cell_verdicts_validated_on_later_years():
    rng = np.random.default_rng(6)
    n = 60000
    df = pd.DataFrame({"date": pd.to_datetime(rng.integers(pd.Timestamp("2018-01-01").value, pd.Timestamp("2026-06-01").value, n)),
                       "h": rng.choice([21, 63, 126, 252], n), "rv": rng.uniform(0.15, 1.2, n), "p": rng.uniform(0, 1, n)})
    df["y"] = (rng.uniform(size=n) < df["p"]).astype(int)
    v = cell_verdicts(df, "p", "y")
    assert len(v["cells"]) == 18 and v["val_correct"] >= 0.9 and v["val_coverage"] > 0.15  # 6 horizons x 3 vol groups
    # in the later years the "yes" answers stop coming true: the check must switch that side off
    late = df["date"] >= pd.Timestamp("2023-01-01")
    bad = df.assign(y=np.where(late & (df["p"] > 0.6), 0, df["y"]))
    vb = cell_verdicts(bad, "p", "y")
    assert all(c["yes_from"] is None for c in vb["cells"].values()) and vb["val_correct"] >= 0.9
    assert vol_bucket(0.1, v["vol_cuts"]) == 0 and vol_bucket(5.0, v["vol_cuts"]) == 2
    f = find_verdict(v, 70, 0.5)
    assert f["h"] == 63 and f["bucket"] in (0, 1, 2) and find_verdict(None, 70, 0.5) is None
    assert find_verdict(v, 7, 0.5)["h"] == 5 and find_verdict(v, 8, 0.5)["h"] == 10  # 1-2 week questions


def test_scan_ticker():
    idx = pd.bdate_range("2024-01-01", periods=400)
    rng = np.random.default_rng(8)
    walk = lambda s: 100 * np.exp(np.cumsum(rng.normal(0, s, len(idx))))
    df = pd.DataFrame({"XYZ": walk(0.03), "SPY": walk(0.01), "^VIX": 20.0, "^VIX3M": 21.0, "^VIX6M": 22.0,
                       "^VIX1Y": 23.0, "^IRX": 4.0}, index=idx)
    W = {"macro": {}, "vrp": {}, "erp": 0.045, "weights": {}, "intraday": {"overnight": 0.35, "bridge": 0.65}}
    rows, reason, _ = scan_ticker(("XYZ", df, W))
    assert reason is None
    assert [r[3] for r in rows] == [21, 63, 126]
    for r in rows:
        probs = np.array(r[4:])
        assert len(probs) == len(GRID) and np.all(np.diff(probs) <= 1e-12)  # a bigger gain is never more likely
    assert rows[0][4 + 9] < rows[2][4 + 9]  # +10% is likelier over 6 months than over 1 month
    assert scan_ticker(("XYZ", df.iloc[:100], W))[:2] == (None, "short")  # too little history
    hi, *_ = scan_ticker(("XYZ", df, W, [(21, 0.9), (126, 0.9)]))  # a high TimesFM volatility curve widens the spread
    assert hi[0][4 + 29] > rows[0][4 + 29]  # +30% in a month
    from sim import tfm_curve, tfm_curves
    assert tfm_curves(None, ["XYZ"], {"backtest": {"use_tfm": False}}) == {}  # not chosen -> GARCH, no model load
    c = tfm_curve(np.cumsum(np.full(252, 0.02 ** 2)), {"21": 1.0, "252": 1.0})
    assert abs(dict(c)[63] - 0.02 * np.sqrt(252)) < 1e-9


def test_factor_fit_without_common_history():
    idx = pd.bdate_range("2024-01-01", periods=300)
    rng = np.random.default_rng(0)
    r = pd.DataFrame({"X": np.r_[np.full(290, np.nan), rng.normal(0, .02, 10)], "SPY": rng.normal(0, .01, 300),
                      "XLK": np.r_[rng.normal(0, .01, 280), np.full(20, np.nan)]}, index=idx)
    b_m, b_e, ssd, resid = factor_fit(r, "X", "XLK")  # a fresh listing with no overlap with its sector ETF
    assert (b_m, b_e, ssd) == (1.0, 0.0, 0.0) and len(resid) == 10


def test_fine_verdict_groups():
    rng = np.random.default_rng(9)
    n = 120000
    df = pd.DataFrame({"date": pd.to_datetime(rng.integers(pd.Timestamp("2018-01-01").value, pd.Timestamp("2026-06-01").value, n)),
                       "h": rng.choice([21, 63], n), "rv": rng.uniform(0.15, 1.2, n),
                       "mult": rng.choice([1.02, 1.05, 1.1, 1.2, 1.5], n), "p": rng.uniform(0, 1, n)})
    df["y"] = (rng.uniform(size=n) < df["p"]).astype(int)
    v = cell_verdicts(df, "p", "y", n_vol=5, g_edges=G_EDGES)
    assert len(v["vol_cuts"]) == 4 and len(v["cells"]) == 6 * 5 * 5 and all(k.count("|") == 2 for k in v["cells"])
    f = find_verdict(v, 63, 0.5, 0.10)  # +10% lands in the "10-15%" group, as in the backtest grid
    assert f["h"] == 63 and f["g_bucket"] == 2 and f["n_vol"] == 5
    assert find_verdict(v, 63, 0.5, 0.03)["g_bucket"] == 0 and find_verdict(v, 63, 0.5, 1.0)["g_bucket"] == 4
    b = best_verdicts(df, "p", "y")
    assert b["scheme"] in b["compared"] and (b["val_correct"] or 0) >= 0.9


def test_guaranteed_verdicts():
    assert abs(cp_upper(0, 100, 0.95) - 0.0295) < 1e-3 and abs(cp_upper(10, 100, 0.95) - 0.1637) < 1e-3
    rng = np.random.default_rng(11)
    n = 60000
    df = pd.DataFrame({"date": pd.to_datetime(rng.integers(pd.Timestamp("2019-01-01").value, pd.Timestamp("2026-06-01").value, n)).normalize(),
                       "h": rng.choice([21, 63], n), "rv": rng.uniform(0.15, 1.2, n),
                       "mult": rng.choice([1.02, 1.1, 1.5], n), "p": rng.uniform(0, 1, n)})
    df["y"] = (rng.uniform(size=n) < df["p"]).astype(int)
    df["resolved"] = df["date"] + pd.to_timedelta(df["h"] * 7 / 5 + 4, unit="D")
    t, bound, m = sgr_threshold(df["p"], df["y"], "yes", 0.10, clusters=df["date"])
    assert t is not None and bound <= 0.10 and df.loc[df["p"] >= t, "y"].mean() >= 0.9
    v = guaranteed_verdicts(df, "p", "y")
    assert v["method"] == "SGR+ACI" and (v["val_correct"] or 0) >= 0.9 and all(k.count("|") == 2 for k in v["cells"])
    f = find_verdict(v, 21, 0.5, 0.02)
    assert f is not None and f["h"] == 21 and f["g_bucket"] == 0


def test_short_and_insider_signals():
    si = pd.DataFrame({"known": pd.to_datetime(["2024-01-25", "2024-02-10"]), "dtc": [9.0, 1.0]})
    assert short_at(si, pd.Timestamp("2024-01-20")) == 0.0                      # nothing public yet
    assert np.isclose(short_at(si, pd.Timestamp("2024-02-01")), np.log1p(9) - DTC_CENTER)
    assert np.isclose(short_at(si, pd.Timestamp("2024-02-12")), np.log1p(1) - DTC_CENTER)  # newest report wins
    assert short_at(si, pd.Timestamp("2024-06-01")) == 0.0                      # stale (> 45 days)
    rows = []
    for y in (2019, 2020, 2021):
        rows += [("X", "routine", f"{y}-03-10", "S"), ("X", "opp", f"{y}-0{1 + y % 3}-10", "S")]
    rows += [("X", "routine", "2022-03-10", "S"), ("X", "opp", "2022-06-01", "P"), ("X", "new", "2022-06-02", "P")]
    tr = pd.DataFrame(rows, columns=["ticker", "owner", "trans_date", "code"])
    tr["trans_date"] = pd.to_datetime(tr["trans_date"])
    tr["filed"] = tr["trans_date"] + pd.Timedelta(days=2)
    c = classify_insiders(tr)
    last = c[c["trans_date"].dt.year == 2022].set_index("owner")["type"]
    assert last["routine"] == "routine" and last["opp"] == "opp" and last["new"] == "new"
    v = insider_at(c, pd.Timestamp("2022-06-10"))
    assert v["ins_opp"] == 1.0 and v["ins_all"] == 1.0                           # both June buyers; the March sale is too old
    # June buys are filed on the 3rd/4th: not known yet; only the routine March sale (filed Mar 12) is in the window
    assert insider_at(c, pd.Timestamp("2022-06-02")) == {"ins_opp": 0.0, "ins_all": -1.0}


def test_probability_calibration():
    assert calibrate_prob(0.3, None) == 0.3 and np.isclose(calibrate_prob(0.3, {"a": 0.0, "b": 1.0}), 0.3)
    rng = np.random.default_rng(3)
    p = rng.uniform(0.02, 0.98, 20000)
    y = (rng.uniform(size=p.size) < p ** 1.5).astype(float)  # model is over-confident on the upside
    c = platt_fit(p, y)
    assert np.mean((apply(p, c) - y) ** 2) < np.mean((p - y) ** 2)
    rel = reliability(apply(p, c), y)
    assert all(abs(b["pred"] - b["actual"]) < 0.06 for b in rel)


def test_earnings_rows_and_vrp():
    lr = pd.Series(0.0, index=pd.bdate_range("2024-01-01", "2024-12-31"))
    lr.loc["2024-04-26"], lr.loc["2024-07-26"] = 0.05, -0.05
    ed = pd.DatetimeIndex(["2024-04-25", "2024-07-25", "2024-10-24", "2025-01-30"])
    rows = earnings_rows(ed, lr, 0.01, pd.Timestamp("2024-08-01"), pd.Timestamp("2025-06-30"))
    assert [r[1] for r in rows][:2] == list(ed[2:]) and len(rows) == 3  # known dates, then one projected quarter
    assert np.isclose(rows[0][3], 0.05)  # RMS of the past reactions
    idx = pd.bdate_range("2015-01-01", periods=2000)
    rng = np.random.default_rng(0)
    spy = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx)))), index=idx)
    vix = pd.Series(0.01 * np.sqrt(252) * 100 * 1.25, index=idx)  # implied vol 25% above realized
    v = vrp_measure(pd.DataFrame({"SPY": spy, "^VIX": vix}))
    assert abs(v["market"]["21"] - 1 / 1.25**2) < 0.05


def test_news():
    raw = [{"content": {"title": "Company beats estimates, record profit", "summary": "Great growth",
                        "pubDate": "2026-12-01T10:00:00Z", "canonicalUrl": {"url": "x"}}},
           {"title": "Shares plunge after terrible fraud lawsuit", "providerPublishTime": 1764000000, "link": "y"}]
    s, scored = news_sentiment(parse_news(raw))
    assert len(scored) == 2 and scored["Sentiment"].iloc[0] > 0 > scored["Sentiment"].iloc[1]
    assert news_sentiment(parse_news([]))[0] == 0


def test_parse_research():
    today, end = pd.Timestamp("2026-12-11"), pd.Timestamp("2027-03-12")
    data = {"sentiment": 3, "summary": "x",
            "news": [{"date": "2026-12-10", "title": "t", "url": "u", "sentiment": -0.4},
                     {"date": "bad", "title": "t2", "url": "u2", "sentiment": 0.2}],
            "events": [{"date": "2027-01-28", "name": "Launch", "expected_move_pct": -1, "uncertainty_pct": -2, "rationale": "r"},
                       {"date": "2028-01-01", "name": "out of horizon", "expected_move_pct": 1, "uncertainty_pct": 1, "rationale": "r"},
                       {"date": "soon", "name": "no date", "expected_move_pct": 1, "uncertainty_pct": 1, "rationale": "r"}]}
    sent, summary, news, rows = parse_research(data, today, end)
    assert sent == 1 and summary == "x" and len(news) == 2  # sentiment clipped to [-1, 1]
    assert len(rows) == 1 and np.isclose(rows[0][2], np.log(0.99)) and rows[0][3] == 0.02 and rows[0][5] is False


def test_entry_study():
    from entry_study import fear_signal, outcome, ticker_cases
    idx = pd.bdate_range("2020-01-01", periods=300)
    spy = pd.Series(np.r_[np.full(250, 100.0), np.full(50, 90.0)], index=idx)
    vix = pd.Series(15.0, index=idx); vix.iloc[100] = 30.0
    f = fear_signal(spy, vix)
    assert f.iloc[100] and not f.iloc[249] and not f.iloc[260]  # VIX spike is a signal; SPY below its 200-day average alone is not
    c = pd.Series(np.r_[np.full(100, 10.0), np.full(200, 10.6)], index=idx)  # +6% jump on day 100
    d = outcome(ticker_cases(c, c, c, c))
    assert d["hit"].iloc[0] and d["days"].iloc[0] == 100  # bought at 10 next open, limit 10.5 reached on day 100
    assert not d["hit"].iloc[150] and abs(d["end_ret"].iloc[150]) < 1e-12  # flat afterwards: no hit, exit at cost
    s = outcome(ticker_cases(c, c, c, c), 0.05, 63)  # time stop: day-100 jump comes too late, sold at cost on day 63
    assert not s["hit"].iloc[0] and s["days"].iloc[0] == 63 and abs(s["strat"].iloc[0]) < 1e-6 and s["hit"].iloc[40]
    assert not outcome(ticker_cases(c, c, c, c), 0.10, 126)["hit"].any()  # +6% never reaches a +10% target
    assert not outcome(ticker_cases(c, c, c, c, gains=(0.059,)), 0.059, 126)["hit"].any()  # high only 0.09% above target: no fill
    assert outcome(ticker_cases(c, c, c, c, gains=(0.059,), tol=0.0), 0.059, 126)["hit"].iloc[0]
    e = ticker_cases(c, c, c, c, v=pd.Series(1000.0, index=idx))
    lo = c.copy(); lo.iloc[50] = 9.5  # one intraday dip to 9.5 on day 50
    m = ticker_cases(c, c, lo, c, disc=0.03, wait=5)  # buy limit 9.70, valid 5 days
    assert m["filled"].iloc[48] and not m["filled"].iloc[40]  # dip within 5 days / no dip
    assert m["first_0.05"].iloc[48] == 51  # bought day 50 at 9.70 (intraday: day 50's high ignored), 10.6 > 10.185 on day 100
    assert abs(m["end_126"].iloc[48] - (10.6 / 9.7 - 1)) < 1e-6 and np.isnan(m["end_126"].iloc[40])
    assert ticker_cases(c, c, lo, c, disc=0.03)["filled"].sum() == 1  # day order (default): only the day-49 decision fills
    from entry_study import trade
    rng = np.random.default_rng(5)
    cl = pd.Series(10 * np.exp(np.cumsum(rng.normal(0, 0.04, 400))), index=pd.bdate_range("2020-01-01", periods=400))
    op, hi, lw = cl.shift(1).fillna(10.0), cl * np.exp(np.abs(rng.normal(0, 0.03, 400))), cl * np.exp(-np.abs(rng.normal(0, 0.03, 400)))
    for disc in (0.0, 0.02):
        cs = ticker_cases(op, hi, lw, cl, gains=(0.1,), stops=(42,), disc=disc)
        for day in cs.index[::7]:  # the one-trade replay agrees with the vectorised study
            r, x = trade(op, hi, lw, cl, day, 0.1, 42, disc), cs.loc[day]
            assert (r["status"] != "nem teljesült a vétel") == x["filled"]
            if x["filled"]:
                assert (r["status"] == "elérte") == (x["first_0.1"] <= 42)
                if r["status"] == "kiszállás":
                    assert abs(r["ret"] - x["end_42"]) < 1e-5
    assert trade(op, hi, lw, cl, cl.index[-3], 0.5, 42)["status"] in ("nyitott", "elérte")  # data ends before day 42
    from fundamentals import BIG_MC, BIG_RANK
    import ast
    from pathlib import Path
    tree = ast.parse(Path(__file__).with_name("app.py").read_text(encoding="utf-8"))  # app.py runs the page on import: take only the filter
    ns = {"pd": pd}
    exec(compile(ast.Module([n for n in tree.body if getattr(n, "name", "") == "selection_config" or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FILTERS")], []), "app.py", "exec"), ns)
    from strategy.selection import company_mask
    def keep(mode):
        return company_mask(q, ns["selection_config"](mode, .8, 1e6, 1, 25))
    q = pd.DataFrame({"fund": [BIG_RANK, BIG_RANK, BIG_RANK, .5, BIG_RANK], "mc": [BIG_MC, BIG_MC, BIG_MC, BIG_MC, 1e9], "ret3y": [0.0, .01, np.nan, -.5, -.5]})
    assert keep(ns["ONE"]).tolist() == [True, False, False, False, False]  # young company (no 3-year price): out
    assert keep(ns["BIG"]).tolist() == [True, True, True, False, False] and keep(ns["ALL"]).all()
    from entry_study import rescue_plan
    i = pd.bdate_range("2022-01-03", periods=60)
    fall = pd.Series(np.r_[np.full(10, 100.0), np.full(20, 80.0), np.full(30, 100.0)], i)  # bought at 100, 20% lower from day 10, back at 100 on day 30
    low = fall.copy(); low.iloc[10] = 79.0
    a, b = trade(fall, fall, low, fall, i[0], 0.1, 50, vix=pd.Series(30.0, i)), trade(fall, fall, low, fall, i[0], 0.1, 50, vix=pd.Series(15.0, i))
    r_, avg, sell = rescue_plan(100.0, 0.1)
    assert abs(r_ - 80) < 1e-9 and abs(avg - 800 / 9) < 1e-9 and abs(a["target"] - sell) < 1e-9 and abs(sell - 97.7777) < 1e-3
    assert a["status"] == "elérte" and a["parts"] == 2 and a["exit_date"] == i[30] and abs(a["ret"] - 0.1) < 1e-9  # 97.78 is enough
    assert b["status"] == "kiszállás" and b["parts"] == 1 and b["drop_date"] == i[10] and abs(b["ret"]) < 1e-9  # calm market: no second purchase
    assert trade(fall, fall, low, fall, i[0], 0.1, 50)["parts"] == 1
    from entry_study import actual_price_factor
    sp = pd.DataFrame({"X": [0, 0, 0.05, 0, 2.0, 0]}, index=pd.bdate_range("2024-01-01", periods=6), dtype=float)
    f = actual_price_factor(sp)["X"].tolist()  # 1:20 reverse split on day 2, 2:1 split on day 4
    assert np.allclose(f, [0.1, 0.1, 2.0, 2.0, 1.0, 1.0])  # adjusted 10 USD on day 0 was really traded at 1 USD
    assert e["dv20"].iloc[30] == 10_000  # 10 USD x 1000 shares
    from entry_study import net_result
    assert abs(net_result([0.05], 10_000) - (10_500 - 47.25 - 10_000 - 45) / 10_045) < 1e-12  # 0.45% on both sides
    assert abs(net_result([0.05], 1_000) - (1_050 - 7 - 1_000 - 7) / 1_007) < 1e-12  # 7 USD minimum both sides



def test_benchmark_formula():
    from benchmark import formula_prob, paired
    rng = np.random.default_rng(1)
    sig, h, n = 0.6, 63, 40_000
    lr = rng.normal(-sig ** 2 / 2 / 252, sig / np.sqrt(252), (n, h)).cumsum(1)  # martingale GBM, daily closes
    for m in (1.05, 1.2):
        mc_close, mc_end = (lr.max(1) >= np.log(m)).mean(), (lr[:, -1] >= np.log(m)).mean()
        assert abs(formula_prob(m, sig, h, "touch_close") - mc_close) < 0.01  # BGK discrete-monitoring correction
        assert abs(formula_prob(m, sig, h, "end") - mc_end) < 0.01
        assert formula_prob(m, sig, h, "touch") > mc_close  # continuous (intraday) touching is more likely
    assert abs(formula_prob(1.0, sig, h, "touch") - 1) < 1e-9
    x = paired(np.full(240, 0.2), np.full(240, 0.1), np.repeat(np.arange(24), 10))
    assert abs(x["diff"] - 0.1) < 1e-12 and x["ci"][0] <= 0.1 <= x["ci"][1]


def test_fundamentals():
    from fundamentals import days, features, latest, quarters, score, split_cum
    ends = pd.date_range("2018-03-31", periods=12, freq="QE")
    rows = []
    for k, e in enumerate(ends):  # income reported year to date, balance sheet at quarter end, filed 40 days later
        y0, ytd = pd.Timestamp(e.year, 1, 1), 10.0 * (k % 4 + 1)
        filed = e + pd.Timedelta(days=40)
        rows += [("ni", y0, e, ytd, filed), ("cfo", y0, e, 2 * ytd, filed)]
        rows += [(it, pd.NaT, e, v, filed) for it, v in (("assets", 1000.0), ("equity", 400.0), ("cash", 50.0), ("liab", 600.0))]
        rows += [("wshares", e - pd.Timedelta(days=90), e, 100.0 if k < 8 else 10.0, filed)]
    g = pd.DataFrame(rows, columns=["item", "start", "end", "val", "filed"])
    ni = g[g["item"] == "ni"]
    q = quarters(ni.assign(e=days(ni["end"]), f=days(ni["filed"]), s=days(ni["start"])))
    assert len(q) == 12 and all(abs(v - 10) < 1e-9 for v, _ in q.values())  # year-to-date sums become single quarters
    sp = pd.Series(0.0, index=pd.bdate_range("2018-01-01", "2021-03-01")); sp["2020-01-15"] = 0.1  # 1:10 reverse split
    f, _ = features(g, split_cum(sp))
    assert abs(f[-1]["roa_t"] - 0.04) < 1e-9 and abs(f[-1]["cop"] - 0.08) < 1e-9 and abs(f[-1]["roe_q"] - 0.025) < 1e-9
    assert abs(f[8]["issue"]) < 1e-9  # ten times fewer shares after the reverse split is not a buyback
    filed = np.array([r["t"] for r in f])
    day = days([ends[8] + pd.Timedelta(days=40)])[0]
    assert latest(f, filed, day)["e"] == days([ends[7]])[0] and latest(f, filed, day + 1)["e"] == days([ends[8]])[0]  # known only after filing
    assert latest(f, filed, day + 2000) is None
    from fundamentals import market_value
    sh, cum, d0 = {day - 100: (50.0, day - 90), day - 10: (70.0, day + 5)}, split_cum(sp), days([pd.Timestamp("2020-01-15")])[0]
    assert market_value(sh, lambda z: 0.0, 2.0, day) == 100.0  # the newer share count is not filed yet
    assert abs(market_value({d0 - 50: (1000.0, d0 - 40)}, cum, 20.0, d0 + 50) - 2000.0) < 1e-6  # 1:10 reverse split since the count
    assert np.isnan(market_value({day - 500: (50.0, day - 490)}, lambda z: 0.0, 2.0, day))
    d = pd.DataFrame({"sue_rev": [0, 1, 2], "gp_a": [0, 1, 2], "roe_q": [0, 1, 2], "roa_t": [0, 1, 2], "cop": [0, 1, 2], "fscore": np.nan,
                      "issue": [2, 1, 0], "burn": [2, 1, 0]}, index=["bad", "mid", "good"], dtype=float)
    s = score(d, np.zeros(3))
    assert s["good"] > s["mid"] > s["bad"]


if __name__ == "__main__":
    for f in [test_simulate, test_garch_and_fat_tails, test_trading_days, test_implied_var_and_events, test_indicators,
              test_calibration_math, test_analyst_and_surprise_no_lookahead, test_news_at,
              test_target_probs_and_scaling, test_intraday_simulation, test_walk_forward_no_lookahead, test_har, test_verdict_thresholds, test_cell_verdicts_validated_on_later_years, test_scan_ticker, test_fundamentals, test_benchmark_formula, test_factor_fit_without_common_history, test_fine_verdict_groups, test_guaranteed_verdicts, test_short_and_insider_signals, test_entry_study,
              test_probability_calibration, test_earnings_rows_and_vrp,
              test_news, test_parse_research]:
        f()
    print("OK")
