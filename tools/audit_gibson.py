"""Generate a baseline comparison against Gibson Figures 13-18.

The figures contain no data labels, so their NPW values below are approximate
visual readings in $million.  Published unit counts and PBPs are exact values
from Tables IV-VIII and Sections 7.1-7.3.
"""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gibson_chp.model import Configuration, evaluate_configuration  # noqa: E402


SCENARIOS = ["No carbon pricing", "Carbon pricing", "Carbon price repealed"]

FC_COUNTS = {
    "Small - dairy": {
        1: [1, 1, 1], 2: [1, 1, 1], 3: [12, 13, 12], 4: [1, 1, 1],
        5: [1, 1, 1], 6: [1, 1, 1], 7: [1, 1, 1], 8: [1, 1, 1],
        9: [23, 23, 20], 10: [1, 1, 1], 11: [1, 1, 1],
    },
    "Medium - library": {
        1: [7, 7, 7], 2: [1, 1, 1], 3: [75, 76, 75], 4: [4, 4, 4],
        5: [1, 1, 1], 6: [3, 3, 3], 7: [1, 1, 1], 8: [2, 2, 2],
        9: [133, 133, 133], 10: [7, 7, 7], 11: [3, 3, 3],
    },
    "Large - mixed-use complex": {
        1: [143, 146, 143], 2: [16, 17, 16], 3: [1736, 1739, 1736],
        4: [87, 88, 87], 5: [6, 6, 6], 6: [59, 59, 59], 7: [15, 15, 15],
        8: [40, 40, 40], 9: [3282, 3282, 3280], 10: [173, 174, 173],
        11: [81, 82, 81],
    },
}

MT_COUNTS = {
    "Small - dairy": {1: 4, 2: 2, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 1},
    "Medium - library": {1: 25, 2: 12, 3: 8, 4: 8, 5: 4, 6: 3, 7: 2, 8: 1, 9: 1},
}

# Approximate readings from the plotted axes, ordered no-carbon/carbon/repealed.
FC_NPW = {
    "Small - dairy": {
        1: [-0.05, 0.02, -0.08], 3: [0.03, 0.10, 0.01],
        4: [-0.40, -0.35, -0.45], 6: [-1.20, -1.15, -1.25],
        9: [-0.50, -0.47, -0.55], 10: [-0.50, -0.47, -0.55],
        11: [-0.95, -0.92, -1.00],
    },
    "Medium - library": {
        1: [0.20, 0.65, 0.00], 2: [-1.10, -0.80, -1.30],
        3: [0.70, 1.20, 0.50], 4: [0.60, 1.10, 0.40],
        6: [-1.90, -1.60, -2.10], 7: [-2.90, -2.60, -3.10],
        8: [-3.30, -3.00, -3.50], 9: [-2.80, -2.60, -3.00],
        10: [-0.50, -0.25, -0.60], 11: [-3.40, -3.20, -3.60],
    },
    "Large - mixed-use complex": {
        1: [-15, -8, -18], 2: [-35, -28, -40], 3: [10, 23, 4],
        4: [10, 22, 5], 6: [-60, -57, -64], 7: [-60, -58, -65],
        8: [-88, -85, -92], 9: [-68, -65, -72], 10: [-42, -38, -47],
        11: [-68, -65, -72],
    },
}

MT_NPW = {
    "Small - dairy": {
        1: [-0.77, -0.76, -0.78], 2: [-0.47, -0.45, -0.48],
        3: [-0.49, -0.48, -0.50], 4: [-0.52, -0.51, -0.54],
        5: [-0.28, -0.23, -0.29], 6: [-0.68, -0.67, -0.70],
    },
    "Medium - library": {
        1: [-5.0, -4.9, -5.0], 2: [-3.05, -3.00, -3.10],
        3: [-2.45, -2.35, -2.50], 4: [-3.00, -2.95, -3.05],
        5: [-1.00, -0.85, -1.10], 6: [-2.30, -2.20, -2.35],
        7: [-2.00, -1.90, -2.10], 8: [-0.75, -0.55, -0.85],
        9: [-1.20, -1.10, -1.30],
    },
}

PBP = {
    ("Small - dairy", "Fuel cell", 3): [9.2, 7.9, 9.8],
    ("Medium - library", "Fuel cell", 3): [7.7, 6.7, 8.2],
    ("Large - mixed-use complex", "Fuel cell", 3): [8.4, 7.2, 8.8],
    ("Large - mixed-use complex", "Gas turbine", None): [1.5, 1.3, 1.6],
}

GT_NPW = {
    15.0: [-69, -60, -64], 16.0: [-62, -51, -56], 17.0: [-56, -44, -50],
    18.15: [-53, -40, -47], 19.0: [-56, -43, -50], 20.0: [-61, -48, -55],
}


def add_row(rows, figure, consumer, family, code, scenario_i, size, published_npw):
    scenario = SCENARIOS[scenario_i]
    config = (Configuration(family, gas_turbine_power_kw=size)
              if family == "Gas turbine" else
              Configuration(family, model_code=code, units=int(size)))
    result = evaluate_configuration(config, consumer, scenario, pl_step=5.0)
    reported_pbp = PBP.get((consumer, family, code), [None, None, None])[scenario_i]
    if family == "Gas turbine" and abs(size - 18150.0) > 1e-9:
        reported_pbp = None
    rows.append({
        "figure": figure, "case": consumer, "technology": family,
        "model_code": code, "scenario": scenario, "published_size": size,
        "published_npw_million_approx": published_npw,
        "calculated_npw_million": result.npw / 1e6,
        "npw_difference_million": result.npw / 1e6 - published_npw,
        "published_pbp_years": reported_pbp,
        "calculated_pbp_years": result.pbp_years,
    })


def main():
    rows = []
    for consumer, figure in [("Small - dairy", 13), ("Medium - library", 15),
                             ("Large - mixed-use complex", 17)]:
        for code, values in FC_NPW[consumer].items():
            for s, target in enumerate(values):
                add_row(rows, figure, consumer, "Fuel cell", code, s,
                        FC_COUNTS[consumer][code][s], target)
    for consumer, figure in [("Small - dairy", 14), ("Medium - library", 16)]:
        for code, values in MT_NPW[consumer].items():
            for s, target in enumerate(values):
                add_row(rows, figure, consumer, "Microturbine", code, s,
                        MT_COUNTS[consumer][code], target)
    for capacity_mw, values in GT_NPW.items():
        for s, target in enumerate(values):
            add_row(rows, 18, "Large - mixed-use complex", "Gas turbine", None,
                    s, capacity_mw * 1000.0, target)
    frame = pd.DataFrame(rows)
    frame.to_csv(ROOT / "validation_report.csv", index=False)
    print(frame.groupby("figure").agg(rows=("figure", "size"),
                                       mean_abs_error_million=("npw_difference_million", lambda x: x.abs().mean()),
                                       sign_matches=("published_npw_million_approx", lambda x: 0)).to_string())


if __name__ == "__main__":
    main()
