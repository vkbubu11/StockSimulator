"""NASDAQ-cégek negyedéves pénzügyi számai a SEC XBRL-adataiból. Futtatás: python build_fundamentals.py (kb. 15 perc)

Minden számhoz az ELSŐ beadás napja tartozik (filed): egy jel csak ettől a naptól ismert, a későbbi módosítások
nem szivárognak vissza. Forrás: data.sec.gov/api/xbrl/companyfacts (ingyenes; a SEC_CONTACT környezeti változót kéri).
Kimenet: data/fundamentals.parquet (ticker, item, start, end, val, filed); start üres a mérlegtételeknél.
Korlát: a 20-F/IFRS szerint jelentő külföldi cégek hiányoznak.
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from build_insider_history import contact
from calibrate import nasdaq_list
from sim import HERE

OUT = HERE / "data" / "fundamentals.parquet"
ITEMS = {  # item: XBRL tags in order of preference
    "rev": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
            "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "SalesRevenueServicesNet"],
    "gp": ["GrossProfit"], "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "opinc": ["OperatingIncomeLoss"], "ni": ["NetIncomeLoss", "ProfitLoss"], "rd": ["ResearchAndDevelopmentExpense"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment"],
    "assets": ["Assets"], "liab": ["Liabilities"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "sti": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "shares": ["EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"],
    "wshares": ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"]}
_lock, _next = threading.Lock(), [0.0]


def get(url, h):
    for attempt in range(4):
        with _lock:  # the SEC allows 10 requests per second
            wait = _next[0] - time.monotonic()
            _next[0] = max(time.monotonic(), _next[0]) + 0.125
        if wait > 0:
            time.sleep(wait)
        try:
            r = requests.get(url, headers=h, timeout=60)
        except requests.RequestException:
            time.sleep(2 ** attempt)
            continue
        if r.status_code == 404:
            return None
        if r.ok:
            return r.json()
        time.sleep(5 * 2 ** attempt)
    raise RuntimeError(f"SEC-letöltés sikertelen: {url}")


def company(tk, facts):
    """Egy cég tételei: tételenként és időszakonként a legelőször beadott érték."""
    rows = []
    for item, tags in ITEMS.items():
        for rank, tag in enumerate(tags):
            f = facts.get("us-gaap", {}).get(tag) or facts.get("dei", {}).get(tag) or {}
            for unit, vals in f.get("units", {}).items():
                if unit in ("USD", "shares"):
                    rows += [(item, rank, v.get("start"), v["end"], v["val"], v["filed"]) for v in vals if "filed" in v]
    if not rows:
        return None
    d = pd.DataFrame(rows, columns=["item", "rank", "start", "end", "val", "filed"])
    d = d.sort_values(["filed", "rank"]).drop_duplicates(["item", "start", "end"])
    return d.drop(columns="rank").assign(ticker=tk)


def main():
    h = contact()
    ciks = {v["ticker"]: int(v["cik_str"]) for v in get("https://www.sec.gov/files/company_tickers.json", h).values()}
    tickers = [t for t in nasdaq_list()["Symbol"] if t in ciks]
    print(f"{len(tickers)} cég SEC-azonosítóval", flush=True)

    def one(tk):
        try:
            j = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{ciks[tk]:010d}.json", h)
            return company(tk, j.get("facts", {})) if j else None
        except Exception as e:  # one broken company must not stop the download
            print(f"{tk}: kihagyva ({type(e).__name__})", flush=True)
    with ThreadPoolExecutor(6) as ex:
        parts = [d for d in ex.map(one, tickers) if d is not None]
    if len(parts) < len(tickers) // 2:
        raise RuntimeError(f"Hibás letöltés: csak {len(parts)} cég; a régi fájl megmaradt.")
    d = pd.concat(parts, ignore_index=True)
    for c in ("start", "end", "filed"):
        d[c] = pd.to_datetime(d[c], errors="coerce")
    d["val"] = d["val"].astype(float)
    d.dropna(subset=["end", "filed"]).to_parquet(OUT)
    print(f"{d['ticker'].nunique()} cég, {len(d):,} adat -> {OUT.name}")


if __name__ == "__main__":
    main()
