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

The empirical expression uses $p$ in **Pa** and $q''$ in **W/m²**. The code searches for $T_{\rm ONB}$ by **bisection**: it begins with a lower and upper wall-temperature bound of opposite residual signs, then halves that interval 35 times. For an initial 100 K bracket, the final bracket is narrower than $3\times10^{-9}$ K; this is only numerical root-localization precision, **not** physical accuracy of the ONB correlation. If no root is bracketed, a `ValueError` stops the calculation. The fixed count was adopted as a **numerical implementation choice**. Fewer iterations or a tolerance-based stop could reduce run time; this has not been tested and is not tracked as an open question.

## 4.4 Rohsenow correlation for saturated nucleate pool boiling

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

$C_{sf}$ is an empirical **surface–fluid interaction coefficient** and $n_R$ is a Prandtl-number exponent [R7]. **The present $C_{sf}=0.013$ was taken directly from Liu et al. (2022) which explicitly sets this value in its PRHR analysis [R6]; it was not obtained by fitting HEATREM data.** The paper writes the liquid Prandtl number to the first power in the Rohsenow expression, corresponding to $n_R=1$ (also a conventional choice for water). The coefficient is **not universal**: published water–stainless-steel tabulations give approximately 0.008 for ground-and-polished surfaces, 0.0132 for mechanically polished surfaces and 0.0133 for chemically etched surfaces [R20]. Therefore **0.013 is a defensible provisional reproduction of the 2022 paper, not an established parameter for the HEATREM tube**. The tube metal, surface preparation, roughness and wettability have yet to be identified [OQ-01](../OPEN_QUESTIONS.md); once identified, select a corresponding published coefficient as an initial estimate and assess its sensitivity or calibrate it against independent boiling data [OQ-04](../OPEN_QUESTIONS.md).

## 4.5 Combined subcooled heat flux

**Why not use Rohsenow alone?** Equation (4.5) describes *saturated nucleate pool boiling*. Here the wall may exceed local saturation while the surrounding pool water remains **subcooled** ($T_b<T_{\rm sat}$). Convection still transfers heat to the bulk, while bubbles near the wall may nucleate and condense without escaping the pool. The code therefore uses the empirical combination reported for a submerged PRHR exchanger by Liu et al. [R6], rather than applying (4.5) as the entire wall flux. In this project it is called the **Liu quadrature (PRHR)**; in the code and older notes it also appears as "PRHR quadrature", "PRHR combination" or "PRHR/Rohsenow subcooled boiling". "PRHR" only names where the formula was applied (the Passive Residual Heat Removal exchanger of AP600/AP1000-type plants, immersed in the IRWST): it is not a standard correlation name.

**Equation (4.6)**

```math
q''_{{\rm sat},NC}=h_o\max(T_{w,o}-T_{\rm sat},0),
```

**Equation (4.7) — External heat flux**

Below onset of nucleate boiling ($T_{w,o}<T_{\rm ONB}$), only natural convection applies:

```math
q''_o=q''_{\rm NC}.
```

At and above onset ($T_{w,o}\geq T_{\rm ONB}$), the Liu quadrature (PRHR) applies:

```math
q''_o=\sqrt{(q''_{\rm NC})^2+
(q''_{\rm NB}-q''_{{\rm sat},NC})^2}.
```

The subtraction $q''_{{\rm sat},NC}$ in (4.7) is **part of the published empirical Liu quadrature (PRHR)**: it adjusts the nucleate term before the two contributions are combined in quadrature. It is **not** an independently computed saturated-convection solution, because (4.6) retains the same $h_o$ evaluated using the actual subcooled film temperature. This is a phenomenological closure, not a mechanistic partition that has been verified specifically for HEATREM. The diagnostic additional heat flux is

**Equation (4.8)**

```math
q''_{\rm extra}=\max(q''_o-q''_{\rm NC},0).
```

> **Physical reading of Eq. (4.7) — interpretation by S. Fugazzotto (2026-12-14), not stated in Liu et al. [R6]; re-check the physical meaning against the original sources before using it in any publication.**
> The two convective terms differ only in the reference temperature: $q''_{\rm NC}=h_o(T_{w,o}-T_b)$ is convection to the real, subcooled bulk; $q''_{{\rm sat},NC}=h_o(T_{w,o}-T_{\rm sat})$ is the convection the same wall would have towards a *saturated* pool. Rohsenow (4.5) was fitted on saturated pool boiling, so it implicitly contains that saturated convective part. Read this way, $q''_{\rm NB}-q''_{{\rm sat},NC}$ is the "net" nucleate contribution (Rohsenow minus its saturated convection), while subcooling enters through $q''_{\rm NC}$, evaluated with the true wall-to-bulk difference. In other words, the formula replaces the saturated convective share contained in Rohsenow with the subcooled one. Check: for a saturated pool ($T_b=T_{\rm sat}$) $q''_{\rm NC}=q''_{{\rm sat},NC}$ and (4.7) reduces to the classical partial-boiling interpolation of the Bergles–Rohsenow type; in subcooled conditions $q''_{\rm NC}>q''_{{\rm sat},NC}$. The quadrature, instead of a plain sum, gives a smooth transition between convection and developed boiling.

The additional flux is **not** converted into a vapor mass-flow source. Switching at ONB is **abrupt**. Equations (4.3) and (4.5) do not impose the equality $q''_{\rm NB}=q''_{{\rm sat},NC}$ at the switching temperature; therefore (4.7) can have a finite jump. As a consequence, repeated switching near ONB is numerically possible, as reported in the original code investigation [S3]. The time-integration treatment of this switch is explained separately in [Section 7](07-numerical-methods.md).

## 4.6 Critical heat flux diagnostic

The **CHF reference ratio** is an indicator comparing the predicted maximum local tube-wall heat flux with the saturated-pool boiling value estimated by Zuber [R8]:

**Equation (4.9)**

```math
q''_{\rm CHF,Z}=0.131h_{fg}\sqrt{\rho_{v,s}}
[\sigma g(\rho_{l,s}-\rho_{v,s})]^{1/4},\qquad
\chi_{\rm CHF}=\frac{\max_j q''_{o,j}}{q''_{\rm CHF,Z}}.
```

**Physical meaning:** critical heat flux (CHF) denotes the limiting heat flux associated with a deterioration of wall cooling in boiling. The Zuber expression [R8] was developed for idealized saturated pool boiling. The **CHF reference ratio** $\chi_{\rm CHF}$ is therefore an *indicator*, not a direct prediction of the critical heat flux for the HEATREM coil. A value of 0.5 means that the predicted maximum wall flux is half the Zuber reference value; it **does not** demonstrate a 50% safety margin. If the ratio reaches or exceeds one, the code issues a warning but does not change the heat-transfer regime.

**Implementation:** correlations.py: natural_convection_flux, onb_threshold, bergles_rohsenow_superheat_K, rohsenow_saturated_heatflux, external_heat_transfer, zuber_saturated_chf_W_m2. See [bibliography](09-references.md).
