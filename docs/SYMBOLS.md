# Symbols and equations — lookup index

This index is a **reader's quick-reference**, not a second derivation of the model. Find a symbol with **Ctrl+F** on this page (search by its plain-text identifier, e.g. `p_v,s` or `C_sf`), then open the section where it is defined. Numerical default values are collected in [Section 8.1](model/08-operation-and-verification.md#81-reference-configuration).

| Symbol | Plain-text search | Definition | Where to look |
|---|---|---|---|
| $T_s$ | `T_s` | Water-surface temperature: HEATREM uses the top pool volume's bulk temperature [°C] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $T_a$ | `T_a` | Prescribed ambient air temperature [°C] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $T_f$ | `T_f` | Air/vapor gas-film temperature, $(T_s+T_a)/2$ [°C] | [§6.3](model/06-atmosphere.md#63-moist-gas-film-properties) |
| $T_r$ | `T_r` | Effective radiative surroundings temperature [K in radiation equation] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $p_a$ | `p_a` | Total ambient atmospheric pressure [Pa] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $p_{v,s}$ | `p_v,s` | Vapor partial pressure immediately over liquid surface; $p_{\rm sat}(T_s)$ [Pa] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $p_{v,a}$ | `p_v,a` | Ambient vapor partial pressure; $\varphi p_{\rm sat}(T_a)$ [Pa] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $p_{v,f}$ | `p_v,f` | Mean gas-film vapor partial pressure, $(p_{v,s}+p_{v,a})/2$ [Pa] | [§6.3](model/06-atmosphere.md#63-moist-gas-film-properties) |
| $\varphi$ | `relative humidity` | Prescribed relative humidity, fraction 0–1 | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $\rho_d,\rho_m$ | `rho_d`, `rho_m` | Dry-air-component density / total humid-gas density [kg/m³] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $\omega$ | `omega` | Water vapor mass per unit mass dry air [kg/kg] | [§6.1](model/06-atmosphere.md#61-physical-boundary) |
| $x_\ell,Y_\ell,W_\ell$ | `x_l`, `Y_l`, `W_l` | Gas mole fraction, mass fraction, molecular weight | [§6.3](model/06-atmosphere.md#63-moist-gas-film-properties) |
| $\Phi_{\ell k}$ | `Phi_lk` | Gas-mixture interaction factor, defined by Wilke form | [§6.3](model/06-atmosphere.md#63-moist-gas-film-properties) |
| $\mu_f,k_f,c_{p,f}$ | `mu_f`, `k_f`, `cp_f` | Viscosity, thermal conductivity and heat capacity of moist-gas film | [§6.3](model/06-atmosphere.md#63-moist-gas-film-properties) |
| $e_{\rm nat},e_{\rm forced}$ | `e_nat`, `e_forced` | Shah natural / wind-driven evaporation estimates [kg/(m² h)] | [§6.2](model/06-atmosphere.md#62-free-surface-evaporation-correlations) |
| $\dot m_{\rm ev}$ | `m_ev` | Evaporated water mass rate [kg/s] | [§6.2](model/06-atmosphere.md#62-free-surface-evaporation-correlations) |
| $j_{\rm ev}$ | `j_ev` | Evaporative mass flux $\dot m_{\rm ev}/A_p$ [kg/(m² s)] | [§6.5](model/06-atmosphere.md#65-evaporation-corrected-sensible-heat-and-radiation) |
| $\phi$ | `phi` | Ackermann blowing parameter, dimensionless | [§6.5](model/06-atmosphere.md#65-evaporation-corrected-sensible-heat-and-radiation) |
| $F_A$ | `F_A` | Ackermann correction factor, dimensionless | [§6.5](model/06-atmosphere.md#65-evaporation-corrected-sensible-heat-and-radiation) |
| $h_0,h_{\rm eff}$ | `h0`, `h_eff` | Sensible HTC before / after Ackermann [W/(m² K)] | [§6.5](model/06-atmosphere.md#65-evaporation-corrected-sensible-heat-and-radiation) |
| $h_v$ | `h_v` | Specific enthalpy of vapor leaving the surface [J/kg] | [§5.1](model/05-pool.md#51-single-temperature-reference-model) |
| $A_p,P_p$ | `A_p`, `P_p` | Pool plan area [m²] and perimeter [m] | [§6.4](model/06-atmosphere.md#64-natural-and-forced-sensible-convection) |
| $L_n,L_f$ | `L_n`, `L_f` | Natural-convection $A_p/P_p$ and forced-convection wind-path lengths [m] | [§6.4](model/06-atmosphere.md#64-natural-and-forced-sensible-convection) |
| $\mathrm{Re,Pr,Ra,Nu}$ | `Re`, `Pr`, `Ra`, `Nu` | Reynolds, Prandtl, Rayleigh, Nusselt numbers | [§3.2](model/03-circuit-and-wall.md#inside-convection-gnielinski), [§4.2](model/04-external-boiling.md#42-natural-convection-churchillchu) |
| $D_i,D_o$ | `D_i`, `D_o` | Inner / outer tube diameters [m] | [§2.1](model/02-geometry-and-properties.md#21-from-physical-tube-to-control-volumes) |
| $L_m,L,L_r,L_H$ | `L_m`, `L`, `L_r`, `L_H` | Supply, coil, return, heated lengths [m] | [§2.1](model/02-geometry-and-properties.md#21-from-physical-tube-to-control-volumes) |
| $M_{c,j},h_{c,j}$ | `M_cj`, `h_cj` | Stored circuit-cell mass [kg] and specific enthalpy [J/kg] | [§3.1](model/03-circuit-and-wall.md#circuit-conservation) |
| $\dot Q_{H,j},\dot Q_{i,j}$ | `Q_Hj`, `Q_ij` | Heater source and fluid-to-wall power for cell $j$ [W] | [§3.1](model/03-circuit-and-wall.md#circuit-conservation) |
| $C_{w,j},R_{w,j}$ | `C_wj`, `R_wj` | Wall thermal capacity [J/K] / radial resistance [K/W] | [§2.2](model/02-geometry-and-properties.md#22-tube-metal) |
| $C_{sf},n_R$ | `C_sf`, `n_R` | Rohsenow surface-fluid coefficient / Prandtl exponent | [§4.4](model/04-external-boiling.md#44-rohsenow-correlation-for-saturated-nucleate-pool-boiling) |
| $T_{\rm ONB}$ | `T_ONB` | Estimated onset-of-nucleate-boiling wall temperature | [§4.3](model/04-external-boiling.md#43-onset-of-nucleate-boiling) |
| $q''_{\rm NC},q''_{\rm NB}$ | `q_NC`, `q_NB` | Natural-convection and Rohsenow boiling wall heat fluxes [W/m²] | [§4.2](model/04-external-boiling.md#42-natural-convection-churchillchu), [§4.4](model/04-external-boiling.md#44-rohsenow-correlation-for-saturated-nucleate-pool-boiling) |
| $\chi_{\rm CHF}$ | `chi_CHF` | CHF reference ratio; diagnostic only | [§4.6](model/04-external-boiling.md#46-critical-heat-flux-diagnostic) |
| $M_i,h_i$ | `M_i`, `h_i` | Pool-volume mass [kg] / specific enthalpy [J/kg] | [§5.2](model/05-pool.md#52-stratified-vertical-control-volumes) |
| $F_{i+1/2}$ | `F_i+1/2` | Kinematic interlayer mass flux relative to moving face [kg/s] | [§5.2](model/05-pool.md#52-stratified-vertical-control-volumes) |
| $\Phi_{i+1/2}$ | `Phi_i+1/2` | Signed energy transport through layer face [W] | [§5.2](model/05-pool.md#52-stratified-vertical-control-volumes) |
| $G,h_G,E_G$ | `G`, `h_G`, `E_G` | Instability-mixing group, common enthalpy, stored group energy | [§5.3](model/05-pool.md#53-stability-and-instantaneous-conservative-mixing) |
| $\mathbf y,\mathbf U,\mathbf S$ | `y`, `U`, `S` | State vector, stored quantities, source vector in BE equations | [§7.3](model/07-numerical-methods.md#73-stratified-pool-backward-euler-be) |
| $\Delta t$ | `delta t` | Numerical integration step [s] | [§7.4](model/07-numerical-methods.md#74-nonlinear-solve-scaling-and-choice-of-30-s) |
| $R_E,R_M$ | `R_E`, `R_M` | Energy [J] and mass [kg] conservation residuals | [§7.7](model/07-numerical-methods.md#77-conservation-audits) |

See also [Chapter 1 — General nomenclature](model/01-scope-and-symbols.md#13-symbols-and-units) and [Chapter 8 — Output field dictionary](model/08-operation-and-verification.md#83-output-fields--definitions-and-units).

