"""Generate historical marks for the embedded Adaptive trade logs.
Run with the normalized Adaptive data directory as the sole argument.
"""
import json
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent

def build(source):
    text = (ROOT.parent / 'StockSimulator.html').read_text(encoding='utf8')
    data = json.JSONDecoder().raw_decode(text.split('const data=', 1)[1])[0]
    required = {}
    for periods in data.values():
        for trades, nav in periods.values():
            days = {row[0]: i for i, row in enumerate(nav)}
            for symbol, _, start, _, stop, *_ in trades:
                required.setdefault(symbol,set()).update(x[0] for x in nav[days[start]:days[stop]])
    prices = {}
    for symbol in sorted(required):
        frame = pd.read_csv(source / (symbol+'.csv'),header=None,index_col=0)
        close, div = frame[4], frame[6]
        # Match the original Adaptive dividend adjustment.
        adj = (div / close.shift()).fillna(0)
        adjusted = close * (1 + adj[::-1].cumsum()[::-1] - adj)
        series = adjusted.loc[sorted(required[symbol])]
        if not (series > 0).all():
            raise ValueError(symbol)
        prices[symbol] = series.round(7).to_dict()
    (ROOT / 'marks.json').write_text(json.dumps(prices, separators=(',',':'),allow_nan=False))

if __name__ == '__main__':
    build(Path(sys.argv[1]))
