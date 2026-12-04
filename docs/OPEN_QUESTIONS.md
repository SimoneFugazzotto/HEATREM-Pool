# HEATREM — Open questions

Work still to do on the model. Close an item only when the action and its verification are done, and update this file in the same commit as the work. IDs are not renumbered, because the manual cites them.

| ID | Open point | To do | Priority |
|---|---|---|---|
| OQ-01 | Facility data not confirmed: tube material, diameters (52.5/60.3 mm in the model, no source; 45 mm inner, indicative, in [H1]), circuit lengths, coil routing. | Get the as-built data, update `config.py`, rerun the reference cases. | Medium |
| OQ-04 | Onset of boiling: effect of $C_{sf}$ (0.008–0.0133 [R20]), of the abrupt switch and of the two-node wall not quantified. | Sensitivity study. | Medium |
| OQ-05 | No liquid film at the surface: $T_s$ is the top-volume bulk temperature. | Add an explicit film model as a selectable option, with an evaporation law defined on the interface temperature (Shah uses bulk [R28]). | Medium |
| OQ-07 | No CFD comparison of coil and pool. | CFD benchmark with the same geometry and boundary conditions. | High |
| OQ-09 | Hourly ambient forcing and the coupled Giardini Reali pilots are in place. The sensitivity campaign is pending. | Confirm the station anemometer height and extend the air-property domain for subzero weather. Run controlled and seasonal cases with the current geometry, including the planned pool-only comparison with imposed $\dot Q_p(t)$. [Pilot runs](model/08-operation-and-verification.md#88-ambient-forcing-and-giardini-reali-pilot-runs) | High |
| OQ-11 | Evaporation benchmark not in the repository. | Add `benchmark/` with data, sources and one script for all results. | High |
| OQ-12 | The effective solar absorptance of the actual pool is still uncertain. | Characterize the floor and shading, estimate absorptance from a water energy balance, and rerun the reference cases. | High |
| OQ-13 | 15 and 7.5 s time-step runs only as reduced data. | Rerun and export them. | Low |
| OQ-14 | Sensitivity to the vertical profile of solar heat deposition. | Compare the nine-band reference of [Paulson and Simpson](https://doi.org/10.1029/JC086iC11p11044) using [Yang et al., Table 1](https://publications.imp.fu-berlin.de/1930/1/lno10378.pdf) with the volumetric model at equal absorbed power. | Low |
| OQ-15 | Hourly weather is held constant within each hour (`solver.py`, row `int(t/3600)`), so evaporation, convection and solar terms jump at every hour boundary. In the TMY year run the evaporation rate reaches about 175 kg/h at a boundary and falls to about 90 kg/h within the hour. The effect on daily totals is not quantified. | Interpolate the hourly forcing linearly in time, compare one day (13 July) for curves and daily totals, and rerun the year if the totals change. | Medium |

## Order of work

1. Solar absorptance and shading of the actual pool (OQ-12).
2. Wind at the pool from ARPA data (OQ-09).
3. Sensitivity to the environment (OQ-09).
4. In parallel: evaporation benchmark in the repository (OQ-11).
5. Later: CFD comparison (OQ-07).

## Closed or merged

- OQ-02 (radial wall nodes): merged into OQ-04.
- OQ-03 (stop or warn outside correlation ranges): done, commit `dbe61d9`.
- OQ-06 (figures and publication): done.
- OQ-08 (35 ONB bisections): runtime optimization only; not tracked.
- OQ-10 (pool-only versus coupled sensitivity): merged into OQ-09.
