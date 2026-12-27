import json
from unittest.mock import MagicMock
import pandas as pd
import pytest
from portfolio.engine import simulate
from replay.session import export, page, offer, single_position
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
        offer(st,raw,days[0],["AAA"],cfg,.10,4,2000,pd.offsets.BDay())
    assert len(st.session_state["portfolio_runs"])==2


def test_offer_buys_only_the_first_company():
    st=MagicMock()
    st.session_state={}
    raw={k:pd.DataFrame({"AAA":bars[k],"BBB":bars[k]}) for k in bars}
    offer(st,raw,days[0],["BBB","AAA"],cfg,.10,4,2000,pd.offsets.BDay())
    run=json.loads(next(iter(st.session_state["portfolio_runs"].values())))
    assert {h[0] for d in run["days"] for h in d["holdings"]}=={"BBB"}
    assert max(len(d["holdings"]) for d in run["days"])==1


def test_single_position_reinvests_everything():
    """A signal every day in two companies: never two holdings, the whole account goes into the next one."""
    idx=pd.bdate_range("2025-01-02",periods=12)
    flat=pd.DataFrame(dict(Open=100.,High=101.,Low=99.,Close=100.),index=idx)
    win=flat.assign(High=130.)
    raw=pd.concat({f:pd.DataFrame({"AAA":win[f],"BBB":flat[f]}) for f in win},axis=1)
    factors=pd.DataFrame(1.,index=idx,columns=["AAA","BBB"])
    chosen=[(i,"AAA" if i==0 else "BBB") for i in range(8)]
    run=json.loads(single_position(raw,factors,idx,chosen,3000.,cfg,pd.offsets.BDay()))
    assert max(len(d["holdings"]) for d in run["days"])==1
    buys=[(d["day"],e) for d in run["days"] for e in d["events"] if e[1]=="buy"]
    assert [e[0] for _,e in buys][:2]==["AAA","BBB"]
    assert buys[0][1][5]==pytest.approx(-3000)
    assert buys[1][1][5]==pytest.approx(-3300)  # net +10% on everything, reinvested
    assert buys[1][0]>buys[0][0]
    assert single_position(raw,factors,idx,[],3000.,cfg,pd.offsets.BDay()) is None


def test_reinvest_needs_one_position():
    with pytest.raises(ValueError):
        simulate({days[0]:["AAA"]},{"AAA":bars},days,days[-1],5000,StrategyConfig(max_positions=2),reinvest=True)
