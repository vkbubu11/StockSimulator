"""Bundle only public, archived data used by the offline phone app."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
html = (root.parent / 'StockSimulator.html').read_text(encoding='utf8')
data = json.JSONDecoder().raw_decode(html.split('const data=', 1)[1])[0]
archive = {}
for period, models in data.items():
    for model, (trades, nav) in models.items():
        archive[period + '-' + model] = {
            'days': [dict(date=d, equity=e, positions=p) for d, e, _, p in nav],
            'trades': [dict(symbol=t[0], entry=t[2], price=t[3], exit=t[4],
                            gross=t[6], target=t[5]=='target') for t in trades]
        }
(root / 'History.json').write_text(json.dumps(archive, separators=(',', ':'), allow_nan=False))
