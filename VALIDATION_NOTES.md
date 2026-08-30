# Validation against Gibson Figures 13-18

The app was evaluated at the exact dual-connection optimum sizes reported in
Tables IV-VIII.  NPW values read from Figures 13-18 are approximate because the
charts contain no numerical data labels.  Published PBPs are exact values from
Sections 7.1-7.3.

| Figure | Comparisons | Mean absolute NPW difference | Correct NPW sign |
|---|---:|---:|---:|
| 13 - small fuel cells | 21 | $0.21M | 76% |
| 14 - small microturbines | 18 | $0.30M | 89% |
| 15 - medium fuel cells | 30 | $1.19M | 67% |
| 16 - medium microturbines | 27 | $1.68M | 70% |
| 17 - large fuel cells | 30 | $29.65M | 70% |
| 18 - large gas turbine | 18 | $62.18M | 28% |

The complete row-by-row comparison is in `validation_report.csv` and in the
app's **Paper validation** tab.

## Reported PBP targets

| System | No carbon | Carbon | Repealed |
|---|---:|---:|---:|
| Small FC code 3 | 9.2 | 7.9 | 9.8 |
| Medium FC code 3 | 7.7 | 6.7 | 8.2 |
| Large FC code 3 | 8.4 | 7.2 | 8.8 |
| Large gas turbine | 1.5 | 1.3 | 1.6 |

With the reconstructed inputs, none of the fuel-cell cases recovers its initial
capital within the stated lifetime.  At 18.15 MW, reconstructed gas-turbine
PBPs are approximately 1.20, 1.01 and 1.00 years.  This is not an Equation 21
coding failure: the app now solves the fractional-year equation numerically.
It reflects differences in the unavailable annual economic and thermodynamic
inputs.

## Unsolvable from this article alone

1. Figure 11 prints only 2014, 2024 and 2034 price anchors.  The annual series
   was imported from reference 27, while the carbon-repeal series was derived
   in an earlier unpublished investigation.  Linear interpolation cannot be
   expected to reproduce the authors' annual NAP values.
2. Table II labels fuel flow as m3/s, while Equations 3, 6, 9 and 12 define it
   as kg/s.  The article supplies neither the intended unit conversion nor a
   common natural-gas heating value/density.
3. The complete conversion from turbine exhaust flow and temperature to useful
   recovered heat is omitted.  Consequently, Figures 14, 16 and 18 cannot be
   independently reconstructed.
4. Figures 13-18 do not expose their source data or exact bar values.

The app therefore labels NPW as **reconstructed NPW**, uses paper-reported
sizes by default for validation, and does not introduce hidden calibration
factors.
