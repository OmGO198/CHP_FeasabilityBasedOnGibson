"""Article data in one editable place.

Values labelled ``digitized_approx`` were read from figures in Gibson et al.
(2016), not supplied as machine-readable tables. Replace those arrays if a
more accurate digitization becomes available.
"""

from __future__ import annotations

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
HOURS_IN_MONTH = [24 * d for d in DAYS_IN_MONTH]

# Figures 1-3. Large-case values were shown in MW and converted here to kW.
CONSUMERS = {
    "Small - dairy": {
        "electric_kw": [145, 122, 120, 115, 89, 97, 83, 79, 89, 82, 176, 145],
        "heat_kw": [97, 82, 81, 77, 59, 65, 54, 51, 59, 54, 117, 97],
        "source": "Figure 1; digitized_approx",
    },
    "Medium - library": {
        "electric_kw": [825, 795, 730, 670, 650, 660, 635, 650, 600, 650, 715, 705],
        "heat_kw": [300, 340, 280, 315, 320, 345, 390, 340, 360, 305, 320, 300],
        "source": "Figure 2; digitized_approx. Heat distribution was assumed inverse to electricity by the authors.",
    },
    "Large - mixed-use complex": {
        "electric_kw": [17700, 21800, 17800, 17200, 13600, 12100, 9800, 9800, 12200, 13700, 16300, 16700],
        "heat_kw": [6600, 7100, 8000, 9400, 10800, 12100, 13400, 13700, 11400, 9300, 7900, 6700],
        "source": "Figure 3; digitized_approx; plotted MW converted to kW",
    },
}

# Table II. The paper's table labels fuel flow m3/s, whereas the equation text
# calls it kg/s. The model retains the table unit and derives each model's
# effective fuel energy density from its own nominal power and efficiency.
FUEL_CELLS = {
    1: {"type": "SOFC", "power_kw": 125.0, "heat_kw": 100.0, "efficiency_pct": 43.0, "fuel_flow_m3_s": 0.00838},
    2: {"type": "SOFC", "power_kw": 1276.9, "heat_kw": 936.5, "efficiency_pct": 60.6, "fuel_flow_m3_s": 0.09082},
    3: {"type": "PEMFC", "power_kw": 10.0, "heat_kw": 11.7, "efficiency_pct": 30.0, "fuel_flow_m3_s": 0.000838},
    4: {"type": "PEMFC", "power_kw": 200.0, "heat_kw": 211.0, "efficiency_pct": 35.0, "fuel_flow_m3_s": 0.01676},
    5: {"type": "MCFC", "power_kw": 2800.0, "heat_kw": 1300.0, "efficiency_pct": 47.0, "fuel_flow_m3_s": 0.17},
    6: {"type": "MCFC", "power_kw": 300.0, "heat_kw": 140.6, "efficiency_pct": 43.0, "fuel_flow_m3_s": 0.020112},
    7: {"type": "MCFC", "power_kw": 1200.0, "heat_kw": 556.7, "efficiency_pct": 43.0, "fuel_flow_m3_s": 0.080447},
    8: {"type": "PAFC", "power_kw": 440.0, "heat_kw": 230.0, "efficiency_pct": 41.0, "fuel_flow_m3_s": 0.034441},
    9: {"type": "PAFC", "power_kw": 5.0, "heat_kw": 6.2, "efficiency_pct": 40.0, "fuel_flow_m3_s": 0.000397},
    10: {"type": "PAFC", "power_kw": 100.0, "heat_kw": 50.0, "efficiency_pct": 42.0, "fuel_flow_m3_s": 0.006111},
    11: {"type": "PAFC", "power_kw": 200.0, "heat_kw": 249.0, "efficiency_pct": 33.0, "fuel_flow_m3_s": 0.015922},
}

# Table III.
MICROTURBINES = {
    1: {"power_kw": 30.0, "efficiency_pct": 26.0, "exhaust_kg_s": 0.31, "exhaust_c": 275.0},
    2: {"power_kw": 65.0, "efficiency_pct": 29.0, "exhaust_kg_s": 0.49, "exhaust_c": 309.0},
    3: {"power_kw": 100.0, "efficiency_pct": 30.0, "exhaust_kg_s": 0.80, "exhaust_c": 270.0},
    4: {"power_kw": 100.0, "efficiency_pct": 29.0, "exhaust_kg_s": 0.79, "exhaust_c": 292.0},
    5: {"power_kw": 200.0, "efficiency_pct": 33.0, "exhaust_kg_s": 1.30, "exhaust_c": 280.0},
    6: {"power_kw": 250.0, "efficiency_pct": 30.0, "exhaust_kg_s": 2.13, "exhaust_c": 242.0},
    7: {"power_kw": 600.0, "efficiency_pct": 33.0, "exhaust_kg_s": 4.00, "exhaust_c": 280.0},
    8: {"power_kw": 800.0, "efficiency_pct": 33.0, "exhaust_kg_s": 5.30, "exhaust_c": 280.0},
    9: {"power_kw": 1000.0, "efficiency_pct": 33.0, "exhaust_kg_s": 6.70, "exhaust_c": 280.0},
}

FUEL_CELL_COSTS = {
    "SOFC": {"capital_per_kw": 3000.0, "om_per_kwh": 0.020},
    "PEMFC": {"capital_per_kw": 4000.0, "om_per_kwh": 0.023},
    "MCFC": {"capital_per_kw": 3000.0, "om_per_kwh": 0.035},
    "PAFC": {"capital_per_kw": 3600.0, "om_per_kwh": 0.020},
}

ECONOMIC_DEFAULTS = {
    "discount_rate": 0.06,
    "fuel_cell_lifetime_years": 10,
    "microturbine_lifetime_years": 10,
    "gas_turbine_lifetime_years": 20,
    "salvage_fraction": 0.10,
    "fuel_cell_stack_replacement_fraction": 0.5714,
    "fuel_cell_stack_replacement_year": 5,
    "generator_efficiency": 0.97,
    "heat_recovery_efficiency": 0.75,
    "backup_boiler_efficiency": 0.80,
    "microturbine_om_per_kwh": 0.015,
    "gas_turbine_om_per_kwh": 0.0055,
    "backup_boiler_om_per_kwh_heat": 0.0027,
    # Table II provides one fuel-flow column for every fuel-cell model.  A
    # single conversion must therefore be used across models.  0.034689 GJ/m3
    # is inferred from the repeated, mutually consistent Table II entries
    # (FC 1, 6 and 7); the article does not state a separate heating value.
    "natural_gas_energy_gj_per_m3": 0.03468946,
}

# Figure 11, read at the 2014/2024/2034 anchors. Linear interpolation is used
# between anchors because the complete annual series was not published here.
# buy/sell: $/MWh; gas: $/GJ.
PRICE_ANCHORS = {
    "No carbon pricing": {
        2014: {"buy_mwh": 250.0, "sell_mwh": 90.0, "gas_gj": 20.0},
        2024: {"buy_mwh": 260.0, "sell_mwh": 90.0, "gas_gj": 30.0},
        2034: {"buy_mwh": 255.0, "sell_mwh": 90.0, "gas_gj": 44.0},
    },
    "Carbon pricing": {
        2014: {"buy_mwh": 270.0, "sell_mwh": 102.0, "gas_gj": 21.0},
        2024: {"buy_mwh": 280.0, "sell_mwh": 106.0, "gas_gj": 31.0},
        2034: {"buy_mwh": 302.0, "sell_mwh": 103.0, "gas_gj": 46.0},
    },
    "Carbon price repealed": {
        2014: {"buy_mwh": 245.0, "sell_mwh": 92.0, "gas_gj": 18.0},
        2024: {"buy_mwh": 255.0, "sell_mwh": 96.0, "gas_gj": 28.0},
        2034: {"buy_mwh": 275.0, "sell_mwh": 105.0, "gas_gj": 42.0},
    },
}

DATA_NOTES = [
    "Fuel-cell fuel flow is labelled m3/s in Table II but kg/s in the surrounding text.",
    "A common natural-gas conversion of 0.03468946 GJ/m3 is inferred from the repeated internally consistent entries in Table II; Gibson does not state the conversion separately.",
    "Fuel-cell capital/O&M figures are the literature values selected in Section 5.5, not the higher total-installed examples in Section 3.",
    "The paper does not publish the complete turbine heat-recovery bridge; this implementation reconstructs relative exhaust heat using the published exhaust-flow and temperature equations.",
    "Figure 11 publishes only 2014, 2024 and 2034 price points. The app linearly interpolates between those anchors; Gibson's complete annual input series is not published.",
    "Figures 13–18 cannot be reproduced exactly from this article alone. The app includes a quantified validation report and does not apply an undocumented calibration.",
]

# Published cross-checks used to assess—not tune—the reconstruction.  Table IV
# and the accompanying Section 7.1 text give these values explicitly.
PUBLISHED_SMALL_FC3_BENCHMARK = {
    "source": "Table IV, Figure 13 and Section 7.1",
    "carbon_pricing": {"units_dc": 13, "units_sc": 12, "pbp_years_dc": 7.9},
    "no_carbon_pricing": {"units_dc": 12, "units_sc": 12, "pbp_years_dc": 9.2},
    "carbon_price_repealed": {"units_dc": 12, "units_sc": 12, "pbp_years_dc": 9.8},
    "note": "Figure 13 shows a small positive NPW for FC code 3, but supplies no numerical label.",
}

# Exact optimum sizes reported in Tables IV-VIII for dual grid connection.
# Scenario order follows PRICE_ANCHORS: no carbon, carbon, carbon repealed.
PUBLISHED_FC_UNITS = {
    "Small - dairy": {
        1: [1, 1, 1], 2: [1, 1, 1], 3: [12, 13, 12], 4: [1, 1, 1], 5: [1, 1, 1],
        6: [1, 1, 1], 7: [1, 1, 1], 8: [1, 1, 1], 9: [23, 23, 20], 10: [1, 1, 1], 11: [1, 1, 1],
    },
    "Medium - library": {
        1: [7, 7, 7], 2: [1, 1, 1], 3: [75, 76, 75], 4: [4, 4, 4], 5: [1, 1, 1],
        6: [3, 3, 3], 7: [1, 1, 1], 8: [2, 2, 2], 9: [133, 133, 133], 10: [7, 7, 7], 11: [3, 3, 3],
    },
    "Large - mixed-use complex": {
        1: [143, 146, 143], 2: [16, 17, 16], 3: [1736, 1739, 1736], 4: [87, 88, 87], 5: [6, 6, 6],
        6: [59, 59, 59], 7: [15, 15, 15], 8: [40, 40, 40], 9: [3282, 3282, 3280],
        10: [173, 174, 173], 11: [81, 82, 81],
    },
}

PUBLISHED_MT_UNITS = {
    "Small - dairy": {1: 4, 2: 2, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 1},
    "Medium - library": {1: 25, 2: 12, 3: 8, 4: 8, 5: 4, 6: 3, 7: 2, 8: 1, 9: 1},
}

PUBLISHED_GT_CAPACITY_KW = {"Large - mixed-use complex": 18150.0}
