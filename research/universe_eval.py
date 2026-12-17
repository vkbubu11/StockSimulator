"""Volatilitási sávok a VIX-jeles napokon, korszakonként: mennyit hoz és mennyit bukik a +5 / +10%-os megbízás, illetve a cél nélküli tartás."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
import numpy as np, pandas as pd
from entry_study import net_returns
from sim import HERE
d = pd.read_parquet(HERE / "data" / "universe_cases.parquet"); s = d[d.vix >= 24.5]; E = {"98-03": ("1998", "2004"), "04-12": ("2004", "2013"), "13-20": ("2013", "2021"), "21-26": ("2021", "2027")}; B = ((.05, .3), (.3, .4), (.4, .5), (.5, .65), (.65, .8), (.8, 1.2), (1.2, 9))
for flt in (None, .3, .7):
    for g in (.05, .1, None):
        print(f"\n{'+%d%%' % (g*100) if g else 'cél nélkül'}, 126 nap, VIX-jel, {'fundamentum >= %d%%' % (flt*100) if flt else 'minden papír'}: nettó | találat | átl. veszteség | 30%+ bukás (papírok)")
        for lo, hi in B:
            o = []
            for k, (a, b) in E.items():
                if flt and k in ("98-03", "04-12"): continue
                z = s[(s.day >= a) & (s.day < b) & (s.rv >= lo) & (s.rv < hi)]; z = z[z["rank"] >= flt] if flt else z
                if len(z) < 500: continue
                hit = (z[f"f{int(g*100)}"] <= 126).to_numpy() if g else np.zeros(len(z), bool); r = np.where(hit, g or 0, z.e126.astype(float)); o.append(f"{k}: {100*net_returns(r,2000).mean():+5.1f}% {100*hit.mean():3.0f}% {100*r[~hit].mean():+4.0f}% {100*(r<-.3).mean():4.1f}% ({z.ticker.nunique()})")
            print(f"vol {lo:.0%}-{hi:.0%}".ljust(14), " | ".join(o))
