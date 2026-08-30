import math
import unittest

from gibson_chp.data import ECONOMIC_DEFAULTS, FUEL_CELLS, MICROTURBINES
from gibson_chp.equations import FC_EQUATIONS, eq19_gt_nominal_efficiency, eq21_payback
from gibson_chp.model import Configuration, evaluate_configuration, performance_at_load


class GibsonModelTests(unittest.TestCase):
    def test_fuel_cell_curve_fits_near_nominal_at_100_percent(self):
        for technology, functions in FC_EQUATIONS.items():
            for fn in functions[:3]:
                self.assertTrue(90.0 <= fn(100.0) <= 110.0, (technology, fn(100.0)))

    def test_all_table_models_produce_finite_positive_performance(self):
        configs = [Configuration("Fuel cell", model_code=k) for k in FUEL_CELLS]
        configs += [Configuration("Microturbine", model_code=k) for k in MICROTURBINES]
        configs += [Configuration("Gas turbine", gas_turbine_power_kw=5000.0)]
        for config in configs:
            p = performance_at_load(config, 75.0)
            self.assertGreater(p["electric_kw"], 0)
            self.assertGreaterEqual(p["heat_kw"], 0)
            self.assertGreater(p["fuel_power_kw"], 0)
            self.assertTrue(math.isfinite(p["efficiency_pct"]))

    def test_smoke_economic_evaluation(self):
        result = evaluate_configuration(Configuration("Fuel cell", model_code=1, units=2),
                                        "Small - dairy", "Carbon pricing", pl_step=10.0)
        self.assertEqual(len(result.annual), 10)
        self.assertEqual(len(result.dispatch), 120)
        self.assertTrue(math.isfinite(result.npw))

    def test_gas_turbine_efficiency_reasonable_for_large_machine(self):
        self.assertTrue(20.0 < eq19_gt_nominal_efficiency(10_000.0) < 45.0)

    def test_all_fuel_cells_use_one_natural_gas_conversion(self):
        expected = ECONOMIC_DEFAULTS["natural_gas_energy_gj_per_m3"] * 1e6
        for code, row in FUEL_CELLS.items():
            p = performance_at_load(Configuration("Fuel cell", model_code=code), 100.0)
            flow = p["fuel_flow_table_unit_s"]
            self.assertAlmostEqual(p["fuel_power_kw"] / flow, expected, places=4)

    def test_eq21_recovers_initial_capital_without_replacement_charge(self):
        self.assertAlmostEqual(eq21_payback(100.0, [60.0, 60.0], 0.0, 0.0), 5.0 / 3.0)

    def test_fuel_cell_stack_has_no_terminal_salvage(self):
        result = evaluate_configuration(Configuration("Fuel cell", model_code=3, units=1),
                                        "Small - dairy", "Carbon pricing", pl_step=10.0)
        self.assertLess(result.salvage_value, result.capital_cost * 0.10)


if __name__ == "__main__":
    unittest.main()
