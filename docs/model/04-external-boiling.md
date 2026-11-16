# 4. External convection and subcooled boiling

## 4.1 Physical problem

The submerged outer tube surface transfers heat into the pool water. For a sufficiently cool wall, the transfer is modeled as natural convection. With rising wall superheat, nucleation may begin while the bulk water is still subcooled relative to local saturation. The code then applies a subcooled-boiling heat-flux closure [R6]. All coil cells use the bulk temperature $T_b$ of the tube-containing pool layer and the pressure $p_{\rm ext}$ from (2.8).

## 4.2 Natural convection: Churchill–Chu

Water properties are evaluated at $T_f=(T_{w,o}+T_b)/2$, the mean temperature of the outer wall and local bulk pool. For the outer cylinder diameter $D_o$:

**Equation (4.1)**

```math
\nu=\frac{\mu}{\rho},\quad\alpha=\frac{k}{\rho c_p},\quad
Pr=\frac{\nu}{\alpha},\quad Ra_D=\frac{g\beta |T_{w,o}-T_b|D_o^3}{\nu\alpha}.
```

For a horizontal cylinder [R5], the adopted mean Nusselt number and heat flux are

**Equation (4.2)**

```math
Nu_D=\left[0.60+\frac{0.387Ra_D^{1/6}}
{(1+(0.559/Pr)^{9/16})^{8/27}}\right]^2,\qquad
h_o=\frac{kNu_D}{D_o},\quad q''_{\rm NC}=h_o(T_{w,o}-T_b).
```

Here $h_o$ is the outer HTC [W/(m² K)] and $q''_{\rm NC}$ the signed natural-convection flux [W/m²]. Correlation limits in $Ra_D$ address empirical extrapolation; the geometry of neighboring turns and the nearby bottom cannot be represented by a simple on/off validity flag.

## 4.3 Onset of nucleate boiling

The ONB threshold $T_{\rm ONB}$ is computed by intersecting the natural-convection flux with the Bergles–Rohsenow incipience relation in the form reported by Liu et al. (2022), Eq. 4 [R6]:

**Equation (4.3)**

```math
T_{\rm ONB}-T_{\rm sat}(p)=0.556
\left[\frac{556.3\,q''_{\rm NC}(T_{\rm ONB},T_b)}
{p^{1.156}}\right]^{0.3538p^{0.0234}}.
```

The empirical expression uses $p$ in **Pa** and $q''$ in **W/m²**. A bounded bisection (35 iterations in the current implementation) finds the threshold. The fixed count is an implementation choice, not a physically fitted parameter. If no bracket is found, the solver raises an error rather than assigning an invented threshold.

## 4.4 Nucleate boiling correlation

Rohsenow's saturated nucleate pool-boiling relation [R7] provides one component of the subcooled model. With saturated-liquid and vapor properties at $p_{\rm ext}$,

**Equation (4.4)**

```math
Pr_{l,s}=\frac{c_{p,l,s}\mu_{l,s}}{k_{l,s}},\quad
\Delta T_s=\max(T_{w,o}-T_{\rm sat},0),
```

**Equation (4.5)**

```math
q''_{\rm NB}=\mu_{l,s}h_{fg}
\sqrt{\frac{g(\rho_{l,s}-\rho_{v,s})}{\sigma}}
\left[\frac{c_{p,l,s}\Delta T_s}{C_{sf}h_{fg}Pr_{l,s}^{n_R}}\right]^3 .
```

$C_{sf}$ is an empirical surface/fluid coefficient and $n_R$ an empirical exponent. Their default values are assumed inputs and have not been calibrated for the HEATREM coil.

## 4.5 Combined subcooled heat flux

The code combines bulk subcooled natural convection and a nucleate boiling term as described for a PRHR exchanger by Liu et al. [R6]:

**Equation (4.6)**

```math
q''_{{\rm sat},NC}=h_o\max(T_{w,o}-T_{\rm sat},0),
```

**Equation (4.7)**

```math
q''_o=
\begin{cases}
q''_{\rm NC},& T_{w,o}<T_{\rm ONB},\\
\sqrt{(q''_{\rm NC})^2+(q''_{\rm NB}-q''_{{\rm sat},NC})^2},
& T_{w,o}\geq T_{\rm ONB}.
\end{cases}
```

In (4.6), $h_o$ retains the value calculated with the actual subcooled bulk temperature. The diagnostic additional heat flux is

**Equation (4.8)**

```math
q''_{\rm extra}=\max(q''_o-q''_{\rm NC},0).
```

This additional flux is **not** converted into evaporated mass. The threshold equation (4.3) and the boiling curve (4.5) are independent empirical relations; a slight discontinuity can arise at ONB, discussed in the repository ONB investigation [S3].

In the **uniform-pool LSODA** model, the branch is evaluated from the current state. In the **stratified backward-Euler** model, the branch selector is fixed at the beginning of each substep while the selected heat flux is evaluated at the new temperatures. That choice avoids some nonlinear convergence issues near a discontinuous switch; it is explicitly part of the numerical method.

## 4.6 Critical heat flux diagnostic

The Zuber saturated pool-boiling CHF reference [R8] is used as a diagnostic:

**Equation (4.9)**

```math
q''_{\rm CHF,Z}=0.131h_{fg}\sqrt{\rho_{v,s}}
[\sigma g(\rho_{l,s}-\rho_{v,s})]^{1/4},\qquad
\chi_{\rm CHF}=\frac{\max_j q''_{o,j}}{q''_{\rm CHF,Z}}.
```

It supplies a scale for comparison; the code does not use $\chi_{\rm CHF}$ to select another heat-transfer regime.

**Implementation:** correlations.py: natural_convection_flux, soglia_onb, bergles_rohsenow_superheat_K, rohsenow_saturated_heatflux, scambio_esterno, zuber_saturated_chf_W_m2. See [bibliography](09-references.md).
