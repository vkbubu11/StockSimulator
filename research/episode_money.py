import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from mature import *
D["nth"] = D.groupby("ep").cumcount() + 1
def first(g, m): z = g[m(g)]; return z.y.iloc[0] if len(z) else np.nan
A = {"all money on 1st signal day": lambda g: first(g, lambda g: g.nth >= 1), "all on the 4th signal day": lambda g: first(g, lambda g: g.nth >= 4), "all on the 6th signal day": lambda g: first(g, lambda g: g.nth >= 6), "all on the 11th signal day": lambda g: first(g, lambda g: g.nth >= 11),
     "all on first day with VIX>=30": lambda g: first(g, lambda g: g.v >= 30), "VIX>=30 or 11th day": lambda g: first(g, lambda g: (g.v >= 30) | (g.nth >= 11)),
     "fifths on days 1,6,11,16,21": lambda g: np.sum([g.y.iloc[i] for i in (0, 5, 10, 15, 20) if i < len(g)]) / 5, "tenths on the first 10 signal days": lambda g: g.y.iloc[:10].sum() / 10}
print("money result per crisis episode (cash earns 0; nan = never invested); daily basket = average candidate, net of fees")
for per, Z in (("1998-2012", D[D.index < "2013"]), ("2013-2026", D[D.index >= "2013"]), ("all", D)):
    print(per, "episodes", Z.ep.nunique())
    for k, f in A.items():
        r = Z.groupby("ep").apply(f); z = r.fillna(0); print(f"  {k:36s} invested in {r.notna().sum():2d} | mean per episode {z.mean():+.4f} | mean when invested {r.mean():+.4f} | worst {z.min():+.3f} | losing episodes {(r<0).sum()} | sum over episodes {z.sum():+.3f}")
