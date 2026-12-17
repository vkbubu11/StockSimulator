"""Bennfentes kereskedések a SEC negyedéves Form 3/4/5 adatkészleteiből (2006-tól). Futtatás: python build_insider_history.py

A SEC csak azonosítható gépi letöltést enged: a kapcsolattartó e-mail-címet a SEC_CONTACT környezeti változóból
olvassa (a felhasználó állítja be; a kódban nem szerepel).
Csak a Form 4 nyílt piaci vételeit (P) és eladásait (S) tartja meg. Kimenet: data/insider_trades.csv.gz
(ticker, bennfentes, tranzakció napja, bejelentés napja, P/S, darab, érték USD).
"""
import io
import os
import re
import time
import zipfile

import pandas as pd
import requests

from sim import HERE

PAGE = "https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets"
OUT = HERE / "data" / "insider_trades.csv.gz"


def contact():
    c = os.environ.get("SEC_CONTACT")
    if not c and os.name == "nt":  # set with [Environment]::SetEnvironmentVariable(..., "User") after this app started
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                c = winreg.QueryValueEx(k, "SEC_CONTACT")[0]
        except OSError:
            c = None
    if not c:
        raise SystemExit("Állítsd be a SEC_CONTACT környezeti változót (a SEC kapcsolattartó e-mail-címet kér).")
    return {"User-Agent": f"StockSimulator research script {c}"}


def read(z, name, cols):
    f = next(n for n in z.namelist() if n.upper().endswith(name))
    d = pd.read_csv(z.open(f), sep="\t", dtype=str, keep_default_na=False, na_values=[""], low_memory=False)
    d.columns = [c.upper() for c in d.columns]
    return d[[c for c in cols if c in d.columns]]


def quarter(url, h):
    r = requests.get(url, headers=h, timeout=300)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    sub = read(z, "SUBMISSION.TSV", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERTRADINGSYMBOL"])
    own = read(z, "REPORTINGOWNER.TSV", ["ACCESSION_NUMBER", "RPTOWNERCIK"])
    tr = read(z, "NONDERIV_TRANS.TSV", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE"])
    sub = sub[sub["DOCUMENT_TYPE"] == "4"]
    tr = tr[tr["TRANS_CODE"].isin(["P", "S"])]
    d = tr.merge(sub, on="ACCESSION_NUMBER").merge(own.drop_duplicates("ACCESSION_NUMBER"), on="ACCESSION_NUMBER")
    sh = pd.to_numeric(d["TRANS_SHARES"], errors="coerce")
    return pd.DataFrame({"ticker": d["ISSUERTRADINGSYMBOL"].str.upper().str.strip().str.replace(".", "-", regex=False),
                         "owner": d["RPTOWNERCIK"],
                         "trans_date": pd.to_datetime(d["TRANS_DATE"], format="%d-%b-%Y", errors="coerce"),
                         "filed": pd.to_datetime(d["FILING_DATE"], format="%d-%b-%Y", errors="coerce"),
                         "code": d["TRANS_CODE"], "shares": sh,
                         "value": sh * pd.to_numeric(d["TRANS_PRICEPERSHARE"], errors="coerce")}).dropna(subset=["ticker", "filed"])


def main():
    h = contact()
    page = requests.get(PAGE, headers=h, timeout=60).text
    urls = sorted(set(re.findall(r'href="([^"]+form345\.zip)"', page)))
    urls = [u if u.startswith("http") else "https://www.sec.gov" + u for u in urls]
    print(len(urls), "negyedéves fájl", flush=True)
    frames = []
    for u in urls:
        frames.append(quarter(u, h))
        print(u.rsplit("/", 1)[-1], len(frames[-1]), flush=True)
        time.sleep(0.5)  # SEC fair-access: well under 10 requests per second
    out = pd.concat(frames, ignore_index=True).drop_duplicates()
    out.to_csv(OUT, index=False, compression="gzip")
    print("kész:", OUT, len(out), "tranzakció")


if __name__ == "__main__":
    main()
