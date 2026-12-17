import sys
sys.path.insert(0, r"C:\Users\biote\Claude Code\StockSimulator")
import numpy as np, pandas as pd
from entry_study import net_returns
d = pd.read_parquet(r"C:\Users\biote\Claude Code\StockSimulator\data\exit_cases.parquet"); d = d[d.rv >= .8]; R = [c for c in d if c + "|d" in d]
rows = []
for per, m in (("13-20", d.day < "2021"), ("21-26", d.day >= "2021")):
    for sn, sg in (("sig", d.vix >= 24.5), ("all", d.vix > 0)):
        z = d[m & sg]; print(per, sn, len(z), z.day.dt.to_period("M").nunique())
        for k in R:
            ok = z[k].notna(); y = net_returns(z[k][ok].to_numpy(float), 2000); b = net_returns(z["base"][ok].to_numpy(float), 2000); r = z[k][ok]
            rows.append((k, f"{per} {sn}", y.mean(), y.mean() - b.mean(), (r < -.3).mean(), np.quantile(r, .05), z[k + "|d"][ok].mean()))
t = pd.DataFrame(rows, columns=["rule", "set", "net", "vs", "lost30", "w5", "days"]); p = t.pivot(index="rule", columns="set", values=["net", "vs", "lost30", "days"]).round(4)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 99); print(p.sort_values(("vs", "13-20 sig"), ascending=False).to_string())
