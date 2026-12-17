"""Short-pozíciók története a FINRA félhavi fájljaiból (2018-tól). Futtatás: python build_short_history.py

Forrás: https://cdn.finra.org/equity/otcmarket/biweekly/shrtYYYYMMDD.csv (a fordulónap dátumával; a FINRA nem közli
előre a pontos fordulónapokat, ezért a hónap közepe és vége körüli napokat próbálja végig). Csak a tőzsdei
részvényeket tartja meg. A "known" oszlop azt a napot adja, amikortól az adat nyilvános: a FINRA kb. 7 munkanappal
a fordulónap után teszi közzé, ezért fordulónap + 10 naptári nap (a visszamérés így nem lát előre).
Kimenet: data/short_interest.csv.gz (ticker, fordulónap, ismert, short pozíció, átlagos napi forgalom, days to cover).
"""
import io
import time

import pandas as pd
import requests

from sim import HERE

URL = "https://cdn.finra.org/equity/otcmarket/biweekly/shrt{}.csv"
OUT = HERE / "data" / "short_interest.csv.gz"
LISTED = {"NNM", "SC", "NYSE", "AMEX", "ARCA", "BZX"}
H = {"User-Agent": "StockSimulator research script"}


def candidates(year, month):
    """A hónap közepe (15. → 8.) és vége (utolsó nap → 22.) körüli lehetséges fordulónapok, a valószínűbbekkel kezdve."""
    last = (pd.Timestamp(year, month, 1) + pd.offsets.MonthEnd(0)).day
    return [list(range(15, 7, -1)), list(range(last, 21, -1))]


def fetch(day):
    r = requests.get(URL.format(day.strftime("%Y%m%d")), headers=H, timeout=120)
    if r.status_code != 200:
        return None
    try:  # QUOTE_NONE: issuer names may contain a stray quote character
        d = pd.read_csv(io.StringIO(r.text), sep="|", keep_default_na=False, na_values=[""], low_memory=False, quoting=3)
    except Exception as e:
        print(day.date(), "hibás fájl, kihagyva:", e, flush=True)
        return None
    d.columns = [c.strip('"') for c in d.columns]  # newer files quote headers and values
    for c in d.columns:
        if not pd.api.types.is_numeric_dtype(d[c]):
            d[c] = d[c].astype(str).str.strip('"')
    for c in ("currentShortPositionQuantity", "averageDailyVolumeQuantity", "daysToCoverQuantity"):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    need = ["marketClassCode", "symbolCode", "currentShortPositionQuantity", "averageDailyVolumeQuantity", "daysToCoverQuantity"]
    if any(c not in d.columns for c in need):
        print(day.date(), "eltérő oszlopok, kihagyva:", list(d.columns)[:8], flush=True)
        return None
    d = d[d["marketClassCode"].isin(LISTED)]
    if d.empty:
        print(day.date(), "nincs tőzsdei sor, kihagyva", flush=True)
        return None
    return pd.DataFrame({"ticker": d["symbolCode"].astype(str).str.replace(".", "-", regex=False),
                         "settle": day, "known": day + pd.Timedelta(days=10),
                         "short": d["currentShortPositionQuantity"], "adv": d["averageDailyVolumeQuantity"],
                         "dtc": d["daysToCoverQuantity"]})


def main(start="2018-01"):
    frames = []
    for m in pd.period_range(start, pd.Timestamp.today(), freq="M"):
        for half in candidates(m.year, m.month):
            for dd in half:
                day = pd.Timestamp(m.year, m.month, dd)
                if day > pd.Timestamp.today() or day.weekday() >= 5:
                    continue
                f = fetch(day)
                time.sleep(0.2)  # be polite to the CDN
                if f is not None:
                    frames.append(f)
                    print(day.date(), len(f), flush=True)
                    break
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(OUT, index=False, compression="gzip")
    print("kész:", OUT, len(out), "sor,", out["settle"].nunique(), "fordulónap")


if __name__ == "__main__":
    main()
