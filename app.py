from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from gibson_chp.data import (CONSUMERS, DATA_NOTES, FUEL_CELLS, MICROTURBINES,
                             MONTHS, PRICE_ANCHORS, PUBLISHED_FC_UNITS,
                             PUBLISHED_GT_CAPACITY_KW, PUBLISHED_MT_UNITS,
                             PUBLISHED_SMALL_FC3_BENCHMARK)
from gibson_chp.equations import EQUATION_CATALOG
from gibson_chp.model import (Configuration, evaluate_configuration,
                              optimize_configuration)

st.set_page_config(page_title="Gibson CHP Explorer", page_icon="⚡", layout="wide")
st.title("Gibson et al. (2016) CHP techno-economic explorer")
st.caption("Interactive reconstruction of Gibson's calculation process for learning and sensitivity analysis.")

with st.sidebar:
    st.header("Case selection")
    consumer = st.selectbox("Consumer", list(CONSUMERS))
    family = st.selectbox("Technology family", ["Fuel cell", "Microturbine", "Gas turbine"])
    model_code = None
    if family == "Fuel cell":
        labels = {k: f"FC {k}: {v['type']} — {v['power_kw']:g} kW" for k, v in FUEL_CELLS.items()}
        model_code = st.selectbox("Table II model", list(labels), format_func=labels.get)
    elif family == "Microturbine":
        labels = {k: f"MT {k}: {v['power_kw']:g} kW, η={v['efficiency_pct']:g}%" for k, v in MICROTURBINES.items()}
        model_code = st.selectbox("Table III model", list(labels), format_func=labels.get)
    scenario = st.selectbox("Economic scenario", list(PRICE_ANCHORS))
    connection = st.radio("Grid connection", ["Dual (buy + sell)", "Single (buy only)"])

    st.header("Sizing and calculation")
    paper_size_available = ((family == "Fuel cell") or
                            (family == "Microturbine" and consumer in PUBLISHED_MT_UNITS) or
                            (family == "Gas turbine" and consumer in PUBLISHED_GT_CAPACITY_KW))
    sizing_options = (["Paper-reported optimum", "Optimize reconstructed NPW", "Manual"]
                      if paper_size_available else ["Optimize reconstructed NPW", "Manual"])
    sizing_method = st.radio("System size", sizing_options, horizontal=False,
                             help="Paper-reported sizes come from Tables IV-VIII and are best for comparing with Figures 13-18.")
    if family == "Gas turbine" and sizing_method == "Manual":
        manual_size = st.number_input("Gas-turbine nominal capacity (kW)", min_value=100.0,
                                      value=float(max(CONSUMERS[consumer]["electric_kw"]) * 0.8), step=100.0)
    elif family != "Gas turbine" and sizing_method == "Manual":
        manual_units = st.number_input("Number of units", min_value=1, value=1, step=1)
    pl_step = st.select_slider("Partial-load search step", options=[10.0, 5.0, 2.5, 1.0], value=5.0,
                               help="Smaller is more accurate but slower.")

    st.header("Sensitivity multipliers")
    capital_mult = st.slider("Capital cost", 0.25, 1.50, 1.0, 0.05)
    electricity_mult = st.slider("Purchased electricity price", 0.75, 1.25, 1.0, 0.05)
    feed_mult = st.slider("Feed-in tariff", 0.75, 1.25, 1.0, 0.05)
    gas_mult = st.slider("Natural-gas price", 0.75, 1.25, 1.0, 0.05)
    discount_pct = st.slider("Interest / discount rate i (%)", 0.0, 15.0, 6.0, 0.5,
                             format="%.1f%%",
                             help="Gibson calls i an interest rate and assumes 6%. Because it discounts future cash flows by (1+i)^y, it functions as the economic discount rate in Equations 20 and 21.")

price_mult = {"electricity": electricity_mult, "feed_in": feed_mult, "gas": gas_mult}
discount = discount_pct / 100.0

with st.spinner("Optimizing monthly operation and system size…"):
    if sizing_method == "Optimize reconstructed NPW":
        result, size_scan = optimize_configuration(family, model_code, consumer, scenario, connection,
                                                   pl_step, capital_mult, price_mult, discount)
    else:
        if sizing_method == "Paper-reported optimum":
            scenario_i = list(PRICE_ANCHORS).index(scenario)
            if family == "Fuel cell":
                config = Configuration(family, model_code=model_code,
                                       units=PUBLISHED_FC_UNITS[consumer][model_code][scenario_i])
            elif family == "Microturbine":
                config = Configuration(family, model_code=model_code,
                                       units=PUBLISHED_MT_UNITS[consumer][model_code])
            else:
                config = Configuration(family, gas_turbine_power_kw=PUBLISHED_GT_CAPACITY_KW[consumer])
        else:
            config = Configuration(family, model_code=model_code,
                                   units=int(manual_units) if family != "Gas turbine" else 1,
                                   gas_turbine_power_kw=manual_size if family == "Gas turbine" else None)
        result = evaluate_configuration(config, consumer, scenario, connection, pl_step,
                                        capital_mult, price_mult, discount)
        size_scan = None

config = result.configuration
if family == "Gas turbine": size_text = f"{config.gas_turbine_power_kw:,.0f} kW"
else: size_text = f"{config.units:,} unit(s)"

c1, c2, c3, c4 = st.columns(4)
c1.metric("Selected size", size_text)
c2.metric("Capital cost", f"${result.capital_cost:,.0f}")
c3.metric("Reconstructed NPW", f"${result.npw:,.0f}", delta="profitable" if result.npw > 0 else "unprofitable")
c4.metric("Discounted PBP (Eq. 21)", "Not recovered" if result.pbp_years is None else f"{result.pbp_years:.1f} years")

for note in result.notes:
    st.warning(note, icon="⚠️")

st.caption("Absolute NPW is a reconstruction: Gibson does not publish the complete annual price series or the complete turbine heat-recovery calculation. See Paper validation for quantified differences.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["Demand & dispatch", "Lifetime economics", "Sizing", "Paper validation", "Article data", "All equations"])

with tab1:
    profile = pd.DataFrame({"month": MONTHS, "Electric demand": CONSUMERS[consumer]["electric_kw"],
                            "Heat demand": CONSUMERS[consumer]["heat_kw"]})
    long = profile.melt("month", var_name="series", value_name="kW")
    st.plotly_chart(px.bar(long, x="month", y="kW", color="series", barmode="group",
                           title=f"{consumer}: article demand profile"), use_container_width=True)
    d = result.dispatch[result.dispatch["year"] == result.annual.iloc[0]["year"]]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=d["month"], y=d["electric_demand_kw"], name="Electric demand", mode="lines+markers"))
    fig.add_trace(go.Scatter(x=d["month"], y=d["electric_kw"], name="CHP electricity", mode="lines+markers"))
    fig.add_trace(go.Scatter(x=d["month"], y=d["heat_demand_kw"], name="Heat demand", mode="lines+markers"))
    fig.add_trace(go.Scatter(x=d["month"], y=d["useful_heat_kw"], name="Useful CHP heat", mode="lines+markers"))
    fig.update_layout(title="Optimized monthly dispatch at commissioning conditions", yaxis_title="kW")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(d[["month", "pl_pct", "electric_demand_kw", "electric_kw", "grid_kw", "export_kw",
                    "heat_demand_kw", "useful_heat_kw", "backup_heat_kw", "net_operating_profit"]],
                 hide_index=True, use_container_width=True)

with tab2:
    first = result.dispatch[result.dispatch["year"] == result.annual.iloc[0]["year"]]
    with st.expander("Equation 20 - net present worth", expanded=True):
        st.latex(r"""
        NPW=\sum_{j=1}^{k}\left[\frac{SV_j}{(1+i)^{LT}}-CC_j\right]
        -\sum_{y=1}^{LT}\frac{1}{(1+i)^y}\sum_{m=1}^{N}
        \left[\sum_{j=1}^{k}(O\&M_j+CoF_j)+P_bC_{el,b}
        -P_{CHP,r}C_{el,b}-\dot H_{CHP,r}C_h-P_{CHP,s}C_{el,s}\right]_m\tau_m
        """)
        npw_parameters = pd.DataFrame([
            ("j", "Equipment index", "1 … k", "Prime mover, recovery unit, boiler, etc."),
            ("k", "Number of equipment items", "Selected system", "Technology and size"),
            ("y", "Year index", f"1 … {result.lifetime_years}", "System lifetime"),
            ("m", "Demand-interval index", "1 … 12 months", "Figures 1–3"),
            ("N", "Number of demand intervals", "12", "Monthly resolution"),
            ("τₘ", "Duration of month m", "672–744 h", "Calendar month"),
            ("CCⱼ", "Capital cost of equipment j", f"${result.capital_cost:,.0f} total", "Technology, size, capital multiplier"),
            ("SVⱼ", "Terminal salvage of equipment j", f"${result.salvage_value:,.0f} total", "10%; fuel-cell stack has zero salvage"),
            ("i", "Interest/discount rate", f"{discount:.1%}", "Discount-rate control"),
            ("LT", "System lifetime", f"{result.lifetime_years} years", "Technology family"),
            ("O&Mⱼ", "Operation and maintenance cost", f"${(first['chp_om_cost'] + first['backup_om_cost']).sum():,.0f} in year 1", "Output and O&M rate"),
            ("CoFⱼ", "Fuel cost", f"${(first['chp_fuel_cost'] + first['backup_fuel_cost']).sum():,.0f} in year 1", "Fuel use and gas price"),
            ("Pᵦ", "Electricity purchased from grid", f"{first['grid_kw'].mean():,.1f} kW average in year 1", "Demand minus CHP generation"),
            ("Cₑₗ,ᵦ", "Grid buying price", f"${first['buy_price_per_kwh'].iloc[0]:.3f}/kWh in year 1", "Scenario and year"),
            ("PCHP,r", "CHP electricity used on site", f"{first['self_used_kw'].mean():,.1f} kW average in year 1", "Dispatch and demand"),
            ("ḢCHP,r", "Useful recovered heat", f"{first['useful_heat_kw'].mean():,.1f} kW average in year 1", "Heat recovery and heat demand"),
            ("Cₕ", "Value of recovered heat", "Avoided boiler heat cost", "Gas price and 80% boiler efficiency"),
            ("PCHP,s", "Electricity sold to grid", f"{first['export_kw'].mean():,.1f} kW average in year 1", "Excess generation and connection mode"),
            ("Cₑₗ,s", "Selling/feed-in price", f"${first['export_revenue'].sum() / max((first['export_kw'] * first['hours']).sum(), 1):.3f}/kWh in year 1", "Scenario and year"),
            ("R₅", "Year-5 stack replacement (stated separately in Section 5.6)", f"${result.annual['replacement_cost'].sum():,.0f}", "57.14% of initial fuel-cell component"),
        ], columns=["Symbol/index", "Meaning", "Current value", "Source or control"])
        st.dataframe(npw_parameters, hide_index=True, use_container_width=True)

    with st.expander("Equation 21 - payback period", expanded=True):
        st.latex(r"""
        \sum_{y=1}^{n} NAP_y\left(\frac{1}{(1+i)^y}\right)
        +\sum_{j=1}^{k}SV_j\left(\frac{1}{(1+i)^n}\right)
        =\sum_{j=1}^{k}CC_j
        """)
        pbp_parameters = pd.DataFrame([
            ("n", "Payback period being solved", "Not recovered" if result.pbp_years is None else f"{result.pbp_years:.2f} years"),
            ("y", "Year index included up to n", "1 … n"),
            ("NAPᵧ", "Net annual profit in year y", f"${result.annual.iloc[0]['net_operating_profit']:,.0f} in year 1"),
            ("i", "Interest/discount rate", f"{discount:.1%}"),
            ("j, k", "Equipment index and total equipment count", "Selected CHP system"),
            ("SVⱼ", "Salvage value of equipment j at n", f"${result.salvage_value:,.0f} total"),
            ("CCⱼ", "Initial capital cost of equipment j", f"${result.capital_cost:,.0f} total"),
        ], columns=["Symbol/index", "Meaning", "Current value"])
        st.dataframe(pbp_parameters, hide_index=True, use_container_width=True)
        st.caption("The app solves the first fractional year n numerically. Within a partial year, that year's NAP is accrued in proportion to the elapsed fraction. Equation 21 does not explicitly include the later stack-replacement cost.")

    annual = result.annual.copy()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=annual["year"], y=annual["net_operating_profit"], name="Operating profit before replacement"))
    fig.add_trace(go.Bar(x=annual["year"], y=-annual["replacement_cost"], name="Replacement cost"))
    fig.update_layout(barmode="relative", title="Annual operating result and replacement", yaxis_title="$ / year")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Net operating profit excludes the stack-replacement payment, which is plotted separately. Replacement does not increase efficiency in this model because Gibson includes no degradation or post-replacement performance recovery. The decline in operating profit is driven by the changing energy-price assumptions, especially gas cost rising faster than the value of electricity and useful heat.")
    st.dataframe(annual, hide_index=True, use_container_width=True)
    st.markdown("**Cash-flow bridge used for Equation 20:** initial capital at year 0 + discounted annual operating profit − discounted year-5 stack replacement + discounted terminal salvage.")

with tab3:
    if size_scan is None:
        st.info("Select ‘Optimize reconstructed NPW’ to display the NPW scan.")
    else:
        st.plotly_chart(px.line(size_scan, x="capacity_kw", y="npw", markers=True,
                                title="NPW versus installed capacity"), use_container_width=True)
        st.dataframe(size_scan.sort_values("npw", ascending=False).head(20), hide_index=True, use_container_width=True)

with tab4:
    st.subheader("Baseline audit against Figures 13–18")
    st.write("Published sizes and PBPs are exact values stated in the paper. Figure NPWs have no data labels, so the published NPW column is an approximate visual reading from the plotted axes. Calculated values use the app defaults and the published system sizes.")
    validation_path = Path(__file__).with_name("validation_report.csv")
    validation = pd.read_csv(validation_path)
    validation["sign_match"] = ((validation["published_npw_million_approx"] >= 0) ==
                                (validation["calculated_npw_million"] >= 0))
    summary = validation.groupby("figure", as_index=False).agg(
        comparisons=("figure", "size"),
        mean_absolute_NPW_error_M=("npw_difference_million", lambda x: x.abs().mean()),
        NPW_sign_match_fraction=("sign_match", "mean"),
    )
    st.dataframe(summary.round(2), hide_index=True, use_container_width=True)
    selected_figure = st.selectbox("Detailed comparison", sorted(validation["figure"].unique()),
                                   format_func=lambda x: f"Figure {int(x)}")
    detail = validation[validation["figure"] == selected_figure].copy()
    st.dataframe(detail.round(3), hide_index=True, use_container_width=True)
    st.download_button("Download complete validation CSV", validation.to_csv(index=False),
                       file_name="gibson_figures_13_18_validation.csv", mime="text/csv")
    st.subheader("Why exact reproduction is not possible")
    st.markdown("""
- Figure 11 shows only three price anchors. The annual 2012–2050 series was taken from reference 27, and the carbon-repeal trajectory was previously derived by the authors; neither complete series is printed in this article.
- Table II labels fuel flow as m³/s while Equations 3, 6, 9 and 12 define it as kg/s. No natural-gas density or heating-value conversion is specified.
- The thermodynamic bridge from turbine exhaust flow and temperature to useful recovered heat is not published. This dominates the mismatch in Figures 14, 16 and 18.
- Figures 13–18 contain no numerical data labels, so their NPWs can only be read approximately from the axes.
    """)
    st.info("For reproducible teaching, use the app to demonstrate the calculation process and sensitivity. Do not claim that its absolute NPW reproduces Gibson's unpublished Matlab inputs.")

with tab5:
    st.subheader("Editable data structure")
    st.write("Consumer profiles, Tables II-III, prices and cost assumptions are isolated in `gibson_chp/data.py`. Add a dictionary entry there to test a new consumer or model.")
    st.json(CONSUMERS[consumer])
    st.subheader("Known limitations")
    for note in DATA_NOTES: st.markdown(f"- {note}")
    st.subheader("Published-result cross-check")
    st.json(PUBLISHED_SMALL_FC3_BENCHMARK)
    st.warning("The cross-check is deliberately not a calibration target. If the literal equations differ, both the calculated result and the published reference remain visible.")
    st.info("This app intentionally uses only Gibson et al. data. It is a reconstruction for understanding, not a claim that the plotted values are exact.")

with tab6:
    eq = pd.DataFrame(EQUATION_CATALOG, columns=["Equation", "Technology", "Quantity", "Relation", "Range / unit"])
    st.dataframe(eq, hide_index=True, use_container_width=True)
