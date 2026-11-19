# 8. Configuration, outputs, verification and model limits

**Verification versus validation.** The repository contains numerical conservation and sensitivity checks verifying that the implemented equations are solved consistently. These are **not** experimental validations of the empirical heat-transfer and evaporation models. This distinction is made here before presenting any stored verification results.

## 8.1 Reference configuration

The program reads input parameters from config.py. The table below describes the **reference case**, not required fixed values of the mathematical model.

| Quantity | Default |
|---|---|
| Heater power and heated supply length | 50 kW; 1.0 m |
| Circuit mass flow and absolute pressure | 0.10 kg/s; 80 bar |
| Initial circuit water temperature | 30 °C (configurable initial condition, not a required value; 20 °C is also admissible) |
| Supply and return lengths | **15 m and 14 m**, respectively (preliminary reconstruction of Bonifetto technical documentation) |
| Coil lengths investigated | 8, 10 and 12 m |
| Internal/outer tube diameters | 52.5 / 60.3 mm |
| Wall material and thermal properties | **Metal/grade to be identified**; provisional inputs: 7850 kg/m³; 500 J/(kg K); 16 W/(m K) ([OQ-01](../review/OPEN_QUESTIONS.md)) |
| Pool plan, configured rim height and initial water level | 2 × 4 m; 1 m; 0.30 m (rim height is used only for the overflow stopping event) |
| Initial pool and tube-wall temperatures | 20 °C |
| Tube bottom clearance | 0.05 m |
| Supply / coil / return cells | 12 / 40 / 12 |
| Pool nodes below / within / above coil band | 4 / 1 / 1 |
| Pool atmospheric pressure, air temperature, relative humidity | 101325 Pa; 20 °C; 0.50 |
| Wind speed and radiative temperature | 0 m/s; 20 °C |
| Surface emissivity | 0.96 |
| Rohsenow $C_{sf}$ and exponent $n_R$ | 0.013; 1 |
| Simulation duration and output interval | 8 h; 120 s |
| Maximum stratified time step / overall maximum step | 30 s / 30 s (numerical upper bounds, not fixed solver steps) |
| IAPWS temperature table interval | approximately 0.5 °C |
| LSODA relative tolerance | $3\times10^{-5}$ |

The supply and return lengths come from a first reconstruction of Bonifetto's technical documentation and are set to 15 m and 14 m. The immersed-coil length $L$ is independent of these 29 m of external piping. With 12 supply cells, the 1 m equivalent-heater section lies inside the first 1.25 m cell, which therefore receives all 50 kW. The geometrical rim height $H_{\rm tank}$ does not affect the thermal equations **while the surface remains below it**; it is used only to stop the calculation if overflow would occur. The stored verification reports predate the pipe-length update.

## 8.2 Input and execution

The Python entry point is main.py. Dependencies in requirements.txt are numpy, scipy, matplotlib and iapws. Select alternative coil lengths, atmospheric conditions, pool representation, number of cells and tolerances in config.py, then run:

~~~bash
python -m pip install -r requirements.txt
python main.py
~~~

This creates separate outputs for each requested coil length. A configuration JSON accompanies the saved numerical results. For stratified output the directory includes pool layer count, integration step, wind and mixed-convection option.

## 8.3 Output fields — definitions and units

The fields listed here are the results returned by `solver.simulate` and used by `main.py`. **Bold fields** are usually the most useful when evaluating pool heat rejection and evaporation. For the source names and data shapes, the authoritative definition is the return dictionary at the end of `solver.simulate`.

### Principal results

| Field | Unit | Definition |
|---|---|---|
| **time_s** | s | Time coordinate of the saved solution |
| **T_s_C** | °C | Uppermost pool volume temperature, used for free-surface exchange |
| **T_b_C** | °C | Pool temperature in the volume containing the coil |
| **T_p_C** | °C | Temperature obtained by inverting the pool mass-weighted mean enthalpy |
| **M_p_kg** | kg | Water mass currently in the pool |
| **M_ev_kg** | kg | Total water mass evaporated since the initial instant |
| **m_dot_ev_kg_s** | kg/s | Instantaneous evaporation mass rate |
| **H_m** | m | Elevation of the liquid free surface above the pool floor |
| **Q_p_W** | W | Total tube **outer-wall-to-pool** heat-transfer rate |
| **Q_i_W** | W | Total circuit-fluid-to-inner-wall heat-transfer rate |
| **Q_w_storage_W** | W | Net thermal accumulation rate in the tube wall, $Q_i-Q_p$ |
| **R_E_J** | J | Total energy-conservation residual from (7.6) |
| **R_M_kg** | kg | Pool plus evaporated mass minus initial pool mass |
| **event** | string | `DURATION_COMPLETED` or name of the limiting event that stopped the calculation |

### Other model, layer and thermal results

| Field | Unit | Definition |
|---|---|---|
| `L` | m | Coil length of this simulation |
| `pool_model` | text | Uniform or vertically stratified pool formulation |
| `T_c_C` | °C | Water temperature in each circuit cell |
| `T_coil_C` | °C | Circuit-fluid temperatures in the immersed coil cells |
| `T_w_i_C` | °C | Inner metal-node temperatures in each coil cell |
| `T_w_o_C` | °C | Outer metal-node temperatures in each coil cell |
| `inlet_C` / `outlet_C` | °C | Circuit water temperature at coil inlet/outlet cell centers |
| `x_m` | m | Axial positions of coil-cell centers |
| `q_line_W_m` | W/m | Heat delivered by the outer wall per unit axial coil length |
| `T_layers_C` | °C | Temperature in each vertically discretized pool volume |
| `h_layers_Jkg` | J/kg | Specific enthalpy in each pool volume |
| `M_layers_kg` | kg | Mass in each pool volume |
| `z_faces_m` | m | Elevations of pool-volume lower/upper faces |
| `tube_layer_index` | index | Zero-based index of the tube-containing pool volume |
| `Phi_mix_W` | W | Mixing-energy exchange reconstructed at pool interfaces after the grouped solve |
| `Phi_cond_W` | W | Molecular conductive energy flow through pool-volume interfaces |
| `F_kg_s` | kg/s | Kinematic water mass transfer relative to the moving pool-volume faces |
| `E_p_J` | J | Change in energy stored in the pool since the initial instant |
| `E_w_J` | J | Change in energy stored in the tube wall since the initial instant |

### Heat-transfer and atmospheric diagnostics

| Field | Unit | Definition |
|---|---|---|
| `onb_active` | Boolean | Coil-cell ONB branch selector |
| `T_ONB_C` | °C | Estimated ONB threshold temperature at the current pool pressure |
| `onb_length_m` | m | Sum of coil-cell lengths currently assigned to ONB |
| `extra_W_m` | W/m | Positive boiling-associated outer-wall heat-transfer increment per axial length, defined by (4.8) |
| `chi_CHF` | – | **CHF reference ratio** (4.9): predicted peak wall flux divided by Zuber's saturated-pool estimate, an indicator **not** a safety margin |
| `Q_v_W` | W | Enthalpy power carried away with evaporating water |
| `Q_conv_W` | W | Air-side sensible convection power (positive out of the pool) |
| `Q_rad_W` | W | Net emitted radiative power (positive out of the pool) |
| `E_v_J` | J | Cumulative vapor enthalpy removed |
| `E_conv_J` | J | Cumulative convective energy removed |
| `E_rad_J` | J | Cumulative radiative energy removed |
| `h_n_W_m2K` | W/(m² K) | Natural air-side convective HTC |
| `h_f_W_m2K` | W/(m² K) | Forced air-side convective HTC |
| `h0_W_m2K` | W/(m² K) | Mixed HTC before Ackermann correction |
| `h_eff_W_m2K` | W/(m² K) | Effective HTC after Ackermann correction |
| `phi` | – | Blowing parameter $\phi$ in (6.13a) |
| `F_A` | – | Ackermann factor $F_A$ in (6.13b) |
| `Ra_n` / `Re_f` | – | Natural-convection Rayleigh / forced-convection Reynolds at the gas film |
| `mixed_convection_model` | text | `combined` or `maximum` combination policy |
| `u_m_s` | m/s | Configured imposed air velocity over the surface |
| `n_evaluations` | count | Recorded number of residual or RHS evaluations reported by the integrator |
| `warnings` | text list | Validity and diagnostic warnings collected by the program |

The program writes the selected fields to semicolon-separated CSVs and accompanying configuration JSON/PNG plots. Main output families are: `transient_L...csv` (time history), `final_coil_profile_L...csv` (axial coil profile), `layers_L...csv` (pool-volume histories), `final_pool_profile_L...csv` (final vertical pool profile), and `interfaces_L...csv` (interface transfers, stratified option). Their names can include the configured coil length and run conditions.

## 8.4 Numerical verification already documented

The numerical verification reports in §verifica/§ document conservation tests, the conservative mixing algorithm, event localization, and temporal/spatial refinement. In the stored **heating** configurations, six vertical volumes and twenty volumes gave very similar results because the top region mixed; the agreement does not necessarily extend to stable cooling stratification [S2]. The time-step sensitivity report also compares 30 s, 15 s and 7.5 s for a previously configured 8 m case. These archived results describe the configurations used at the time; runs with the updated supply/return lengths must be recalculated.

## 8.5 Model scope and unresolved parameters

The principal physical limitations are: **imposed circulation rate** rather than a solved momentum balance; vertical control-volume temperatures rather than resolved circulation and plumes in the pool; empirical natural-convection and subcooled-boiling closure around an idealized immersed horizontal tube; and open-surface evaporation represented by Shah rather than a resolved air–water species transport field. This model does not resolve neighboring-coil-turn interference, bend effects, internal two-phase flow, pool boiling in saturation, or supercritical operation.

The coil heat-transfer area is represented by its **length $L$ [m] and tube diameters $D_i,D_o$ [m]**, with no explicit three-dimensional tube routing. That simplification is a **medium-priority** geometric uncertainty for the preliminary facility layout, rather than an assertion that the approximate layout is unknown. The **tube metal** and corresponding properties still require identification [OQ-01](../review/OPEN_QUESTIONS.md), and the ONB surface coefficient and switching law require specific assessment [OQ-04](../review/OPEN_QUESTIONS.md).

### Configurable applicability checks

The existing code always stops at the liquid-property and Shah temperature boundaries. For convection correlations, out-of-range Reynolds, Prandtl or Rayleigh values can currently produce **warnings while retaining the evaluated correlation**. Adding independent configuration choices to **stop instead** is requested for the Gnielinski, Churchill–Chu and atmospheric correlations, but these options **have not been implemented or tested**; see [OQ-03](../review/OPEN_QUESTIONS.md). The manual therefore does not present them as operational controls.

## 8.6 Scientific versioning

Version the Markdown manual in the GitHub repository with the code. Update documentation and related tests in the same PR as any numerical model change. Use a commit hash in technical results to identify the analyzed source state. Readers can comment line by line in GitHub reviews. For presentation or archival use, generate PDF from the versioned source instead of using PDF as the master editable format.

## 8.7 Planned comparison and sensitivity studies (not yet completed)

**Pool-only versus coupled sensitivity.** The present model solves the prescribed-flow circuit, the two-node metal wall and the pool together. Although heater power and circuit flow rate are inputs, the actual wall-to-pool power $Q_p(t)$ is an **output**. For an interpretable pool-only sensitivity study, a separately defined pool energy-input history should therefore be imposed identically across cases; vary water level/inventory, exposed area, mixing/stratification and atmospheric conditions without silently changing the heat input. In a second, explicitly **coupled** study, vary coil length, imposed flow, power and wall/boiling assumptions, allowing $Q_p(t)$ to respond. Compare surface and bulk temperatures, evaporation mass and rates, stored energies, heat-transfer rates, event times and conservation residuals. A pool-only forcing capability is a **planned test setup**, not an implemented independent solver; see [OQ-10](../review/OPEN_QUESTIONS.md).

**Wind and ambient conditions.** Study imposed wind speed, ambient air temperature, relative humidity, effective radiative temperature and the wind-path characteristic length/direction in controlled one-at-a-time and selected combined-factor matrices. Report both instantaneous surface fluxes and integrated water loss, and identify whether a run stopped before the requested duration. These campaigns are not interchangeable with temporal/spatial numerical convergence tests; see [OQ-09](../review/OPEN_QUESTIONS.md).

**Comparison against CFD.** A future CFD benchmark should use consistent physical geometry and boundary/initial conditions, with mesh and time-step checks, to assess tube-wall temperature and flux distributions, plume-driven mixing and local pool stratification. Integral $Q_p(t)$ can also be compared, but **evaporation cannot be taken as a CFD prediction unless the chosen CFD model actually resolves the relevant free-surface heat and mass transport**. No CFD or experimental validation of the current HEATREM reduced-order pool model has yet been established; see [OQ-07](../review/OPEN_QUESTIONS.md).

**Correlation validity as a separate gate.** Before interpreting those studies, add individually configurable stop/warn decisions for correlation-domain exceedances, including the Gnielinski, Churchill–Chu and atmospheric branches, while retaining the existing Shah/property/physical terminal events. A strict stop should return a clearly named event at the first accepted-state validity boundary, with corresponding time and controlling correlation parameters; provisional nonlinear/ODE trial states require separate treatment. These controls remain **future implementation work**, not existing config.py options; see [OQ-03](../review/OPEN_QUESTIONS.md).
