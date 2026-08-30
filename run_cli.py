"""Small non-GUI example: `python run_cli.py`."""

from gibson_chp.model import Configuration, evaluate_configuration

result = evaluate_configuration(
    Configuration("Fuel cell", model_code=1, units=2),
    consumer="Small - dairy",
    scenario="Carbon pricing",
    connection="Dual (buy + sell)",
)
print(f"NPW: ${result.npw:,.0f}")
print("PBP:", "not recovered" if result.pbp_years is None else f"{result.pbp_years:.2f} years")
print(result.annual.to_string(index=False))
