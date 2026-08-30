"""All 26 numbered equations from Gibson et al. (2016)."""

from __future__ import annotations

import math


def eq1_sofc_eff_ratio(pl): return -286.8 * pl ** -0.2421 + 193.7
def eq2_sofc_heat_ratio(pl): return 8.063e-8 * pl ** 4.462 + 32.31
def eq3_sofc_fuel_ratio(pl): return 0.003564 * pl ** 2.17 + 22.66

def eq4_pemfc_eff_ratio(pl): return 6.038e-5 * pl ** 3 - 0.01366 * pl ** 2 + 0.9048 * pl + 85.82
def eq5_pemfc_heat_ratio(pl): return 0.01066 * pl ** 1.967 + 7.76
def eq6_pemfc_fuel_ratio(pl): return 0.0003954 * pl ** 3 - 0.06901 * pl ** 2 + 4.444 * pl - 49.73

def eq7_mcfc_eff_ratio(pl): return -0.0002545 * pl ** 3 + 0.05824 * pl ** 2 - 4.835 * pl + 256.8
def eq8_mcfc_heat_ratio(pl): return 5.952e-5 * pl ** 3 - 0.01145 * pl ** 2 + 1.579 * pl - 2.9
def eq9_mcfc_fuel_ratio(pl): return -1.171e-4 * pl ** 3 + 0.02405 * pl ** 2 - 0.5615 * pl + 32.25

def eq10_pafc_eff_ratio(pl): return 113.0 * math.exp(-0.001308 * pl) - 171.9 * math.exp(-0.07285 * pl)
def eq11_pafc_heat_ratio(pl): return 0.005077 * pl ** 2.069 + 30.35
def eq12_pafc_fuel_ratio(pl): return -2124.0 * pl ** -0.7511 + 166.8

def eq13_mt_eff_ratio(pl): return 109.7 * math.exp(-0.000519 * pl) - 75.61 * math.exp(-0.0291 * pl)
def eq14_mt_fuel_ratio(pl): return 37.67 * math.exp(0.009828 * pl) - 33.29 * math.exp(-0.03738 * pl)
def eq15_mt_exhaust_flow_ratio(pl): return 4.507 * pl ** 0.6261 + 19.35
def eq16_mt_exhaust_temp_ratio(pl): return 0.232 * pl ** 0.9515 + 81.29

def eq17_gt_fuel_ratio(pl): return 0.4772 * math.exp(0.007565 * pl) - 0.2123 * math.exp(-0.02677 * pl)
def eq18_gt_eff_ratio(pl): return -0.006536 * pl ** 2 + 1.378 * pl + 26.61
def eq19_gt_nominal_efficiency(power_kw): return -189.6 * power_kw ** -0.3125 + 42.57

# Eq. 20 is implemented as the discounted cash-flow schedule in model.py.
def eq20_npw(capital_cost, annual_net_profits, rate, salvage_value=0.0, replacements=None):
    replacements = replacements or {}
    lifetime = len(annual_net_profits)
    return (
        -capital_cost
        + sum((profit - replacements.get(year, 0.0)) / (1.0 + rate) ** year
              for year, profit in enumerate(annual_net_profits, start=1))
        + salvage_value / (1.0 + rate) ** lifetime
    )


# Eq. 21: first n for which discounted NAP plus discounted hypothetical salvage
# recovers the initial capital.  The paper's reported PBPs show that the
# separate year-5 replacement charge used in Eq. 20 is not deducted here.
# Linear interpolation gives a fractional-year estimate.
def eq21_payback(capital_cost, annual_net_profits, rate, salvage_value=0.0):
    """Solve Eq. 21 for the first fractional year ``n``.

    Within a partial year, the corresponding annual profit is accrued in
    proportion to the elapsed fraction and discounted at ``n``.  This is a
    transparent continuous-time bridge for the paper's non-integer PBPs.
    """
    profits = list(annual_net_profits)

    def balance(n):
        full_years = int(math.floor(n + 1e-12))
        value = sum(profits[y - 1] / (1.0 + rate) ** y
                    for y in range(1, min(full_years, len(profits)) + 1))
        fraction = n - full_years
        if fraction > 1e-12 and full_years < len(profits):
            value += fraction * profits[full_years] / (1.0 + rate) ** n
        value += salvage_value / (1.0 + rate) ** n
        return value - capital_cost

    if balance(0.0) >= 0.0:
        return 0.0
    for upper in range(1, len(profits) + 1):
        lower = upper - 1.0
        if balance(upper) >= 0.0:
            for _ in range(80):
                middle = 0.5 * (lower + upper)
                if balance(middle) >= 0.0:
                    upper = middle
                else:
                    lower = middle
            return 0.5 * (lower + upper)
    return None


def eq22_microturbine_capital(power_kw): return 4017.0 * power_kw ** 0.7
def eq23_gas_turbine_capital_per_kw(power_kw): return -0.014 * power_kw + 600.0
def eq24_generator_capital(power_kw): return 60.0 * power_kw ** 0.95
def eq25_hrb_capital_per_kw(): return 225.0
def eq26_backup_boiler_capital(heat_kw): return 205.0 * heat_kw ** 0.13


FC_EQUATIONS = {
    "SOFC": (eq1_sofc_eff_ratio, eq2_sofc_heat_ratio, eq3_sofc_fuel_ratio, 25.0),
    "PEMFC": (eq4_pemfc_eff_ratio, eq5_pemfc_heat_ratio, eq6_pemfc_fuel_ratio, 25.0),
    "MCFC": (eq7_mcfc_eff_ratio, eq8_mcfc_heat_ratio, eq9_mcfc_fuel_ratio, 50.0),
    "PAFC": (eq10_pafc_eff_ratio, eq11_pafc_heat_ratio, eq12_pafc_fuel_ratio, 50.0),
}

EQUATION_CATALOG = [
    (1, "SOFC", "Electrical-efficiency ratio", "-286.8 PL^-0.2421 + 193.7", "25-100%"),
    (2, "SOFC", "Heat-output ratio", "8.063e-8 PL^4.462 + 32.31", "25-100%"),
    (3, "SOFC", "Fuel-flow ratio", "0.003564 PL^2.17 + 22.66", "25-100%"),
    (4, "PEMFC", "Electrical-efficiency ratio", "6.038e-5 PL^3 - 0.01366 PL^2 + 0.9048 PL + 85.82", "25-100%"),
    (5, "PEMFC", "Heat-output ratio", "0.01066 PL^1.967 + 7.76", "25-100%"),
    (6, "PEMFC", "Fuel-flow ratio", "0.0003954 PL^3 - 0.06901 PL^2 + 4.444 PL - 49.73", "25-100%"),
    (7, "MCFC", "Electrical-efficiency ratio", "-0.0002545 PL^3 + 0.05824 PL^2 - 4.835 PL + 256.8", "50-100%"),
    (8, "MCFC", "Heat-output ratio", "5.952e-5 PL^3 - 0.01145 PL^2 + 1.579 PL - 2.9", "50-100%"),
    (9, "MCFC", "Fuel-flow ratio", "-1.171e-4 PL^3 + 0.02405 PL^2 - 0.5615 PL + 32.25", "50-100%"),
    (10, "PAFC", "Electrical-efficiency ratio", "113 exp(-0.001308 PL) - 171.9 exp(-0.07285 PL)", "50-100%"),
    (11, "PAFC", "Heat-output ratio", "0.005077 PL^2.069 + 30.35", "50-100%"),
    (12, "PAFC", "Fuel-flow ratio", "-2124 PL^-0.7511 + 166.8", "50-100%"),
    (13, "Microturbine", "Efficiency ratio", "109.7 exp(-0.000519 PL) - 75.61 exp(-0.0291 PL)", "Article does not restate range"),
    (14, "Microturbine", "Fuel-flow ratio", "37.67 exp(0.009828 PL) - 33.29 exp(-0.03738 PL)", "Article does not restate range"),
    (15, "Microturbine", "Exhaust-flow ratio", "4.507 PL^0.6261 + 19.35", "Article does not restate range"),
    (16, "Microturbine", "Exhaust-temperature ratio", "0.232 PL^0.9515 + 81.29", "Article does not restate range"),
    (17, "Gas turbine", "Fuel-flow ratio", "0.4772 exp(0.007565 PL) - 0.2123 exp(-0.02677 PL)", "Article does not restate range"),
    (18, "Gas turbine", "Efficiency ratio", "-0.006536 PL^2 + 1.378 PL + 26.61", "Article does not restate range"),
    (19, "Gas turbine", "Nominal efficiency", "-189.6 Pnom^-0.3125 + 42.57", "Pnom in kW"),
    (20, "Economic", "Net present worth", "Discounted operating terms + salvage - capital", "Lifetime"),
    (21, "Economic", "Payback period", "Discounted NAP + discounted salvage = capital", "Nonlinear root"),
    (22, "Microturbine", "Prime-mover capital", "4017 Pnom^0.7", "$"),
    (23, "Gas turbine", "Prime-mover capital", "-0.014 Pnom + 600", "$/kW"),
    (24, "Generator", "Generator capital", "60 Pnom^0.95", "$"),
    (25, "Heat recovery boiler", "Capital", "225", "$/kW_GT,Nom"),
    (26, "Back-up boiler", "Capital", "205 H_BUB^0.13", "$"),
]
