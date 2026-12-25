"""Reconcile each archived session with the trade and price series."""
import json
from pathlib import Path
from math import isclose, isfinite

source = (Path(__file__).resolve().parents[1] / "StockSimulator.html").read_text(encoding="utf-8")
def embedded(name):
    return json.JSONDecoder().raw_decode(source.split("const " + name + "=", 1)[1])[0]

prices = embedded("marks")
for period, models in embedded("data").items():
    for model,(trades,nav) in models.items():
        days = {row[0]:i for i,row in enumerate(nav)}
        assert list(days)==sorted(days) and len(days)==len(nav)
        opened = [0]*len(nav)
        changes = [0.]*len(nav)
        market = [0.]*len(nav)
        for ticker,signal,entry,price,exit_day,reason,gross,age,weight,net,warning in trades:
            a,b = days[entry],days[exit_day]
            assert a==days[signal]+1 and b>=a and b-a+1==age
            principal = nav[a-1][1]*weight
            changes[a] -= principal*1.001
            changes[b] += principal*(1+gross)*.999
            for i in range(a,b):
                mark=prices[ticker][nav[i][0]]
                assert isfinite(mark) and mark>0
                opened[i]+=1
                market[i]+=principal*mark/price
        cash=1.
        for i,(day,equity,_,positions) in enumerate(nav):
            cash+=changes[i]
            assert opened[i]==positions and isclose(cash+market[i],equity,abs_tol=1e-6), (period,model,day)
        print(period,model,len(nav),'OK')
