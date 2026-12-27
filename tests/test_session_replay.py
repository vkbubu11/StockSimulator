import json
from unittest.mock import MagicMock
import pandas as pd
import pytest
from portfolio.engine import simulate
from replay.session import export, page, offer
from strategy.config import StrategyConfig

days = pd.bdate_range("2025-01-02", periods=5)
cfg = StrategyConfig(horizon_unit="trading_days", horizon=4)
bars = pd.DataFrame(dict(Open=100.,High=102.,Low=99.,Close=101.), index=days)


def test_reconcile():
    prices=bars.drop(days[2])
    book=simulate({days[0]:["AAA"]},{"AAA":prices},days,days[-1],5000,cfg)
    payload=export(book,cfg,"test</script>",days)
    data=json.loads(payload)
    assert "test</script>" not in page(payload)
    assert data["days"][2]["holdings"]==[["AAA",20,101,True]]
    assert data["days"][0]["events"]==[]
    assert data["days"][1]["events"][0][2:5]==[20,100,9]
    assert data["days"][-1]["holdings"]==[]
    with pytest.raises(ValueError):
        export(book,cfg,"test",days[:-1])
    book["daily"].loc[days[2],"equity"]+=10
    with pytest.raises(ValueError):
        export(book,cfg,"test",days)


def test_new_run():
    st=MagicMock()
    st.session_state={}
    raw={k:pd.DataFrame({"AAA":bars[k]}) for k in bars}
    for _ in range(2):
        offer(st,raw,days[0],["AAA"],cfg,.10,4,2000,1,pd.offsets.BDay())
    assert len(st.session_state["portfolio_runs"])==2
