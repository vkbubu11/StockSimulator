"""Múltbeli hírhangulat a kalibrációhoz. Futtatás: python build_news_history.py

Forrás: FNSPID (Dong et al., 2024, CC BY 4.0), Hugging Face simon-mellergaard/FNSPID_reduced, 2018-2023.
A ~1,3 GB-os CSV-t átfolyatja, a kalibrációs univerzum cikkeit ugyanazzal a VADER-pontozással (cím + összefoglaló)
értékeli, mint az élő modell, és csak a napi összesítést menti: data/news_daily.csv (dátum, ticker, cikkszám, összeg).
"""
import pandas as pd
import requests
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from calibrate import UNIVERSE
from sim import HERE

URL = ("https://huggingface.co/datasets/simon-mellergaard/FNSPID_reduced/resolve/main/"
       "Stock_news/news_data_2018-2023_summary_clean.csv")
ALIAS = {"FB": "META", "GOOG": "GOOGL"}
OUT = HERE / "data" / "news_daily.csv"


def main():
    sia = SentimentIntensityAnalyzer()
    keep = set(UNIVERSE)
    parts, seen = [], 0
    with requests.get(URL, stream=True, timeout=120) as r:
        r.raise_for_status()
        r.raw.decode_content = True
        for chunk in pd.read_csv(r.raw, chunksize=100_000, usecols=["Date", "Article_title", "Stock_symbol", "Lsa_summary"]):
            seen += len(chunk)
            chunk["ticker"] = chunk["Stock_symbol"].replace(ALIAS)
            c = chunk[chunk["ticker"].isin(keep)].copy()
            if len(c):
                c["s"] = [sia.polarity_scores(f"{t}. {s}")["compound"]
                          for t, s in zip(c["Article_title"].fillna(""), c["Lsa_summary"].fillna(""))]
                c["date"] = pd.to_datetime(c["Date"], utc=True, errors="coerce").dt.tz_localize(None).dt.normalize()
                parts.append(c.dropna(subset=["date"]).groupby(["date", "ticker"])["s"].agg(["count", "sum"]))
            print(f"{seen:,} sor feldolgozva, {sum(len(p) for p in parts):,} napi rekord", flush=True)
    daily = pd.concat(parts).groupby(level=[0, 1]).sum().rename(columns={"count": "n", "sum": "sent_sum"})
    OUT.parent.mkdir(exist_ok=True)
    daily.to_csv(OUT)
    print("kész:", OUT, len(daily))


if __name__ == "__main__":
    main()
