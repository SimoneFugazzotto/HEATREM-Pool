# Figures produced by `main.py`

This page describes the PNG figures written by an ordinary `main.py` run. The
figures for presentations are built separately; see
[presentation/README.md](../presentation/README.md).

## Content

`main.plots(runs)` uses `run_plots.py` and draws only the results of the
current run. Output is written to the run-specific `results/.../images/`
folder. CSV exports and solver behavior do not depend on the plotting code.

The figures include, for each coil length:

- pool temperatures and vertical temperature profiles;
- coil inlet and outlet temperatures;
- evaporation rate (solid line, left axis) and cumulative evaporated mass
  (dashed line, right axis);
- outer-wall temperature profiles, with dots on the cells in the ONB branch;
- normalized ONB-active coil length;
- surface losses compared with the coil heat rate, with heating bands;
- the conservation diagnostics and combined coil/layer figures.

Axes use the actual case duration. A uniform pool is drawn as a single
temperature curve. No reference or refinement simulations are started
automatically.

## Energy terms shown

Surface evaporative cooling is the outgoing vapor enthalpy minus the liquid
enthalpy carried away with the evaporated mass. Pool heating includes that
liquid enthalpy term, so it is not simply the time derivative of the remaining
pool enthalpy. Circuit and wall heating is the heater power minus the
coil-to-pool power. Hatching shows only positive heating contributions; the
curves keep their signed values.

## Style

All figures use the shared palette in `heatrem_style.py`. The default curve
order is blue, brick red, teal green, ochre, grey. The reference coil lengths
8, 10 and 12 m always use blue, red and green, also when plotted separately or
reordered. Temperature curves keep fixed roles: surface or pool in blue, mean
or inner wall in ochre, bottom or hot inlet in red. Titles are centered and
legends are placed below the axes. The style affects plotting only; model
inputs, CSV exports and calculations are unchanged.
