"""Run python -m research.loss_calibration with the same local inputs as #36."""
import sys

import pandas as pd

from research.calibration_audit import render
from research.loss_extended import D, extended_ranks, with_distress
from research.downside_report import FIRST_YEAR
from risk.downside import daily_ranks, models
from validation.calibration import platt
from validation.splits import walk_forward


def forecasts(d):
    """Train on the full #36 universe. Judge on signal days, including unknowns in coverage."""
    x = extended_ranks(d, daily_ranks(d))
    weight = 1 / d.groupby("day").ticker.transform("size")
    valid = (d.known & ~d.ambiguous & d.loss.notna()).to_numpy(bool)
    for name in models():
        blocks = []
        for year, train, cal, test in walk_forward(d.day, d.deadline, FIRST_YEAR):
            train &= valid
            cal &= valid & d.signal.to_numpy(bool)
            test &= d.signal.to_numpy(bool)
            if not test.any():
                continue
            if d.loc[train, "loss"].nunique() != 2 or not cal.any():
                raise ValueError(f"Insufficient training or signal-day calibration data for {year}")
            w = weight[train]
            model = models()[name]
            model.fit(x[train], d.loss[train], sample_weight=w / w.mean())
            adjust = platt(model.predict_proba(x[cal])[:, 1], d.loss[cal])
            raw = model.predict_proba(x[test])[:, 1]
            blocks.append(pd.DataFrame(dict(day=d.day[test], raw=raw, calibrated=adjust(raw),
                                            actual=d.loss[test].astype(float).where(valid[test]))))
        empty = pd.DataFrame(columns=["day", "raw", "calibrated", "actual"])
        yield name, pd.concat(blocks) if blocks else empty


def report(d):
    return render(["# A bővített veszteségmodellek kalibrálása (#36, #41)", "",
                   "Futtatás a #36 bemeneteivel: `python -m research.loss_calibration`.",
                   "A célár vagy lejárat előtti legalább 20%-os esést vizsgáljuk. A napi rangok csak bemenetek.",
                   "A #36 teljes tanítómintáját használjuk. A tesztév előtti két év lezárt jeles napi esetein Platt-kalibrálást végzünk.",
                   "Csak jeles napokon mérünk. Az ismeretlen és eldönthetetlen esetek csak a lefedettségben számítanak.",
                   "A 95%-os tartomány 4000 epizódonkénti újramintázásból készül. Az utolsó sor a legalább 90%-os veszteségbecsléseket összesíti.",
                   "A minta eltér a #33 jelöltjeitől, ezért a két riport Brier-értékei közvetlenül nem összehasonlíthatók.", ""],
                  forecasts(d))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    cases = pd.read_parquet(D / "downside_cases.parquet")
    panel = pd.read_parquet(D / "fund_panel.parquet")
    print(report(with_distress(cases, panel)), end="")
