"""Reconcile the archived reference. Historical results cannot pass the holdout gate."""
from pathlib import Path
import json
from validation.weekly import measure, compare


def report():
    page = (Path(__file__).resolve().parents[1] / "StockSimulator.html").read_text(encoding="utf-8")
    data = json.JSONDecoder().raw_decode(page.split("const data=",1)[1])[0]
    for period, end in (("main","2026-06-12"),("early","2015-06-26")):
        results = {}
        for model in ("base","adaptive30"):
            trades, nav = data[period][model]
            rows = [(r[1], r[0], "target" if r[5]=="target" else "miss",
                     r[6], (1+r[6])*.999/1.001-1) for r in trades]
            result = measure(rows,{n[0]: True for n in nav if n[0]<=end},[n[1] for n in nav])
            results[model] = result
            print(period,model,{k:v for k,v in result.items() if not isinstance(v,list)})
        print(compare(results["base"],results["adaptive30"],held_out=False,same_universe=True))


if __name__=="__main__":
    report()
