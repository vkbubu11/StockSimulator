"""Run python -m research.calibration_audit data/training-v1 with #33 inputs and #34 prices."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from research.model_compare import FIRST_YEAR, pool
from risk.models import fit, score
from validation.calibration import brier, platt
from validation.splits import episodes, walk_forward


def estimates(d, outcome, first_year=FIRST_YEAR):
    """Two independent logistic baselines with #34 inputs. Never fit a rank as a probability."""
    if outcome not in ("target", "loss20"):
        raise ValueError("Expected a binary event")
    valid = (d.known & ~d.ambiguous & d[outcome].notna()).to_numpy(bool)
    weight = 1 / d.groupby("day").ticker.transform("size")
    blocks = []
    for year, train, cal, test in walk_forward(d.day, d.deadline, first_year):
        train &= valid
        cal &= valid
        if d.loc[train, outcome].nunique() < 2 or not cal.any():
            raise ValueError(f"Insufficient training or calibration observations for {year}")
        w = weight[train]
        model = fit("logistic", d[train], d.loc[train, outcome], w / w.mean())
        adjust = platt(score(model, d[cal]), d.loc[cal, outcome])
        raw = score(model, d[test])
        blocks.append(pd.DataFrame(dict(day=d.day[test], raw=raw, calibrated=adjust(raw),
                                        actual=d[outcome].where(valid)[test])))
    return pd.concat(blocks) if blocks else pd.DataFrame(columns=["day", "raw", "calibrated", "actual"])


def bands(d):
    """Keep unknown outcomes in coverage. Resample whole episodes defined before binning."""
    if d.empty:
        return []
    d = d.assign(ep=episodes(d.day))
    rows = []
    for low, high in [(0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, .9), (.9, .95), (.95, 1), (.9, 1)]:
        p = d.calibrated
        part = d[(p >= low) & ((p < high) if high < 1 else (p <= high))]
        known = part.dropna(subset=["actual"])
        g = known.groupby("ep").actual.agg(["sum", "size"]).to_numpy(float)
        ci = None
        if len(g) >= 2 and known.actual.nunique() > 1:
            draw = np.random.default_rng(41).integers(len(g), size=(4000, len(g)))
            counts = g[draw].sum(axis=1)
            ci = np.quantile(counts[:, 0] / counts[:, 1], [.025, .975])
        rows.append((low, high, len(part), len(known), len(g), known.calibrated.mean(),
                     known.actual.mean(), ci))
    return rows


def report(d):
    lines = ["# Kalibrálás külön időablakban (#41)", "",
             "Futtatás: `python -m research.calibration_audit data/training-v1` a #33 és #34 bemeneteivel.",
             "A #34 logisztikus modelljét két eseményre külön tanítjuk. A második a −20% célár előtti elérésének alapmodellje, a #36 bővítése nélkül.",
             "A tesztévet megelőző két évben induló, addig lezárt eseteken Platt-kalibrálást végzünk. A tanítás csak ennél korábban lezárt eseteket használ.",
             "A #33 történelmi részvénylistája közelítés. Ez fejlesztési mérés az összes szűrt jelöltön, a végső tesztminta érintetlen marad.",
             "Ha a célár és a veszteséghatár érintési sorrendje eldönthetetlen, az eset csak az összesített darabszámban szerepel. Mindkét modell tanításából, kalibrálásából és értékeléséből kiesik.",
             "A sávok balról zártak, 100% is beleszámít. Az utolsó sor összesítés. A becslés és a tény az értékelhető esetekre vonatkozik.",
             "A 95%-os tartomány 4000 epizódonkénti újramintázásból származik. Két epizód vagy kétféle kimenet hiányában nem közlünk tartományt.", ""]
    return render(lines, ((event, estimates(d, event)) for event in ("target", "loss20")))


def render(lines, forecasts):
    for event, z in forecasts:
        k = z.dropna(subset=["actual"])
        lines += [f"## {event}", ""]
        if k.empty:
            lines += ["Nincs értékelhető eset.", ""]
            continue
        lines += [f"{z.day.min():%Y-%m-%d} – {z.day.max():%Y-%m-%d}. Brier előtte {brier(k.raw, k.actual):.5f}, utána {brier(k.calibrated, k.actual):.5f}. A kisebb érték jobb.", ""]
        if event == "target":
            high = k.calibrated >= .9
            if high.any() and not high.all():
                above = k.loc[high, "actual"].mean()
                below = k.loc[~high, "actual"].mean()
                if above <= below:
                    lines += [f"A legalább 90%-os becslésű jelöltek találati aránya ({above:.2%}) ezen a mintán nem magasabb a többiekénél ({below:.2%}).", ""]
        lines += ["| Sáv | Összes | Értékelhető | Epizód | Becslés | Tény | 95% |",
                  "|---|---:|---:|---:|---:|---:|---|"]
        for lo, hi, n, m, e, pred, obs, ci in bands(z):
            values = f"{pred:.2%} | {obs:.2%}" if m else "– | –"
            interval = "–" if ci is None else f"{ci[0]:.2%} – {ci[1]:.2%}"
            lines.append(f"| {lo:.0%}–{hi:.0%} | {n} | {m} | {e} | {values} | {interval} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    cases = pool(folder)
    labels = pd.read_parquet(folder / "labels.parquet")
    if not cases[["day", "ticker"]].equals(labels.loc[cases.index, ["day", "ticker"]].astype({"ticker": str})):
        raise ValueError("Feature and label keys differ")
    print(report(cases.join(labels[["target", "ambiguous"]])), end="")
