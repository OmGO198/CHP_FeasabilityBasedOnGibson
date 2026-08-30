"""Sizing, monthly dispatch and economic evaluation.

The model follows the published calculation sequence but exposes the bridges
that Gibson et al. did not fully tabulate. It is intended for learning and
screening, not procurement.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd

from .data import (
    CONSUMERS, DAYS_IN_MONTH, ECONOMIC_DEFAULTS, FUEL_CELL_COSTS,
    FUEL_CELLS, HOURS_IN_MONTH, MICROTURBINES, MONTHS, PRICE_ANCHORS,
)
from .equations import (
    FC_EQUATIONS, eq13_mt_eff_ratio, eq14_mt_fuel_ratio,
    eq15_mt_exhaust_flow_ratio, eq16_mt_exhaust_temp_ratio,
    eq17_gt_fuel_ratio, eq18_gt_eff_ratio, eq19_gt_nominal_efficiency,
    eq20_npw, eq21_payback, eq22_microturbine_capital,
    eq23_gas_turbine_capital_per_kw, eq24_generator_capital,
    eq25_hrb_capital_per_kw, eq26_backup_boiler_capital,
)


@dataclass(frozen=True)
class Configuration:
    family: str
    model_code: int | None = None
    units: int = 1
    gas_turbine_power_kw: float | None = None


@dataclass
class Evaluation:
    configuration: Configuration
    consumer: str
    scenario: str
    connection: str
    capital_cost: float
    salvage_value: float
    npw: float
    pbp_years: float | None
    lifetime_years: int
    annual: pd.DataFrame
    dispatch: pd.DataFrame
    notes: list[str]


def interpolate_prices(scenario: str, year: int, multipliers: dict | None = None) -> dict:
    anchors = PRICE_ANCHORS[scenario]
    years = sorted(anchors)
    if year <= years[0]: lo = hi = years[0]
    elif year >= years[-1]: lo = hi = years[-1]
    else:
        lo = max(y for y in years if y <= year)
        hi = min(y for y in years if y >= year)
    fraction = 0.0 if lo == hi else (year - lo) / (hi - lo)
    out = {k: anchors[lo][k] + fraction * (anchors[hi][k] - anchors[lo][k]) for k in anchors[lo]}
    multipliers = multipliers or {}
    out["buy_mwh"] *= multipliers.get("electricity", 1.0)
    out["sell_mwh"] *= multipliers.get("feed_in", 1.0)
    out["gas_gj"] *= multipliers.get("gas", 1.0)
    out["buy_kwh"] = out["buy_mwh"] / 1000.0
    out["sell_kwh"] = out["sell_mwh"] / 1000.0
    out["heat_kwh"] = out["gas_gj"] * 0.0036 / ECONOMIC_DEFAULTS["backup_boiler_efficiency"]
    return out


def _spec(config: Configuration) -> dict:
    if config.family == "Fuel cell":
        base = FUEL_CELLS[config.model_code]
        return {**base, "installed_power_kw": base["power_kw"] * config.units,
                "technology": base["type"], "lifetime": ECONOMIC_DEFAULTS["fuel_cell_lifetime_years"],
                "min_pl": FC_EQUATIONS[base["type"]][3]}
    if config.family == "Microturbine":
        base = MICROTURBINES[config.model_code]
        return {**base, "installed_power_kw": base["power_kw"] * config.units,
                "technology": "Microturbine", "lifetime": ECONOMIC_DEFAULTS["microturbine_lifetime_years"],
                "min_pl": 10.0}
    if config.family == "Gas turbine":
        p = float(config.gas_turbine_power_kw)
        return {"power_kw": p, "installed_power_kw": p, "efficiency_pct": eq19_gt_nominal_efficiency(p),
                "technology": "Gas turbine", "lifetime": ECONOMIC_DEFAULTS["gas_turbine_lifetime_years"],
                "min_pl": 10.0}
    raise ValueError(f"Unknown family: {config.family}")


def performance_at_load(config: Configuration, pl: float) -> dict:
    s = _spec(config)
    installed = s["installed_power_kw"]
    electric_kw = installed * pl / 100.0
    notes = []
    if config.family == "Fuel cell":
        eff_fn, heat_fn, fuel_fn, _ = FC_EQUATIONS[s["type"]]
        efficiency_pct = s["efficiency_pct"] * eff_fn(pl) / 100.0
        heat_kw = s["heat_kw"] * config.units * heat_fn(pl) / 100.0
        fuel_flow = s["fuel_flow_m3_s"] * config.units * fuel_fn(pl) / 100.0
        # Apply one fuel property to all Table II flow rates.  The former
        # model-specific back-calculation from efficiency changed the fuel
        # price from one commercial model to another and distorted Figure 15.
        fuel_power_kw = fuel_flow * ECONOMIC_DEFAULTS["natural_gas_energy_gj_per_m3"] * 1e6
        return {"electric_kw": electric_kw, "heat_kw": max(0.0, heat_kw),
                "fuel_power_kw": max(0.0, fuel_power_kw), "efficiency_pct": efficiency_pct,
                "fuel_flow_table_unit_s": fuel_flow, "notes": notes}

    if config.family == "Microturbine":
        nominal_fuel_kw = installed / (s["efficiency_pct"] / 100.0)
        fuel_power_kw = nominal_fuel_kw * eq14_mt_fuel_ratio(pl) / 100.0
        efficiency_pct = s["efficiency_pct"] * eq13_mt_eff_ratio(pl) / 100.0
        nominal_recoverable = max(nominal_fuel_kw - installed, 0.0) * ECONOMIC_DEFAULTS["heat_recovery_efficiency"]
        relative_exhaust_enthalpy = eq15_mt_exhaust_flow_ratio(pl) / 100.0 * eq16_mt_exhaust_temp_ratio(pl) / 100.0
        heat_kw = nominal_recoverable * relative_exhaust_enthalpy
        notes.append("Turbine heat is reconstructed from nominal energy balance and Eqs. 15-16; the article omits the full bridge.")
        return {"electric_kw": electric_kw, "heat_kw": max(0.0, heat_kw),
                "fuel_power_kw": max(0.0, fuel_power_kw), "efficiency_pct": efficiency_pct, "notes": notes}

    nominal_eff = s["efficiency_pct"] / 100.0
    nominal_fuel_kw = installed / nominal_eff
    fuel_power_kw = nominal_fuel_kw * eq17_gt_fuel_ratio(pl)
    efficiency_pct = s["efficiency_pct"] * eq18_gt_eff_ratio(pl) / 100.0
    heat_kw = max(fuel_power_kw - electric_kw, 0.0) * ECONOMIC_DEFAULTS["heat_recovery_efficiency"]
    notes.append("Gas-turbine heat is reconstructed by energy balance; Eqs. 17 and 18 are independent empirical fits.")
    return {"electric_kw": electric_kw, "heat_kw": heat_kw,
            "fuel_power_kw": max(0.0, fuel_power_kw), "efficiency_pct": efficiency_pct, "notes": notes}


def capital_cost(config: Configuration, max_heat_demand_kw: float, capital_multiplier: float = 1.0) -> tuple[float, dict]:
    s = _spec(config)
    p = s["installed_power_kw"]
    backup = eq26_backup_boiler_capital(max_heat_demand_kw)
    if config.family == "Fuel cell":
        prime = p * FUEL_CELL_COSTS[s["type"]]["capital_per_kw"]
        components = {"fuel_cell_chp": prime, "backup_boiler": backup}
    elif config.family == "Microturbine":
        prime = eq22_microturbine_capital(s["power_kw"]) * config.units
        generator = eq24_generator_capital(p)
        hrb = eq25_hrb_capital_per_kw() * p
        components = {"microturbine": prime, "generator": generator, "heat_recovery_boiler": hrb, "backup_boiler": backup}
    else:
        prime = eq23_gas_turbine_capital_per_kw(p) * p
        generator = eq24_generator_capital(p)
        hrb = eq25_hrb_capital_per_kw() * p
        components = {"gas_turbine": prime, "generator": generator, "heat_recovery_boiler": hrb, "backup_boiler": backup}
    components = {k: v * capital_multiplier for k, v in components.items()}
    return sum(components.values()), components


def _monthly_result(config, pl, demand_e, demand_h, hours, prices, connection):
    perf = performance_at_load(config, pl)
    electric = perf["electric_kw"]
    heat = perf["heat_kw"]
    self_used = min(electric, demand_e)
    grid = max(demand_e - electric, 0.0)
    excess = max(electric - demand_e, 0.0)
    exported = excess if connection == "Dual (buy + sell)" else 0.0
    curtailed = excess - exported
    useful_heat = min(heat, demand_h)
    backup_heat = max(demand_h - heat, 0.0)

    fuel_gj = perf["fuel_power_kw"] * hours * 0.0036
    backup_fuel_gj = backup_heat * hours * 0.0036 / ECONOMIC_DEFAULTS["backup_boiler_efficiency"]
    if config.family == "Fuel cell":
        om_rate = FUEL_CELL_COSTS[_spec(config)["type"]]["om_per_kwh"]
    elif config.family == "Microturbine":
        om_rate = ECONOMIC_DEFAULTS["microturbine_om_per_kwh"]
    else:
        om_rate = ECONOMIC_DEFAULTS["gas_turbine_om_per_kwh"]

    values = {
        "self_electric_value": self_used * hours * prices["buy_kwh"],
        "export_revenue": exported * hours * prices["sell_kwh"],
        "useful_heat_value": useful_heat * hours * prices["heat_kwh"],
        "grid_purchase_cost": grid * hours * prices["buy_kwh"],
        "chp_fuel_cost": fuel_gj * prices["gas_gj"],
        "backup_fuel_cost": backup_fuel_gj * prices["gas_gj"],
        "chp_om_cost": electric * hours * om_rate,
        "backup_om_cost": backup_heat * hours * ECONOMIC_DEFAULTS["backup_boiler_om_per_kwh_heat"],
    }
    nap = values["self_electric_value"] + values["export_revenue"] + values["useful_heat_value"] - sum(
        values[k] for k in ["grid_purchase_cost", "chp_fuel_cost", "backup_fuel_cost", "chp_om_cost", "backup_om_cost"]
    )
    return {"pl_pct": pl, "electric_kw": electric, "heat_kw": heat, "self_used_kw": self_used,
            "grid_kw": grid, "export_kw": exported, "curtailed_kw": curtailed,
            "useful_heat_kw": useful_heat, "backup_heat_kw": backup_heat,
            "efficiency_pct": perf["efficiency_pct"], "fuel_gj": fuel_gj,
            **values, "net_operating_profit": nap}


def _dispatch_year(config, consumer, scenario, connection, year, pl_step, multipliers):
    profile = CONSUMERS[consumer]
    prices = interpolate_prices(scenario, year, multipliers)
    min_pl = _spec(config)["min_pl"]
    loads = np.arange(min_pl, 100.0 + 0.5 * pl_step, pl_step)
    rows = []
    for i, month in enumerate(MONTHS):
        candidates = [_monthly_result(config, float(pl), profile["electric_kw"][i], profile["heat_kw"][i],
                                      HOURS_IN_MONTH[i], prices, connection) for pl in loads]
        best = max(candidates, key=lambda x: x["net_operating_profit"])
        rows.append({"year": year, "month": month, "hours": HOURS_IN_MONTH[i],
                     "electric_demand_kw": profile["electric_kw"][i], "heat_demand_kw": profile["heat_kw"][i],
                     "buy_price_per_kwh": prices["buy_kwh"], "gas_price_per_gj": prices["gas_gj"], **best})
    return pd.DataFrame(rows)


def evaluate_configuration(
    config: Configuration,
    consumer: str,
    scenario: str,
    connection: str = "Dual (buy + sell)",
    pl_step: float = 2.5,
    capital_multiplier: float = 1.0,
    price_multipliers: dict | None = None,
    discount_rate: float | None = None,
) -> Evaluation:
    s = _spec(config)
    rate = ECONOMIC_DEFAULTS["discount_rate"] if discount_rate is None else discount_rate
    lifetime = s["lifetime"]
    capital, components = capital_cost(config, max(CONSUMERS[consumer]["heat_kw"]), capital_multiplier)
    if config.family == "Fuel cell":
        initial_stack = components["fuel_cell_chp"] * ECONOMIC_DEFAULTS["fuel_cell_stack_replacement_fraction"]
        salvage = (capital - initial_stack) * ECONOMIC_DEFAULTS["salvage_fraction"]
    else:
        salvage = capital * ECONOMIC_DEFAULTS["salvage_fraction"]
    dispatches = []
    annual_rows = []
    for offset in range(lifetime):
        year = 2014 + offset
        dispatch = _dispatch_year(config, consumer, scenario, connection, year, pl_step, price_multipliers)
        dispatches.append(dispatch)
        annual_rows.append({"year": year, "net_operating_profit": dispatch["net_operating_profit"].sum(),
                            "electricity_generated_kwh": (dispatch["electric_kw"] * dispatch["hours"]).sum(),
                            "useful_heat_kwh": (dispatch["useful_heat_kw"] * dispatch["hours"]).sum(),
                            "grid_purchase_kwh": (dispatch["grid_kw"] * dispatch["hours"]).sum(),
                            "export_kwh": (dispatch["export_kw"] * dispatch["hours"]).sum(),
                            "fuel_gj": dispatch["fuel_gj"].sum()})
    annual = pd.DataFrame(annual_rows)
    replacements = {}
    if config.family == "Fuel cell":
        replacement_year = ECONOMIC_DEFAULTS["fuel_cell_stack_replacement_year"]
        fc_component = components["fuel_cell_chp"]
        replacements[replacement_year] = fc_component * ECONOMIC_DEFAULTS["fuel_cell_stack_replacement_fraction"]
    profits = annual["net_operating_profit"].tolist()
    npw = eq20_npw(capital, profits, rate, salvage, replacements)
    # Eq. 21 asks when annual profit plus salvage recovers the initial capital
    # investment.  Gibson's reported PBPs confirm that the year-5 stack
    # replacement is not deducted a second time in this PBP equation.
    pbp = eq21_payback(capital, profits, rate, salvage)
    annual["replacement_cost"] = [replacements.get(i, 0.0) for i in range(1, lifetime + 1)]
    annual["discounted_cash_flow"] = [
        (p - replacements.get(i, 0.0)) / (1 + rate) ** i for i, p in enumerate(profits, 1)
    ]
    annual["cumulative_discounted_operating_cf"] = annual["discounted_cash_flow"].cumsum()
    notes = []
    notes.extend(performance_at_load(config, max(s["min_pl"], 75.0))["notes"])
    return Evaluation(config, consumer, scenario, connection, capital, salvage, npw, pbp, lifetime,
                      annual, pd.concat(dispatches, ignore_index=True), list(dict.fromkeys(notes)))


def candidate_configurations(family: str, model_code: int | None, consumer: str, max_candidates: int = 250) -> Iterable[Configuration]:
    peak = max(CONSUMERS[consumer]["electric_kw"])
    if family == "Gas turbine":
        capacities = np.linspace(max(100.0, peak * 0.15), peak * 1.25, min(max_candidates, 80))
        return [Configuration(family, gas_turbine_power_kw=float(p)) for p in capacities]
    unit_power = (FUEL_CELLS if family == "Fuel cell" else MICROTURBINES)[model_code]["power_kw"]
    upper = max(1, int(np.ceil(peak * 1.25 / unit_power)))
    if upper <= max_candidates:
        counts = range(1, upper + 1)
    else:
        counts = sorted(set(np.linspace(1, upper, max_candidates).round().astype(int)))
    return [Configuration(family, model_code=model_code, units=int(n)) for n in counts]


def optimize_configuration(family, model_code, consumer, scenario, connection="Dual (buy + sell)",
                           pl_step=5.0, capital_multiplier=1.0, price_multipliers=None,
                           discount_rate=None, max_candidates=250):
    evaluations = [evaluate_configuration(c, consumer, scenario, connection, pl_step, capital_multiplier,
                                          price_multipliers, discount_rate)
                   for c in candidate_configurations(family, model_code, consumer, max_candidates)]
    return max(evaluations, key=lambda e: e.npw), pd.DataFrame([
        {"units": e.configuration.units if family != "Gas turbine" else np.nan,
         "capacity_kw": _spec(e.configuration)["installed_power_kw"], "npw": e.npw,
         "pbp_years": e.pbp_years} for e in evaluations
    ])
