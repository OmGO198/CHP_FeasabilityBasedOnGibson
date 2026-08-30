# Gibson CHP Explorer

An interactive, transparent reconstruction of the calculation methodology in:

> Gibson, C. A., Meybodi, M. A. A., & Behnia, M. (2016). *A methodology to compare the economic feasibility of fuel cell-, gas turbine- and microturbine-based combined heat and power systems*. International Journal of Energy Research, 40, 983-1008. https://doi.org/10.1002/er.3495

## What it does

- Selects the small dairy, medium library, or large mixed-use case.
- Selects any fuel cell from Table II, any microturbine from Table III, or a trial gas-turbine capacity.
- Implements all numbered equations 1-26.
- Optimizes partial load for every month and every year.
- Optionally scans system size to maximize NPW.
- Uses the paper-reported optimum size by default when Tables IV-VIII provide one.
- Calculates lifetime NPW and discounted PBP.
- Includes a complete baseline audit against Figures 13–18 and all reported PBPs.
- Shows demand, dispatch, cash flow, size scan and the complete equation catalog.
- Keeps the demand tab tied to the fixed Figures 1-3 profiles; lifetime price escalation remains internal to the economic calculation.

## Install and run on Windows / Anaconda Prompt

```text
cd path\to\gibson_chp_app
conda create -n gibson-chp python=3.12 -y
conda activate gibson-chp
pip install -r requirements.txt
streamlit run app.py
```

The terminal will print a local address, normally `http://localhost:8501`. Open it in a browser. Stop the app with `Ctrl+C`.

For a calculation without the GUI:

```text
python run_cli.py
```

Run the checks:

```text
python -m unittest discover -s tests -v
```

## Add a consumer or technology

All article data are in `gibson_chp/data.py`. Copy an existing dictionary entry and change its values. The calculation engine and interface read those dictionaries automatically.

## Important fidelity notes

1. The article publishes equipment data in tables, while consumer profiles and price anchors appear in Figures 1–3 and 11. The values entered in the app are sufficiently accurate for interactive demonstration.
2. Table II labels fuel flow as m3/s, while the equation text says kg/s. The program retains m3/s and derives an effective energy density from each model's nominal power and efficiency so no external fuel property is introduced.
3. The paper says turbine heat recovery was calculated from known thermodynamic principles but does not publish the full bridge. The code reconstructs microturbine heat from the nominal energy balance and the published exhaust-flow/temperature ratios; gas-turbine heat uses an energy balance and the published 75% heat-recovery efficiency.
4. The app follows the article's monthly-resolution methodology. It is an educational screening model, not a bankable engineering estimate.
5. Table II must use one common natural-gas energy conversion across all models. The app uses 0.03468946 GJ/m3, inferred from the repeated internally consistent entries for FC codes 1, 6 and 7. Model-specific conversions distort the Figure 15 comparison, especially FC code 3.
6. Equation 21 evaluates recovery of the initial investment from annual profit and salvage. It is solved numerically for a fractional year; the year-5 stack replacement remains in Equation 20's NPW cash flow but is not written in Equation 21.
7. Fuel-cell terminal salvage excludes the stack because Section 5.6 states that the replacement stack has no terminal salvage.
8. Exact reproduction is impossible from this article alone: the Matlab source, exact annual price series, carbon-repeal series, fuel-flow conversion and full turbine heat-recovery bridge are not published. `validation_report.csv` and `VALIDATION_NOTES.md` quantify the remaining differences against every plotted series in Figures 13–18.

This distinction is useful in a presentation: the methodology is reproducible as a calculation process, while some numerical results are not independently reproducible from the article alone.
