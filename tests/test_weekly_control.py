import pandas as pd
import pytest

from research.weekly_control import weekly_control
from strategy.long_entries import Breakout, Pullback

CAL = pd.bdate_range("2024-12-23", "2025-10-31").difference(pd.to_datetime(["2024-12-25", "2025-01-01"]))
DAYS = CAL[:18]


def experiment(rows, rule=Breakout(63, 1.5), missing=(), end=CAL[150], high=115.):
    data = pd.DataFrame(rows, columns=["day", "ticker", "volume_ratio"])
    data = data.assign(close=110., high63=105., sma50=105., sma200=100., depth=.12, vol63=.2)
    bars = pd.DataFrame(dict(Open=100., High=high, Low=95., Close=100.), index=CAL)
    return weekly_control(data, rule, 2., {d: d not in missing for d in DAYS},
                          {t: bars for t in data.ticker}, CAL, end)


def test_holiday_missing_empty_and_burst():
    rows = [(DAYS[0], t, 4.) for t in "EDCBAA"] + [(DAYS[4], "Z", 5.)]
    result = experiment(rows, missing=[DAYS[4]])
    a, f = result["adaptive"], result["fixed"]
    assert a["metrics"]["counts"] == [3, 0, 0, 0]
    assert f["metrics"]["counts"] == [5, 0, 0, 0]
    assert a["log"][0]["picks"] == ("A", "B", "C")
    assert list(a["empty_weeks"].values()) == [["empty", "missing"], ["empty"], ["empty"]]
    assert not result["comparison"]["complete"]
    assert a["metrics"]["hit"] == 1.


def test_previous_week_only_and_floor():
    rows = [(DAYS[0], t, 4.) for t in "ABC"] + [(DAYS[4], t, 3.) for t in "DEF"]
    a = experiment(rows)["adaptive"]
    b = experiment(rows + [(DAYS[7], "X", 9.)])["adaptive"]
    assert a["log"][:7] == b["log"][:7]
    assert a["log"][4]["picks"] == ("D", "E")
    assert b["log"][7]["picks"] == ("X",)
    assert experiment([(DAYS[0], "A", 1.9)])["adaptive"]["metrics"]["signals"] == 0


def test_pullback_and_holdout_guard():
    rows = [(DAYS[0], "A", 1.)]
    assert experiment(rows, Pullback(.1))["fixed"]["metrics"]["signals"] == 1
    with pytest.raises(ValueError, match="research period"):
        experiment(rows, end=pd.Timestamp("2026-12-18"))


def test_held_across_weeks_and_missing_week_excluded_from_history():
    rows = [(DAYS[0], t, 8.) for t in "ABC"] + [(DAYS[4], t, 3.) for t in "ADEF"]
    result = experiment(rows, missing=[DAYS[2]], high=101.)
    for arm in ("fixed", "adaptive"):
        assert result[arm]["log"][4]["picks"] == ("D", "E", "F")
        assert result[arm]["metrics"]["hit"] == 0.
        assert result[arm]["metrics"]["expected_net"] < 0.


def test_controlled_four_weeks():
    rows = [(DAYS[i], t, 3.) for i in (0, 4, 8, 13) for t in "ABCD"]
    result = experiment(rows)
    assert result["adaptive"]["metrics"]["average"] == 3.
    assert result["fixed"]["metrics"]["average"] == 4.
    assert not result["comparison"]["improved"]
