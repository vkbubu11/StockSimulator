"""Philadelphia Fed CPI quarterly snapshots. No interpolation across vintages."""
import re
import sys

import pandas as pd

from sim import TRADING_DAY


def releases(table):
    table = table.copy()
    table.index = pd.to_datetime(table.index, format="%Y:%m")
    if not table.index.is_unique or not table.index.is_monotonic_increasing:
        raise ValueError("Invalid CPI month order")
    records = []
    for col in table:
        match = re.fullmatch(r"CPI(\d{2})Q([1-4])", col)
        if not match:
            raise ValueError(col)
        year, quarter = map(int, match.groups())
        year += 1900 if year >= 65 else 2000
        if (year, quarter) < (1994, 3):
            continue
        snapshot = pd.Timestamp(year, 3 * quarter - 1, 15)
        values = pd.to_numeric(table[col], errors="raise").dropna()
        if values.empty:
            continue
        month = values.index[-1]
        if month >= snapshot.replace(day=1) or (values <= 0).any():
            raise ValueError(f"Invalid CPI vintage {col}")
        prior = month - pd.DateOffset(years=1)
        if prior in values.index:
            records.append((month, snapshot + TRADING_DAY, 100 * (values[month] / values[prior] - 1)))
    if not records:
        raise ValueError("No usable CPI vintages")
    return pd.DataFrame(records, columns=["period", "known", "inflation"])


if __name__ == "__main__":
    data = pd.read_excel(sys.argv[1], index_col="DATE", engine="openpyxl")
    releases(data).to_csv(sys.argv[2], index=False, mode="x")
