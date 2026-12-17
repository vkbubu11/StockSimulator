"""A beépített „Egy cég egyszerre” szűrő visszamérése a program saját adatain és trade() függvényével (2013 óta, minden jeles nap)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1])); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, pandas as pd
from entry_study import HIST_FILE, actual_price_factor, fear_signal, trade
from fundamentals import BIG_MC, BIG_RANK
from sim import HERE
from validation.splits import complete_sessions, last_mature_day
raw = pd.read_parquet(HIST_FILE); c = raw["Close"].astype(float); c = c[c.drop(columns=["^VIX"]).notna().any(axis=1)]; raw = raw.loc[c.index]
rv = np.log(c).diff().rolling(63, min_periods=60).std() * np.sqrt(252); dv = (c * raw["Volume"]).rolling(20, min_periods=18).median(); fac = actual_price_factor(raw["Stock Splits"]); r3 = c / c.shift(756) - 1; r3b = c / c.shift(745) - 1
sig = fear_signal(c["SPY"].dropna(), c["^VIX"].dropna()).loc["2013":]; F = pd.read_parquet(HERE / "data" / "fund_scores.parquet"); rows = []
for d in sig.index[sig.to_numpy()]:
    f = F[(F.date <= d) & (F.date > d - pd.Timedelta(days=40))].sort_values("date").groupby("ticker").last(); f = f[(f["rank"] >= BIG_RANK) & (f.mc >= BIG_MC)]; k = [t for t in f.index if t in c]
    z = pd.DataFrame({"rv": rv.loc[d, k], "dv": dv.loc[d, k], "px": c.loc[d, k] * fac.loc[d, k], "r3": r3.loc[d, k], "r3b": r3b.loc[d, k], "rank": f["rank"].reindex(k)}); z = z[(z.rv >= .8) & (z.dv >= 1e6) & (z.px >= 1)]
    for tk, x in z.iterrows():
        o = [raw[q][tk].astype(float) for q in ("Open", "High", "Low", "Close")]; a = trade(*o, d, .1, 126); b = trade(*o, d, .1, 504) if a["status"] == "kiszállás" else a
        if "ret" in a: rows.append((d, tk, x.r3, x.r3b, x["rank"], a["status"], a["ret"], a["days"], b["status"], b["days"]))
R = pd.DataFrame(rows, columns=["day", "ticker", "r3", "r3b", "rank", "s", "ret", "days", "s504", "d504"]); R.to_parquet(HERE / "data" / "one_stock_check.parquet"); R = R[R.day <= last_mature_day(complete_sessions(c.drop(columns=["SPY", "^VIX"])))]  # only completed windows, see docs/metrics.md section 5
for nm, m in (("szűrő (756 nap)", R.r3 <= 0), ("szűrő (745 nap, élő lista)", R.r3b <= 0), ("többi", ~(R.r3 <= 0)), ("mind", R.r3.abs() >= 0)):
    for p, q in (("2013–2020", R.day < "2021"), ("2021–2026", R.day >= "2021")):
        z = R[m & q]; e = z.sort_values(["day", "rank"], ascending=[True, False]).groupby("day").first(); print(f"{nm:28s} {p}: eset {len(z)}, cég {z.ticker.nunique()}, nap {z.day.nunique()}, bukó {100*(z.s!='elérte').mean():.1f}%, 504 napig {100*(z.s504!='elérte').mean():.1f}%, a lista első cége {100*(e.s!='elérte').mean():.1f}%, medián {z.days.median():.0f} nap, buktak: {sorted(z.ticker[z.s!='elérte'].unique())[:12]}")
