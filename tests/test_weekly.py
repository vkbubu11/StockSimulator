import pandas as pd
import pytest
from validation.weekly import measure, compare
from strategy.weekly import WeeklySelector


def test_new_year_and_coverage():
    sessions = {"2024-12-30":True, "2025-01-03":True, "2025-01-06":False, "2025-01-16":True}
    row = ("2025-01-04T01:00Z","abc","pending",None,None)
    report = measure([row,row,("2024-12-30","ABC","unknown",None,None),
                      ("2025-01-03","XYZ","unfilled",None,None)],sessions,[1,.9])
    assert report["counts"]==[3,0,0] and report["gap"]==2
    assert report["missing"]==["2025-01-06"] and report["filled"]==2
    assert report["unknown"]==report["pending"]==1 and report["hit"] is None
    assert measure([],sessions,[1])["empty"]==3
    with pytest.raises(ValueError):
        measure([row,(row[0],"ABC","target",.1,.09)],sessions,[1])


def test_gate():
    days = pd.date_range("2020-01-06",periods=90,freq="W-MON")
    def report(win, n=2, net=.08):
        return measure([(day,str(t),"target" if win else "miss",.1 if win else -.5,net if win else -.51)
                        for day in days for t in range(n)], dict.fromkeys(days,True),[1,1.1])
    a,b=report(False),report(True)
    for held,n,ok in [(True,2,True),(False,2,False),(True,1,False),(True,4,False)]:
        assert compare(a,report(True,n),held_out=held,same_universe=True)["improved"]==ok
    assert not compare(a,dict(b,unknown=1),held_out=True,same_universe=True)["improved"]
    with pytest.raises(ValueError):
        compare(a,b,held_out=True,same_universe=False)


def test_online():
    s=WeeklySelector(.7,.1)
    pool=[("x",.75),("x",.9),("a",.8),("b",.73),("held",1.)]
    assert s.close("2024-12-30",pool,["HELD"])==["X","A"]
    assert s.close("2025-01-02",pool,["held"])==[]
    assert s.close("2025-01-03",[("c",.92),("b",.99)],[])==["B"]
    assert s.days[0]["picks"]==("X","A")
    s.close("2025-01-06",None,[])
    s.close("2025-01-09",[],[])
    assert list(s.empty_weeks().values())==[["empty","missing"]]
    with pytest.raises(ValueError):
        s.close("2025-01-02",[],[])
    assert len(WeeklySelector(.7,adaptive=False).close("2025-01-02",pool,[]))==4
