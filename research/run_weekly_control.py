"""Reproduce the #79 comparison; development research only, never the frozen sample.

Run from repository root: python -m research.run_weekly_control
Optional --coverage CSV: day,complete (true/false), one row for EVERY exchange
session through the last observed market day, including sessions with no signals.
Without it, the price file's pre-holdout dates are a coverage *proxy* only.
"""
import argparse
from pathlib import Path
import json

import pandas as pd

from research.weekly_control import weekly_control
from strategy.long_entries import Breakout, Pullback
from validation.splits import HOLDOUT_START

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("Open", "High", "Low", "Close")


def read_inputs(cases_path, prices_path, coverage_path=None):
    cases = pd.read_parquet(cases_path)
    cases["day"] = pd.to_datetime(cases["day"])
    cases = cases.loc[cases.day < HOLDOUT_START].copy()
    cases["ticker"] = cases.ticker.str.strip().str.upper()
    if cases.empty or cases.day.isna().any() or cases.ticker.isna().any():
        raise ValueError("No usable pre-holdout cases")
    # Only use OHLC fields, not target labels or outcome-derived tuning.
    raw = pd.read_parquet(prices_path)
    if not isinstance(raw.columns, pd.MultiIndex) or raw.columns.nlevels != 2:
        raise ValueError("Expected (field, ticker) price columns")
    raw.index = pd.DatetimeIndex(raw.index)
    raw = raw.loc[raw.index < HOLDOUT_START].sort_index()
    if not raw.index.is_unique or raw.empty or raw.index.hasnans:
        raise ValueError("Invalid price index")
    prices = {}
    for ticker in cases.ticker.unique():
        if all((f, ticker) in raw for f in FIELDS):
            prices[ticker] = raw.xs(ticker, axis=1, level=1)[list(FIELDS)].astype(float)
    if not prices:
        raise ValueError("No prices for candidate tickers")
    if coverage_path is not None:
        coverage = pd.read_csv(coverage_path, dtype=str, keep_default_na=False)
        if set(coverage) != {"day", "complete"}:
            raise ValueError("CSV must have day and complete columns")
        coverage["day"] = pd.to_datetime(coverage.day)
        coverage = coverage.loc[coverage.day < HOLDOUT_START].sort_values("day")
        if coverage.day.isna().any() or coverage.day.duplicated().any() or not coverage.complete.isin(["true", "false"]).all():
            raise ValueError("Coverage must contain unique dates and true/false")
        calendar = pd.DatetimeIndex(coverage.day)
        flags = {d: x == "true" for d, x in zip(calendar, coverage.complete)}
        provenance = "Explicit session coverage CSV; completeness depends on its source."
    else:
        # Keep zero-candidate days, unlike deriving dates from entry_cases.
        # The file cannot prove that a missing market-wide session was downloaded.
        calendar = raw.index
        available = raw["Close"].notna().any(axis=1)
        flags = {day: bool(available.at[day]) for day in calendar}
        provenance = "Price-index proxy only: verified daily universe coverage is UNAVAILABLE."
    if calendar.empty or calendar[-1] > raw.index[-1] or calendar[0] < raw.index[0]:
        raise ValueError("Coverage calendar must be within the observed prices")
    if not cases.loc[cases.day.between(calendar[0], calendar[-1]), "day"].isin(calendar).all():
        raise ValueError("A candidate has no matching session in the coverage calendar")
    prices = {t: frame.reindex(calendar) for t, frame in prices.items()}
    return cases, prices, calendar, flags, provenance


def experiment(cases, prices, calendar, flags, start="2016-01-04", stop=None,
               pullback_floor=1.247, breakout_floor=1.974):
    """Fixed predeclared rule/floor combinations from Claude's #98 comment.

    Published calibrated floors are rounded; pass exact values if available.
    No evaluation-period tuning happens here.
    """
    end = calendar[-1]
    if end >= HOLDOUT_START:
        raise ValueError("Frozen sample is not a development input")
    # Entry is on the next session and the full six calendar months must be observed.
    mature = calendar[:-1][calendar[1:] + pd.DateOffset(months=6) <= end]
    days = mature[mature >= pd.Timestamp(start)]
    if stop is not None:
        days = days[days <= pd.Timestamp(stop)]
    if days.empty:
        raise ValueError("No mature decision sessions")
    coverage = {d: flags[d] for d in days}
    if not 0 <= pullback_floor or not 1.5 <= breakout_floor:
        raise ValueError("Calibrated floor cannot be below the rule minimum")
    specs = [("Pullback(0.05)", Pullback(.05), "2013–2015 reference", pullback_floor),
             ("Pullback(0.05)", Pullback(.05), "minimum", 0.),
             ("Breakout(126; 1.5)", Breakout(126, 1.5), "2013–2015 reference", breakout_floor),
             ("Breakout(126; 1.5)", Breakout(126, 1.5), "minimum", 1.5)]
    results = []
    for name, rule, label, floor in specs:
        result = weekly_control(cases, rule, float(floor), coverage, prices, calendar, end)
        results.append(dict(rule=name, floor_label=label, floor=float(floor), **result))
    return days, end, results


def markdown(days, end, results, provenance):
    def pct(value):
        return "—" if value is None else f"{100 * value:.1f}%"
    lines = ["# Heti jelzések: fix és adaptív küszöb (#79)", "",
             f"Döntési időszak: {days[0].date()} – {days[-1].date()}, követés: {end.date()}.",
             provenance, "",
             "A két szabály és az előzetesen közzétett (kerekített) küszöbök rögzítettek. "
             "Nincs hangolás a jelentés időszakán. A fix ágnak nincs heti plafonja, az adaptív ágnak három; a gyenge jelzés kedvéért nem csökkentjük a minimumot.",
             "",
             "Ez fejlesztési vizsgálat, nem független igazolás és nem vételi ajánlás. "
             "A mai részvénylistából eredő túlélési torzítás (#31) mindkét ágat érinti. A #44 fagyasztott szabálya és mintája változatlan.",
             "",
             "| Szabály | Küszöb | Ág | Jelzés | Heti átlag | 2–3/hét | Üres hét | Max. szünet | Célár | Nettó átlag | Súlyos veszteség | Függő / ismeretlen / nem teljesült |",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for result in results:
        for arm in ("fixed", "adaptive"):
            m = result[arm]["metrics"]
            lines.append(f"| {result['rule']} | {result['floor_label']} ({result['floor']:g}) | {arm} | {m['signals']} | {m['average']:.2f} | {pct(m['ideal'])} | {m['empty']} | {m['gap']} | {pct(m['hit'])} | {pct(m['expected_net'])} | {m['severe']} | {m['pending']} / {m['unknown']} / {m['signals'] - m['filled']} |")
    lines += ["", "**A maximális számla-visszaesés nem összehasonlítható:** ugyanannyi hely mellett a két ág eltérő számú ügyletet nyit, ezért a tőkelekötés eltér. A diagnosztikai értékek a JSON-ban vannak.",
              "", "## Összehasonlítás (#77)", "", "| Szabály / küszöb | Találati arány különbségének 95%-os tartománya (százalékpont) | Javulás igazolt? |", "|---|---|---|"]
    for result in results:
        gate = result["comparison"]
        ci = gate["hit_delta_ci95"]
        interval = "—" if ci is None else f"{100*ci[0]:+.2f} – {100*ci[1]:+.2f}"
        lines.append(f"| {result['rule']} / {result['floor']:g} | {interval} | {'igen' if gate['improved'] else 'nem'} |")
    lines += ["", "A napi naplók, kimaradó hetek okai, harmadik jelzés küszöbszintjei, hiányzó napok és a teljes mérőszámok a kísérő JSON-ban. "
              "A fedezettségi proxy nem bizonyítja a teljes körű adatlefedettséget. A találati arány csak a lezárt, ismert ügyletekre vonatkozik.", ""]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cases", type=Path, default=ROOT / "data/entry_cases.parquet")
    p.add_argument("--prices", type=Path, default=ROOT / "data/prices_all.parquet")
    p.add_argument("--coverage", type=Path, default=None, help="Explicit day,complete CSV (recommended)")
    p.add_argument("--start", default="2016-01-04")
    p.add_argument("--stop", default=None, help="Last decision day, must be mature")
    p.add_argument("--pullback-floor", type=float, default=1.247)
    p.add_argument("--breakout-floor", type=float, default=1.974)
    p.add_argument("--output", type=Path, default=ROOT / "reports/weekly_control_run.md")
    args = p.parse_args(argv)
    cases, prices, calendar, flags, provenance = read_inputs(args.cases, args.prices, args.coverage)
    days, end, results = experiment(cases, prices, calendar, flags, args.start, args.stop, args.pullback_floor, args.breakout_floor)
    if args.coverage is None:
        for result in results:
            result["comparison"]["complete"] = False  # proxy is never verified coverage
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(markdown(days, end, results, provenance), encoding="utf-8")
    args.output.with_suffix(".json").write_text(json.dumps(
        dict(provenance=provenance, explicit_coverage=args.coverage is not None, days=[str(d.date()) for d in days],
             market_end=str(end.date()), runs=results), default=str, allow_nan=False, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
