# 8. Configuration, outputs, verification and limits

## 8.1 Reference configuration

The program reads input parameters from config.py. The table below describes the **reference case**, not required fixed values of the mathematical model.

| Quantity | Default |
|---|---|
| Heater power and heated supply length | 50 kW; 1.0 m |
| Circuit mass flow and absolute pressure | 0.10 kg/s; 80 bar |
| Circuit inlet-state initialization | Entire circuit initially 30 °C |
| Supply and return lengths | **15 m and 14 m**, respectively (preliminary reconstruction of Bonifetto technical documentation) |
| Coil lengths investigated | 8, 10 and 12 m |
| Internal/outer tube diameters | 52.5 / 60.3 mm |
| Wall material and thermal properties | **Metal/grade to be identified**; provisional inputs: 7850 kg/m³; 500 J/(kg K); 16 W/(m K) ([OQ-01](../review/OPEN_QUESTIONS.md)) |
| Pool plan, wall height and initial level | 2 × 4 m; 1 m; 0.30 m |
| Initial pool and tube-wall temperatures | 20 °C |
| Tube bottom clearance | 0.05 m |
| Supply / coil / return cells | 12 / 40 / 12 |
| Pool nodes below / within / above coil band | 4 / 1 / 1 |
| Pool atmospheric pressure, air temperature, relative humidity | 101325 Pa; 20 °C; 0.50 |
| Wind speed and radiative temperature | 0 m/s; 20 °C |
| Surface emissivity | 0.96 |
| Rohsenow $C_{sf}$ and exponent $n_R$ | 0.013; 1 |
| Simulation duration and output interval | 8 h; 120 s |
| Stratification/max solver step | 30 s / 30 s |
| IAPWS temperature table interval | approximately 0.5 °C |
| LSODA relative tolerance | $3\times10^{-5}$ |

The supply and return lengths are **preliminary geometry input values** taken from a first reconstruction of Bonifetto's technical documentation. They are set in `config.py` to 15 m and 14 m, respectively. The updated external pipe length is therefore 29 m, excluding the immersed coil. With the configured 12 supply cells, the 1 m equivalent-heater region lies entirely within the first supply cell; that cell receives all 50 kW. The earlier verification reports were calculated with the previous lengths and have not been rerun for these updated inputs.

## 8.2 Input and execution

The Python entry point is main.py. Dependencies in requirements.txt are numpy, scipy, matplotlib and iapws. Select alternative coil lengths, atmospheric conditions, pool representation, number of cells and tolerances in config.py, then run:

~~~bash
python -m pip install -r requirements.txt
python main.py
~~~

This creates separate outputs for each requested coil length. A configuration JSON accompanies the saved numerical results. For stratified output the directory includes pool layer count, integration step, wind and mixed-convection option.

## 8.3 Output variables and definitions

**Primary thermal and evaporation outputs**

| Output field | Meaning |
|---|---|
| **T_superficie_C** | Upper-pool-layer temperature used in free-surface mass/heat transfer |
| **T_fascia_tubi_C** | Tube-band water temperature used for coil outer heat transfer |
| **T_piscina_C** | Mass-averaged enthalpy converted into an equivalent liquid temperature |
| **Q_piscina_W** | Sum of heat passed from outer tube walls to the pool |
| **Q_fluido_W** | Sum of heat leaving the circuit into the inner tube walls |
| **Q_accumulo_W** | Difference Q_fluido_W − Q_piscina_W, equal to wall energy-storage rate |
| **evaporata_kg** | Cumulative mass lost through the free surface |
| **portata_evaporata_kg_s** | Instantaneous surface evaporation rate |
| **livello_m** | Free-surface elevation computed from masses and densities |
| **residuo_J** | Global energy audit residual (7.6) |
| **residuo_massa_kg** | Global water mass audit residual (7.6) |

**Additional calculated fields**

| Field | Definition |
|---|---|
| T_circuito_C | Cell-wise circuit water temperature |
| T_serpentina_C | Circuit fluid temperature in coil cells |
| T_parete_interna_C / T_parete_esterna_C | Radial wall-node temperatures for coil cells |
| ingresso_C / uscita_C | Temperature at coil entry/exit cell centers |
| T_strati_C, quote_strati_m, massa_strati_kg | Layer temperatures, boundaries and water masses |
| q_lineare_W_m | Coil outer power per unit tube length |
| regime | Boolean indicator of selected ONB heat-transfer branch |
| T_ONB_C | Local onset temperature determined by empirical correlation |
| lunghezza_ONB_m | Sum of lengths of coil cells assigned to ONB |
| extra_W_m | Positive extra heat transfer per unit length from (4.8) |
| rapporto_CHF | **CHF reference ratio**: predicted maximum local heat flux divided by the Zuber saturated-pool reference value, used only as an indicator (4.9) |
| Q_convezione_W / Q_irraggiamento_W | Outgoing sensible-convective and radiative surface powers |
| Q_evaporazione_W | Enthalpy carried out with the vapor |
| E_evaporazione_J / E_convezione_J / E_irraggiamento_J | Cumulative outgoing energies |
| h_naturale_W_m2K / h_forzata_W_m2K | Natural/forced surface atmospheric HTC |
| h0_superficie_W_m2K / h_superficie_W_m2K | Combined HTC before/after Ackermann factor |
| phi_ackermann / fattore_ackermann | Dimensionless film-blowing parameter and correction |
| Ra_superficie / Re_superficie | Atmospheric Rayleigh and Reynolds numbers |
| Q_miscelamento_W | Mixing flux reconstructed from pool-layer balance residuals |
| Q_conduzione_strati_W | Molecular conductive heat fluxes between layers |
| portate_interne_kg_s | Kinematic mass transfers relative to moving layer faces |
| evento | Terminal condition or completed-duration status |
| avvisi | Validity or modeling warnings |

Output formats: transitorio_L...csv, profilo_finale_L...csv, strati_L...csv, profilo_finale_piscina_L...csv and (stratified case) interfacce_L...csv; images are written as PNG. CSV uses semicolons for spreadsheet compatibility.

## 8.4 Numerical verification already documented

The repository contains: equivalence checks of the original and refactored uniform model (historical); consistency tests of surface mass/heat transfer and energy audits; stratified pool tests on conservative mixing, mass changes, moving geometry and event localization; temporal/spatial sensitivity studies; and six-versus-twenty-layer comparisons for the examined heating runs.

The most recent six-layer-versus-twenty-layer report found essentially identical results for those heating cases, but **not** for arbitrary cooling conditions: the coarse top layer cannot resolve a stable vertical profile. The results referenced here are from stored verification reports and have not been independently regenerated in this documentation revision.

## 8.5 Limits, uncertainties and proposed sensitivities

Physical risks include uncertain surface-dependent $C_{sf}$ and ONB conditions, empirical cylinder heat transfer in a shallow and confined pool, neglect of bubble-induced motion, vertical-only stratification, imposed flow and missing intermediate exchanger, and reduced-order metal wall representation. A fine-grid wall sensitivity, targeted data-based assessment of ONB and a resolved flow comparison around tubes would quantify important errors.

### Correlation validity controls

As of baseline commit acf1aae, the **Shah bounds are hard stop events**. Some other correlations issue warnings outside specific ranges (for example atmospheric Rayleigh or Reynolds), while the high-end Gnielinski and cylinder-convection applicability ranges do not all cause an automatic stop. Independently configurable strict/continue-with-warning flags have been requested by the reviewer but **are not implemented in the baseline code**. The new user-settable flags must be backed by explicit validity checks and tests before being described as operational.

The tank height is a geometric boundary for the simulation event; the physical roof loading requires a separate engineering assessment and is not determined by the thermal program.

## 8.6 Scientific versioning

Version the Markdown manual in the GitHub repository with the code. Update documentation and related tests in the same PR as any numerical model change. Use a commit hash in technical results to identify the analyzed source state. Readers can comment line by line in GitHub reviews. For presentation or archival use, generate PDF from the versioned source instead of using PDF as the master editable format.
