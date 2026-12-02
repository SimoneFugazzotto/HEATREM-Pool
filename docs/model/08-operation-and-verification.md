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
| Wall material and thermal properties | **Metal/grade to be identified**; provisional inputs: 7850 kg/m³; 500 J/(kg K); 16 W/(m K) ([OQ-01](../OPEN_QUESTIONS.md)) |
| Pool plan, configured rim height and initial water level | 2 × 4 m; 1 m; 0.30 m (rim height is used only for the overflow stopping event) |
| Initial pool and tube-wall temperatures | 20 °C |
| Tube bottom clearance | 0.05 m |
| Supply / coil / return cells | 12 / 40 / 12 |
| Pool nodes below / within / above coil band | 4 / 1 / 1 |
| Pool atmospheric pressure, air temperature, relative humidity | 101325 Pa; 20 °C; 0.50 |
| Wind speed and radiative temperature | 0 m/s; 20 °C |
| Surface emissivity | 0.96 |
| Incident horizontal shortwave, effective albedo, fraction of floor power returned as heat | 0 W/m², 0.06, 0.0 |
| Shortwave deposition and provisional effective absorptance | `volumetric` with 0.60 |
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

For a stratified weather run, set `weather_mode = 'hourly'` and select the normalized CSV with `weather_csv`. Select the first row with `weather_start` as an ISO civil timestamp with UTC offset, or set it to `None` to start at the first row of the file. The supplied configuration points to the Giardini Reali TMY and the 22 August pilot. For the 20 January pilot use `2026-01-20T09:00:00+01:00`. The reader needs one consecutive row per hour, including any final partial hour. It uses `T_sky_C` as the effective radiative temperature of an unobstructed sky. The scalar mode is `weather_mode = 'constant'`.

The hourly solver applies each row until the next boundary and uses its atmospheric pressure for the gas film, evaporation, pool-water properties, coil-side hydrostatic pressure, ONB and saturation limits. At an hour change the accepted layer masses and enthalpies from the old step enter the next energy balance. Distinct pressures have separate IAPWS tables. At exact hour boundaries the saved state comes from the step just completed and the exported instantaneous weather and fluxes use the new interval. When the new interval itself triggers a stopping event, the final sample retains the last valid fluxes. The input JSON records all selected weather rows. Physical and empirical validity policies apply to each hour, including the existing lower bound of 0.01 °C on air temperature and the Shah air-temperature range.

Set `rain_enabled = True` to collect liquid precipitation on the full horizontal pool area. Constant weather uses `rain_mm_h` in config.py. Hourly weather uses the `rain_mm_h` column of the normalized CSV. One millimetre deposits one kilogram per square metre. Incoming liquid enthalpy is added at the top layer using `rain_temperature_C`, which defaults to the current air temperature when set to `None`. Rain-disabled runs apply zero rain, and rain-enabled runs use a separate `rain/` results folder. The existing rim event stops the run at overflow.

For a solar run, set **solar_irradiance_W_m2** in config.py to the horizontal irradiance reaching the water surface. Set **solar_model** to `volumetric`, `surface`, `hybrid`, `bottom` or `spectral`. Volumetric, hybrid and bottom runs have distinct output folders. The input JSON records the selected parameters. [Section 6.6](06-atmosphere.md#66-absorbed-shortwave-radiation) describes the heat deposition in each case.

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
| M_rain_kg, E_rain_J | kg, J | Cumulative rain mass and incoming liquid enthalpy |
| rain_mm_h, m_dot_rain_kg_s, Q_rain_W | mm/h, kg/s, W | Applied precipitation intensity and incoming mass and enthalpy rates |
| **H_m** | m | Elevation of the liquid free surface above the pool floor |
| **Q_p_W** | W | Total tube **outer-wall-to-pool** heat-transfer rate |
| **Q_solar_W**, **E_solar_J** | W, J | Total solar heat into water and its integral since the initial instant |
| Q_solar_incident_W, Q_solar_reflected_W | W | Horizontal incident power over the pool and the portion reflected at the free surface |
| Q_solar_floor_W, Q_solar_floor_return_W | W | In the spectral model, power reaching the floor and immediate heat return. With fixed effective absorptance, unallocated shortwave power and zero separate return |
| Q_solar_layers_W | W | Solar heat by layer, ordered from bottom to surface, including any floor heat return |
| **Q_i_W** | W | Total circuit-fluid-to-inner-wall heat-transfer rate |
| **Q_w_storage_W** | W | Net thermal accumulation rate in the tube wall, $Q_i-Q_p$ |
| **R_E_J** | J | Total energy-conservation residual from (7.6) |
| **R_M_kg** | kg | Pool plus evaporated mass minus initial pool mass and collected rain |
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
| `evaporation_model` | text | `shah` (default), `sr-q`, `rohwer`, `sr`, `ryan-harleman` or `adams`. See [Section 6](06-atmosphere.md#62-free-surface-evaporation-correlations). |
| `u_m_s` | m/s | Scalar air velocity from the configuration. The time series is in `weather`. |
| `weather` | °C, fraction, m/s, Pa | Applied air and radiative temperatures, relative humidity, wind and atmospheric pressure at saved times. Exported as individual transient CSV columns. |
| `p_ext_Pa` | Pa | Atmospheric pressure plus the hydrostatic head above the tube band |
| `n_evaluations` | count | Recorded number of residual or RHS evaluations reported by the integrator |
| `warnings` | text list | Validity and diagnostic warnings collected by the program |

The program writes the selected fields to semicolon-separated CSVs and accompanying configuration JSON/PNG plots. Main output families are: `transient_L...csv` (time history), `final_coil_profile_L...csv` (axial coil profile), `layers_L...csv` (pool-volume histories), `final_pool_profile_L...csv` (final vertical pool profile), and `interfaces_L...csv` (interface transfers, stratified option). Their names can include the configured coil length and run conditions.


### Figures written by `main.py`

`main.plots(runs)` uses `run_plots.py` to draw the results of the current run into the run-specific `results/.../images/` folder. CSV exports and solver behavior do not depend on the plotting code. For each coil length the figures show pool temperatures and vertical profiles, coil inlet and outlet temperatures, evaporation rate (solid, left axis) with cumulative evaporated mass (dashed, right axis), outer-wall profiles with dots on the cells in the ONB branch, the normalized ONB-active length, surface losses compared with the coil heat rate, and the conservation diagnostics. A uniform pool is drawn as a single temperature curve; no reference or refinement simulations are started automatically.

The `images/ambient conditions/` folder shows the air temperature, relative humidity, pool-level wind, atmospheric pressure, incident shortwave and equivalent incoming longwave. The precipitation figure shows rainfall intensity and cumulative rain collected by the pool. When the input weather includes precipitation, the rainfall series is shown independently of the collection flag.

In the surface-loss figure, evaporative cooling is the outgoing vapor enthalpy minus the liquid enthalpy carried away with the evaporated mass, $\dot m_{\rm ev}(h_v-h_s)$, with $h_s$ the specific enthalpy of the uppermost pool volume. Pool heating therefore includes the term $\dot m_{\rm ev}h_s$ and is not simply the time derivative of the remaining pool enthalpy. Circuit and wall heating is the heater power minus the coil-to-pool power. Hatching shows only positive contributions; the curves keep their signed values.

All figures use the palette in `heatrem_style.py`: blue, brick red, teal green, ochre, grey. The coil lengths 8, 10 and 12 m always use blue, red and green; surface or pool temperatures are blue, mean or inner wall ochre, bottom or hot inlet red. Figures for presentations are built separately ([presentation/README.md](../../presentation/README.md)).

## 8.4 Numerical verification already documented

The numerical verification reports in [`verifica/`](../../verifica/README.md) document conservation tests, the conservative mixing algorithm, event localization, and temporal/spatial refinement. In the stored **heating** configurations, six vertical volumes and twenty volumes gave very similar results because the top region mixed; the agreement does not necessarily extend to stable cooling stratification [S2]. These archived reports used the earlier 8.5/6.5 m circuit. For the current 15/14 m circuit, the presentation data contain a grid comparison at four levels and a time-step comparison (30, 15, 7.5 s), both for the stratified L = 8 m case (`presentation/data/verification/`). After 8 h, the reference grid and the finest grid differ by 0.003 K in surface temperature and 0.11 kg (0.04 %) in cumulative evaporation; for the time step see Section 7.4.

The six approved eight-hour cases used for the presentation figures (`presentation/data/cases/thermal_*`) already use the 15/14 m geometry. On 30 November 2026 they were rerun with the current code and default settings (Shah evaporation, `correlation_validity = 'stop'`) by `verifica/reproduce_approved_cases.py`: all six completed eight hours, and the largest relative difference from the stored CSVs was 2.7×10⁻⁶. See the [verification index](../../verifica/README.md#current-code-reproduction-of-the-approved-cases).

## 8.5 Model scope and unresolved parameters

The principal physical limitations include imposed circulation rate, a vertical control-volume representation of the pool, empirical natural-convection and subcooled-boiling closures around an idealized immersed horizontal tube, and an empirical free-surface evaporation law. This model does not resolve neighboring-coil-turn interference, bend effects, internal two-phase flow, pool boiling in saturation, or supercritical operation.

The coil heat-transfer area is represented by its **length $L$ [m] and tube diameters $D_i,D_o$ [m]**, with no explicit three-dimensional tube routing. That simplification is a **medium-priority** geometric uncertainty for the preliminary facility layout, rather than an assertion that the approximate layout is unknown. The **tube metal** and corresponding properties still require identification [OQ-01](../OPEN_QUESTIONS.md), and the ONB surface coefficient and switching law require specific assessment [OQ-04](../OPEN_QUESTIONS.md).

### Empirical validity and model limits

Set `correlation_validity` in [`config.py`](../../config.py). With `'stop'` (default), invalid initial conditions produce a configuration error. A boundary detected during integration ends the case with `CORRELATION_VALIDITY_LIMIT` and includes the terminal sample in the results. With `'warn'`, HEATREM evaluates the correlations at the actual state and reports the first detected violation for each check, including the value, bound and time in seconds. The checks cover the initial condition and solver steps, including steps between CSV samples. As with the other events, detection of a crossing and return within a single solver step depends on time resolution.

| Correlation or implementation | Runtime bounds and assumptions | Source |
|---|---|---|
| Internal laminar tube flow | $Re\leq2300$ uses $Nu=3.66$, assuming fully developed flow in a circular tube at uniform wall temperature. Entrance effects and bend geometry require separate assessment. | [R3] |
| Gnielinski transition and turbulent flow | $2300<Re<4000$ interpolates to the turbulent endpoint. The code uses the turbulent relation from $Re=4000$ up to $5\times10^6$. Both branches using that relation require $0.5\le Pr\le2000$. | [R4], [R14] Eqs. (8.21), (8.62) |
| Churchill–Chu on the immersed tube | $10^{-6}\le Ra_D\le10^{12}$ for cells with nonzero heat flux. The lower bound comes from the original paper's reliability discussion. The upper bound comes from the handbook. The formulation assumes an isolated horizontal cylinder. | [R5] Eq. (10) and conclusion 3, [R14] Eq. (9.34) |
| Free-surface natural convection | Unstable layer $10^4\le Ra<10^7$ or $10^7\le Ra\le10^{11}$, depending on the branch. Stable layer $10^5\le Ra\le10^{10}$. At exact neutral buoyancy the computed natural convection contribution is zero. | [R14], Eqs. (9.30)–(9.32) |
| Free-surface forced convection | For an imposed wind, the laminar plate branch uses $Re\le5\times10^5$ and $Pr\ge0.6$. The plate branch with a laminar leading section uses $5\times10^5<Re\le10^8$ and $0.6\le Pr\le60$. | [R14], Eqs. (7.30), (7.38) |
| Shah evaporation | Free-surface water 7.1–94.2 °C, ambient air 6.3–269 °C, relative humidity 0–98%, wind 0–8.5 m/s, free-surface area 0.022–525 m². These marginal bounds describe the overall verification dataset. | [R10], Ch. 6, Table 3 |
| Bergles–Rohsenow ONB, Rohsenow, Liu/PRHR and Zuber | ONB and PRHR are transferred to the HEATREM geometry. Rohsenow assumes a surface–fluid pair and nucleate pool boiling. The available sources give no verified numerical envelope for the implemented combination on this coil. Zuber CHF remains a diagnostic. | [Bergles and Rohsenow (1964)](https://doi.org/10.1115/1.3688697), [R6]–[R8], [R20] |
| Gas properties, mixed convection, Ackermann, radiation and pool layers | Physical property domains and parameter checks still apply. The mixed-convection rule, film approximation, emissivity, layer mixing and geometry are model assumptions with no additional empirical range checks. | [R1], [R2], [R9], [R11]–[R17], [R21], [R22] |

Net surface condensation ($p_{v,s}/p_{v,a}<1$) follows the same policy: `stop` halts the run, `warn` records it and continues with zero evaporation mass and latent flux, since condensation is not modeled. A gas-film temperature $(T_s+T_a)/2<0.01$ °C, where the IAPWS-95 vapor properties are extrapolated, follows the same policy. The liquid-property, saturation, overflow and coil-submergence boundaries apply in both modes. So do errors such as an unavailable ONB bracket or a film state inside the water-density anomaly. Extrapolation can continue only while the implemented equations and properties remain defined.

## 8.6 Scientific versioning

Version the Markdown manual in the GitHub repository with the code. Update documentation and related tests in the same PR as any numerical model change. Use a commit hash in technical results to identify the analyzed source state. Readers can comment line by line in GitHub reviews. For presentation or archival use, generate PDF from the versioned source instead of using PDF as the master editable format.

## 8.7 Planned comparison and sensitivity studies (not yet completed)

**Pool-only versus coupled sensitivity.** The present model solves the prescribed-flow circuit, the two-node metal wall and the pool together. Although heater power and circuit flow rate are inputs, the actual wall-to-pool power $Q_p(t)$ is an **output**. For an interpretable pool-only sensitivity study, a separately defined pool energy-input history should therefore be imposed identically across cases; vary water level/inventory, exposed area, mixing/stratification and atmospheric conditions without silently changing the heat input. In a second, explicitly **coupled** study, vary coil length, imposed flow, power and wall/boiling assumptions, allowing $Q_p(t)$ to respond. Compare surface and bulk temperatures, evaporation mass and rates, stored energies, heat-transfer rates, event times and conservation residuals. A pool-only forcing capability is a **planned test setup**, not an implemented independent solver; see [OQ-09](../OPEN_QUESTIONS.md).

**Wind and ambient conditions.** Study imposed wind speed, ambient air temperature, relative humidity, effective radiative temperature and the wind-path characteristic length/direction in controlled one-at-a-time and selected combined-factor matrices. Report both instantaneous surface fluxes and integrated water loss, and identify whether a run stopped before the requested duration. These campaigns are not interchangeable with temporal/spatial numerical convergence tests; see [OQ-09](../OPEN_QUESTIONS.md).

**Comparison against CFD.** A future CFD benchmark should use consistent physical geometry and boundary/initial conditions, with mesh and time-step checks, to assess tube-wall temperature and flux distributions, plume-driven mixing and local pool stratification. Integral $Q_p(t)$ can also be compared, but **evaporation cannot be taken as a CFD prediction unless the chosen CFD model actually resolves the relevant free-surface heat and mass transport**. No CFD or experimental validation of the current HEATREM reduced-order pool model has yet been established; see [OQ-07](../OPEN_QUESTIONS.md).

**Correlation validity in sensitivity studies.** Record the selected `correlation_validity` mode with each run. If a run stops at an empirical limit, report the event time and controlling correlation. If it continues in `warn` mode, report any ranges exceeded. See [Empirical validity and model limits](#empirical-validity-and-model-limits).

## 8.8 Ambient forcing and Giardini Reali pilot runs

### Weather input and hourly alignment

The [Torino-EPW dataset](https://zenodo.org/records/14905721) provides the Torino Giardini Reali typical meteorological year (TMY), constructed from ARPA Piemonte records for 2014–2023. The normalized CSV contains 8,760 consecutive hourly intervals. The EPW labels the end of each interval in fixed UTC+1. The normalized CSV records both standard time and civil time in Europe/Rome. The calendar year 2026 supplies civil timestamps and daylight-saving transitions for the synthetic TMY.

The importer converts pressure from hPa to Pa for this release and relative humidity from percent to fraction. Wind is scaled to 0.30 m above the water following [Shah (2023), Eq. (8)](https://doi.org/10.1080/23744731.2022.2133854), using $u_{0.30}=u_{\rm ref}(0.30/z_{\rm ref})^{1/7}$. The 10 m reference height is a pilot assumption pending confirmation for the station. The released EPW uses the missing code 99 for the precipitation accumulation period. The importer assigns the liquid precipitation depth to its one-hour record.

### Boundary conditions and balances

The scalar mode takes its ambient inputs from configuration. The stratified hourly mode takes air temperature, relative humidity, pool-level wind, pressure, incident shortwave and effective sky temperature from the normalized CSV. The pressure of each interval enters evaporation, sensible convection, the liquid-property table, the external coil pressure and the boiling limits. Each time step ends at or before the next forcing change, and the last accepted layer masses and enthalpies enter the next balance. See [Section 8.2](#82-input-and-execution).

Global horizontal irradiance $G_{\rm HI}$ is applied over the full exposed pool area $A_p$. The pilot uses an effective absorptance $\alpha_{\rm eff}=0.60$ of incident shortwave and assumes an unobstructed pool. The radiative power entering the water is

~~~math
\dot Q_{\rm rad,in}=\dot Q_{\rm solar}-\dot Q_{\rm rad},\qquad
\dot Q_{\rm solar}=\alpha_{\rm eff}A_p G_{\rm HI},\qquad
\dot Q_{\rm rad}=\epsilon A_p(\sigma_{\rm SB}T_{s,K}^4-L_\downarrow).
~~~

Here $L_\downarrow$ is the incident longwave flux estimated for the TMY with PREDYCE. The importer represents it by an equivalent sky temperature. The scalar radiative reference of 20 °C corresponds to 418.8 W/m² incident longwave. The hourly mode uses the TMY longwave in the same term. The signs in this sum follow the pool balance in [Section 5.1](05-pool.md#51-single-temperature-reference-model). [TMY methodology](https://doi.org/10.1016/j.dib.2025.111708)

Rain collection is optional. When enabled, the model uses 1 kg/m² per mm over $A_p$ and adds the liquid enthalpy at the top layer. The rain temperature defaults to the air temperature and can be prescribed separately. The cumulative rain mass $M_{\rm rain}$ and its associated energy $E_{\rm rain}$ are recorded separately from evaporation.

### Completed numerical pilots

The piloted configuration uses the stratified pool, an 8 m² surface, a 10 m coil and a 50 kW heater. All four runs reached the requested duration.

| TMY window in Torino civil time | Final surface temperature [°C] | Final level [cm] | Evaporated [kg] | Rain collected [kg] |
|---|---:|---:|---:|---:|
| 20 January, 09:00–17:00 (EPW end hours 10–17) | 76.62 | 26.85 | 300.23 | 0 |
| 22 August, 09:00–17:00 (EPW end hours 9–16) | 73.34 | 26.08 | 356.96 | 0 |
| 7 April, 22:00–00:00, rain collection disabled | 48.81 | 29.95 | 23.36 | 0 |
| 7 April, 22:00–00:00, rain collection enabled | 48.51 | 30.21 | 23.19 | 20.80 |

January uses the warn policy because air temperature falls below the Shah empirical limit of 6.3 °C. Both April cases use the same hourly weather, with 2.6 mm of rain in the second hour. Rain collection raised the final level by 2.62 mm. The balances were checked for all four runs. A flat hourly profile reproduced the scalar calculation in the regression test. The input JSON records the selected hours, and `images/ambient conditions/` contains air, radiation and precipitation plots.

The pilots verify the numerical implementation. The seasonal sensitivity campaign, the independent pool-only comparison and support for air temperatures below 0.01 °C remain open. See [OQ-09](../OPEN_QUESTIONS.md).
