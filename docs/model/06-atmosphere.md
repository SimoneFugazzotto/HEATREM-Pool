# 6. Evaporation and heat transfer at the free surface

## 6.1 Physical boundary

At the open water–air interface, water can evaporate, transfer sensible heat to the air and exchange thermal radiation with its surroundings. The model therefore needs (i) the vapor concentration difference that drives evaporation and (ii) the properties of the moist air used for sensible convection. The ambient pressure $p_a$, temperature $T_a$, relative humidity $\varphi$, wind speed $u$ and effective radiative temperature $T_r$ are prescribed, not dynamically solved. The exposed surface has area $A_p$.

The **water-surface temperature $T_s$** is required by the evaporation correlation. HEATREM approximates it as the **bulk temperature of the uppermost pool volume** (or the sole pool temperature in the uniform model). This is a modeling assumption: the liquid-side interfacial temperature is not an additional unknown.

For temperatures in absolute kelvin, the vapor partial pressures are $p_{v,s}=p_{\rm sat}(T_s)$ and $p_{v,a}=\varphi p_{\rm sat}(T_a)$. Weather relative humidity $\varphi$ is relative to liquid water also below 0 °C [R29], so $p_{\rm sat}(T_a)$ is IAPWS-97 for $T_a\ge0.01$ °C and, for $-45\le T_a<0.01$ °C, the WMO over-water formula $611.2\exp[17.62\,t/(243.12+t)]$ Pa for supercooled water [R29], scaled by 1.00002 to match IAPWS-97 at 0.01 °C. For the Torino TMY this was checked against the dew-point column: over water reproduces $\varphi$ with a mean deviation of 0.0014, over ice 0.018. The pool surface is liquid, so $p_{v,s}$ is always over water. Define the humidity ratio and the dry-air component density:

**Equation (6.1)**

```math
\omega=\frac{0.621945p_v}{p_a-p_v},\qquad
\rho_d=\frac{p_a-p_v}{R_dT},\quad R_d=287.05\ {\rm J/(kg\,K)}.
```

The **total** moist-gas density used for atmospheric buoyancy is

**Equation (6.2)**

```math
\rho_m=\frac{p_a-p_v}{R_dT}+\frac{p_v}{R_vT},\qquad
R_v=461.526\ {\rm J/(kg\,K)}.
```

## 6.2 Free-surface evaporation correlations

Set `evaporation_model` in `config.py`. The reference configuration uses
`shah`; `sr-q` (Shah–Rohwer with a quiet-air branch) is kept as a selectable
variant. Older configuration objects that omit this setting also use `shah`.

A saturated layer of moist air forms immediately above an evaporating surface; natural buoyancy or imposed air motion removes vapor and allows continued evaporation. Shah's empirical expressions for these two mechanisms are reported in **ASHRAE Handbook—Fundamentals (2025), Chapter 6, Eqs. (35)–(36)** [R10]. Here the coefficients are written in the **hour-based** units implemented by HEATREM, so each of the following evaporation fluxes is in $\mathrm{kg/(m^2\,h)}$:

**Equation (6.3)**

```math
e_{\rm nat}=35\rho_{d,s}\left[\max(\rho_{d,a}-\rho_{d,s},0)\right]^{1/3}
\max(\omega_s-\omega_a,0),
```

**Equation (6.4)**

```math
e_{\rm forced}=5\times10^{-5}\max(p_{v,s}-p_{v,a},0)
\left[\frac{\max(u,0.12)}{0.12}\right]^{0.8}.
```

The selector supplies the surface mass flux $e$ in kg/(m² h). Here $\Delta p=\max(p_{v,s}-p_{v,a},0)$ in Pa.

| Option | Flux law | Source |
|---|---|---|
| `shah` (default) | Larger of the Shah natural and forced terms, (6.3)–(6.4). | [R10] |
| `rohwer` | $e_R=(1.37511\times10^{-4}+8.24938\times10^{-5}u)\Delta p$. | [R25], Eq. (6), converted to SI |
| `sr` | Larger of Shah natural (6.3) and Rohwer. | HEATREM combination |
| `sr-q` | Shah at exactly $u=0$; SR at $u>0$. | HEATREM combination |
| `ryan-harleman` | Sum of the free and wind coefficients below. | [R26], [R27] |
| `adams` | Free and wind coefficients combined in quadrature. | [R27] |

Both laws give the latent heat flux in W/m² as a coefficient times
$\Delta p/100$ (mbar):

- Ryan–Harleman: $2.7f_T[\max(T_{v,s}-T_{v,a},0)]^{1/3}+3.2u_2$.
- Adams: $\sqrt{(2.7f_T[\max(T_{v,s}-T_{v,a},0)]^{1/3})^2+(5.1A^{-0.05}u_2)^2}$, with the area $A$ in ha (Harbeck term, [R27] Eq. 24 and 29).

Here $T_v=T/(1-0.378p_v/p_a)$, with $T$ in kelvin. $u_2$ is the wind at 2 m,
obtained from `u_m_s` (wind at 0.3 m) with Shah's 1/7 power profile ([R28], Eq. 8).
$f_T$ is the reduction of the free term at high temperature in [R27]
(Eq. 7–10 and p. 428). It is the ratio of Adams' $\tilde C$ at the surface
temperature to its value at 25 °C, clipped to 0–1, and equals 1 when the water
is not warmer than the air. $\tilde C$ uses Adams' skin cooling (0.8 K at
37.5 °C, 1.8 K at 67 °C, linear) and Sutherland air viscosity. Recover $e$ by
multiplying by 3600 and dividing by $h_{fg}=(597.2-0.571T_s)\cdot4186.8$ J/kg
([R27] Eq. 4, $T_s$ in °C). The constants match the evaporation-campaign
workbook (`Data/HEATREM_Evaporazione_Campagne.xlsx`), and
`verifica/atmospheric_exchange.py` checks the two codes against each other.

SR and SR-q are HEATREM combinations, not published correlations. SR replaces
Shah's wind term with Rohwer's linear wind law. Rohwer's zero-wind intercept
represents outdoor calm rather than still air, so SR-q uses the full Shah law
when the imposed wind is exactly zero. The switch at $u=0$ is discrete. Both
options are retained only for comparison with the default `shah`.

**Comparison with measured evaporation.** A comparison of these options with
published evaporation measurements is in progress. Its datasets, scripts and
results are not yet in this repository, so no accuracy figures are reported
here (see [OQ-11](../OPEN_QUESTIONS.md)).

Every option supplies the same mass and energy balance:

**Equation (6.5)**

```math
\dot m_{\rm ev}=\frac{A_p}{3600}e,\qquad
\dot Q_v=\dot m_{\rm ev}h_v(T_s).
```

$\dot m_{\rm ev}$ is the mass lost by the pool [kg/s]; $\dot Q_v$ is the corresponding vapor **enthalpy** leaving the pool [W]. In (6.4), the imposed wind $u=0$ means *no imposed wind*; the empirical $\max(u,0.12)$ applies the Shah formula's minimum velocity **internally**. Water evaporation from the free surface is the only pool-mass sink in the present model; bubbles generated by subcooled boiling at the immersed tube are not counted as a second mass sink.

**Applicability:** HEATREM uses the Shah envelope in ASHRAE Table 3 for Shah and as a conservative guard for the Shah-based hybrids SR and SR-q. Rohwer, Ryan–Harleman and Adams have no law-specific empirical range checks in the solver. Physical limits apply to all options. Net condensation ($p_{v,s}<p_{v,a}$) is not modeled: every law returns zero mass and latent flux, and the onset is a validity check governed by `correlation_validity` (stop, or warn and continue). See [Section 8](08-operation-and-verification.md#empirical-validity-and-model-limits).

**Which temperature enters Shah?** Shah (2023) states that the water temperature used throughout his method is the **bulk water temperature** [R28, p. 75]. HEATREM uses the bulk temperature of the uppermost water volume as $T_s$. In the uniform model this equals the pool bulk temperature. In the stratified model the two can differ when colder water remains below the coil: in the stored eight-hour stratified case with $L=8$ m, the final top-volume temperature is 78.28 °C and the mass-averaged pool temperature is 75.36 °C (`presentation/data/cases/thermal_stratified_L8/csv/transient_L8m.csv`, columns `T_s_C` and `T_p_C`). Which of the two better represents Shah's bulk temperature in a stratified pool is an open modeling choice ([OQ-05](../OPEN_QUESTIONS.md)). The model does **not** introduce a second, explicitly solved temperature on the liquid side of the surface. The temperature $T_f$ in Section 6.3 describes the **air/vapor-side gas film for sensible convection**, not a cooler liquid-film temperature. These two uses of “film” must be distinguished.

**Possible liquid-side refinement (not implemented).** An explicit cooler liquid interfacial temperature could initially reduce vapor pressure and evaporation. The resulting reduction of evaporative cooling would tend to raise the pool temperature and partially offset the original reduction in evaporation. This is a plausible **negative feedback**, not a proof that results must be identical. The size of this effect has not been computed; an explicit liquid-film model is planned as a selectable option ([OQ-05](../OPEN_QUESTIONS.md)).

## 6.3 Moist-gas film properties

For **sensible convection** across the pool surface, the model requires moist-air density $\rho_f$, viscosity $\mu_f$, conductivity $k_f$ and heat capacity $c_{p,f}$, which in turn determine Reynolds, Prandtl and Rayleigh numbers. Rather than solving the surrounding air field, it evaluates these properties at the approximate **gas-film state** $T_f=(T_s+T_a)/2$ and $p_{v,f}=(p_{v,s}+p_{v,a})/2$. The film domain is $-45\le T_f\le200$ °C; below 0.01 °C the dilute-vapor properties are an IAPWS-95 extrapolation [R21], used only in the gas mixture. Reaching $T_f<0.01$ °C is a validity check governed by `correlation_validity` (stop, or warn and continue).

The film is treated as a mixture of **dry air** ($d$) and **water vapor** ($v$). Let $x_\ell$ be the **mole fraction**, $W_\ell$ the **molar mass** [kg/mol] and $Y_\ell$ the **mass fraction** of species $\ell\in\{d,v\}$. Since each species contributes its mass-weighted sensible heat capacity,

**Equation (6.6)**

```math
x_v=p_{v,f}/p_a,\quad x_d=1-x_v,\quad
Y_\ell=\frac{x_\ell W_\ell}{\sum_kx_kW_k},\quad
c_{p,f}=\sum_\ell Y_\ell c_{p,\ell}.
```

**Pure-component properties.** Dry-air viscosity, conductivity and heat capacity are taken from the air model in the `iapws` package, including the Lemmon–Jacobsen air transport-property formulation [R11]. Water-vapor properties are evaluated through **IAPWS-95** [R21] at a deliberately tiny *pure-vapor reference density* of $10^{-6}\,\mathrm{kg/m^3}$. The intention is to obtain dilute-gas/near-ideal transport and heat-capacity properties of pure vapor before mixing with dry air; **the real vapor partial pressure in the atmosphere is not assumed to correspond to that tiny density**. The actual film composition is evaluated separately from $p_{v,f}/p_a$. **Why not evaluate pure vapor at $p_{v,f}$?** At the averaged gas-film temperature, the averaged vapor partial pressure may exceed the saturation pressure of pure water; an equilibrium IAPWS-95 query at $(T_f,p_{v,f})$ may then select a liquid state rather than vapor. Using a very low reference density instead supplies dilute-gas vapor properties for the mixture rule, while $p_{v,f}$ still determines the actual vapor mole fraction.

**Mixture rules.** The program then combines the two pure-component contributions. For **viscosity**, it uses Wilke's gas-mixture formula [R12]. Define the dimensionless interaction factor $\Phi_{\ell k}$, which weights the influence of species $k$ on species $\ell$:

**Equation (6.7)**

```math
\Phi_{\ell k}=
\frac{\left[1+\sqrt{\mu_\ell/\mu_k}(W_k/W_\ell)^{1/4}\right]^2}
{\sqrt{8(1+W_\ell/W_k)}}.
```

For each species $\ell$, $\mu_\ell$ [Pa s] is its pure-component dynamic viscosity and $k_\ell$ [W/(m K)] its pure-component thermal conductivity, both at the gas-film temperature. The mixture rules are

**Equation (6.8)**

```math
\mu_f=\sum_\ell\frac{x_\ell\mu_\ell}{\sum_kx_k\Phi_{\ell k}},
\qquad
k_f=\sum_\ell\frac{x_\ell k_\ell}{\sum_kx_k\Phi_{\ell k}}.
```

The **first equation is Wilke's viscosity rule** [R12]. The **second is a Wassiljewa–Mason–Saxena-type thermal-conductivity rule** [R13], approximated here with the **same viscosity-based $\Phi_{\ell k}$** as in the first. This is an explicit computational choice, consistent with the widely used simplified form of the Mason–Saxena approximation [R13, R22]. These properties are passed to the sensible-convection correlations in Section 6.4; HEATREM does not solve spatial diffusion of vapor species or condensation into fog.

## 6.4 Natural and forced sensible convection

Let the pool plan perimeter be $P_p=2(b+l)$, the natural-convection characteristic length $L_n=A_p/P_p$, and the wind-flow length $L_f$ be an independently configured characteristic length. Set

**Equation (6.9)**

```math
\nu_f=\frac{\mu_f}{\rho_f},\quad
\alpha_f=\frac{k_f}{\rho_fc_{p,f}},\quad Pr_f=\frac{\nu_f}{\alpha_f},\quad
Ra_n=\frac{gL_n^3|\rho_a-\rho_s|}{\rho_f\nu_f\alpha_f}.
```

$\rho_s$ and $\rho_a$ are the total moist-gas densities at surface and ambient states; $\rho_f$ is that of the film. The density difference includes thermal and composition effects on buoyancy. For a horizontal surface, the coded natural-convection correlations [R14] are

**Equation (6.10) — Natural-convection branches**

For unstable buoyancy, $\rho_s<\rho_a$, and $Ra_n<10^7$:

```math
Nu_n=0.54Ra_n^{1/4}.
```

For unstable buoyancy, $\rho_s<\rho_a$, and $Ra_n\geq10^7$:

```math
Nu_n=0.15Ra_n^{1/3}.
```

For stable buoyancy, $\rho_s\geq\rho_a$:

```math
Nu_n=0.27Ra_n^{1/4}.
```

For all three branches, $h_n$ is calculated as:

```math
h_n=\frac{k_fNu_n}{L_n}.
```

The reference applicability intervals for the three natural-convection branches are, respectively, $10^4\leq Ra_n<10^7$, $10^7\leq Ra_n\leq10^{11}$ and $10^5\leq Ra_n\leq10^{10}$. With `correlation_validity = 'warn'`, an out-of-range value produces a warning and the model extrapolates the correlation at the computed Rayleigh number. With `'stop'`, the range boundary ends integration.

For forced flow over an isothermal plate [R14]:

**Equation (6.11) — Forced convection**

The Reynolds number is

```math
Re_f=\frac{uL_f}{\nu_f}.
```

For $Re_f\leq5\times10^5$:

```math
Nu_f=0.664Re_f^{1/2}Pr_f^{1/3}.
```

For $Re_f>5\times10^5$:

```math
Nu_f=(0.037Re_f^{4/5}-871)Pr_f^{1/3}.
```

The corresponding forced-convection coefficient is

```math
h_f=\frac{k_fNu_f}{L_f}.
```

The two alternative combinations implemented for sensible convection are

**Equation (6.12) — Mixed-convection options**

For the **combined** model (`combined` in `config.py`):

```math
h_0=(h_n^{3.5}+h_f^{3.5})^{1/3.5}.
```

For the **maximum** model (`maximum` in `config.py`):

```math
h_0=\max(h_n,h_f).
```

For the combined option, the exponent **3.5** is taken from the mixed-convection combination used in **ASTM C680** [R15]. **In HEATREM**, $h_n$ is calculated with $L_n=A_p/P_p$, whereas $h_f$ uses the wind-flow length $L_f$ (nominally the 4 m long side of the pool). The two coefficients, even though obtained from different characteristic lengths, are combined using that same exponent. The alternative *maximum* option selects the larger HTC directly. These are two available engineering modeling options for the free surface.

## 6.5 Evaporation-corrected sensible heat and radiation

Evaporating vapor moves away from the liquid surface and modifies the air-side temperature profile. The **Ackermann correction** [R16] accounts for this effect on sensible convection. First define the evaporation **mass flux** $j_{\rm ev}$ [kg/(m² s)] and the dimensionless **blowing parameter** $\phi$:

**Equation (6.13a) — Mass flux and blowing parameter**

```math
j_{\rm ev}=\frac{\dot m_{\rm ev}}{A_p},
\qquad \phi=\frac{j_{\rm ev}c_{p,v,f}}{h_0}.
```

Here $\dot m_{\rm ev}$ [kg/s] is the evaporation mass rate from (6.5), $A_p$ [m²] is the exposed area, $c_{p,v,f}$ [J/(kg K)] is the pure vapor heat capacity at the **gas-film temperature**, and $h_0$ [W/(m² K)] is the air-side HTC **before** evaporation correction, from (6.12).

**Equation (6.13b) — Ackermann factor**

```math
F_A=\frac{\phi}{\exp(\phi)-1},\qquad F_A(0)=1.
```

$F_A$ is dimensionless. For evaporation $\phi\geq0$, it reduces the sensible HTC; $F_A\to1$ as evaporation vanishes. The implementation uses a numerically stable limiting expression when $\phi$ approaches zero.

**Equation (6.13c) — Corrected sensible heat flux**

```math
h_{\rm eff}=h_0F_A,
\qquad \dot Q_{\rm conv}=A_ph_{\rm eff}(T_s-T_a).
```

$h_{\rm eff}$ [W/(m² K)] is the corrected HTC, and $\dot Q_{\rm conv}$ [W] is the signed sensible convective power **leaving** the pool. Its sign reverses if ambient air is warmer than the water surface.

The net radiative heat loss to an equivalent isothermal radiative surrounding [R17] is

**Equation (6.14)**

```math
\dot Q_{\rm rad}=\epsilon\sigma_{\rm SB}A_p(T_{s,K}^4-T_{r,K}^4),
\quad \sigma_{\rm SB}=5.670374419\times10^{-8}\ {\rm W/(m^2K^4)}.
```

Both sensible and radiative powers are signed positive **out of the pool**; they can become negative when the surroundings heat the water.

**Implementation:** correlations.py, evaporation, moist_air_properties, atmospheric_heat_transfer, combine_convection, F_A. Bibliography: [R10–R17, R25–R28](09-references.md).

## 6.6 Absorbed shortwave radiation

Set **solar_irradiance_W_m2** to the global horizontal shortwave irradiance incident on the free surface after any external shading. This scalar remains constant during a run. Use the average irradiance over the prescribed window when reducing hourly data to a steady condition. For a stratified pool, `simulate()` also accepts an hourly irradiance profile, as used in the [solar benchmark](../../verifica/SOLAR_BENCHMARK.md). The water albedo **solar_albedo** applies to shortwave radiation alone. Atmospheric longwave exchange uses Equation (6.14).

The downward power at depth $d=H-z$ follows Beer–Lambert attenuation in nine spectral bands. The coefficients and weights come from the Paulson–Simpson approximation as tabulated by Yang et al. (2017, Table 1). Spectral attenuation accounts for rapid near-infrared absorption near the surface and deeper penetration at shorter wavelengths. A vertically resolved model is useful here because the pool is only 0.30 m deep and the grid follows the moving surface.

**Equation (6.15)**

~~~math
P(d)=A_pG(1-\alpha)\sum_{b=1}^9w_b e^{-\mu_b d},
\qquad \sum_{b=1}^9w_b=1.
~~~

$G$ is in W/m², $\alpha$ is the effective albedo, and $\mu_b$ is in m⁻¹. Absorbed power in a layer is the difference between the downward powers at its upper and lower faces. The sum over layers telescopes to $P(0)-P(H)$ and applies equally to the uniform pool as a single volume. The model uses a vertical column of water over the free-surface area and neglects direct interception by the coil and side walls.

The floor receives $P(H)$. The configurable **solar_floor_heat_fraction** adds that fraction of $P(H)$ to the lowest water layer as immediate heat. This is an effective thermal boundary condition without a floor temperature state, delayed heat exchange or an upward reflected beam. The default of zero treats all floor-reaching power as outside the modeled water balance. A value of one gives the limit where all of it heats the water immediately. Incident power equals surface reflection plus net heat into the water plus unrecovered floor power.

The spectral fit is a published approximation from water optics, and the broadband albedo of 0.06 is a provisional reference for water. Surface reflectance depends on sun angle and sky conditions. Water clarity and the floor's optical and thermal properties require HEATREM measurements for calibration. An overall pool absorptance, as used by Nouanegue et al., combines water and boundary effects and should not be applied on top of this partition.

### Constant effective absorptance

All constant-absorptance models add the same total power $Q_{\rm solar}=\eta A_pG$ to the pool. The `volumetric` model assigns $Q_i=Q_{\rm solar} V_i/\sum_j V_j$, using the instantaneous liquid volume $V_i$ with the coil volume excluded. The `surface` model places all the heat in the uppermost water volume. The `hybrid` model places half in the uppermost volume and distributes the other half by liquid volume. The `bottom` model places all the heat in the lowest water volume as a limiting case. [Conservative mixing](05-pool.md#53-stability-and-instantaneous-conservative-mixing) can subsequently redistribute heat if the profile becomes unstable. In a uniform pool all four models heat the single water volume.

The provisional value of `solar_absorptance` is **0.60**. It is the midpoint rounded to one decimal place between **0.42**, the estimated direct absorption in 0.30 m of water below, and **0.85**, a value used in models of uncovered pools with light-coloured walls and floor. These are comparison cases. The effective coefficient for HEATREM still requires a measurement or characterization of the actual floor. [Buscemi et al. (2024), § 2.1.1](https://doi.org/10.1016/j.enconman.2024.118152)

The effective fraction $\eta$ applies to incident power. Albedo accounts for the reflected part in the diagnostics. In the fixed-absorptance models the floor column reports the unallocated remainder $(1-\alpha-\eta)A_pG$. Use zero separate floor heat return with these models.

For a 0.30 m reference depth, albedo 0.06 and zero return from the floor, the nine-band equation gives $\eta=(1-\alpha)\sum_b w_b(1-e^{-\mu_b H_0})=0.422610955689$. An independent calculation from the ASTM G173 global reference spectrum and Segelstein's liquid-water optical data gives 0.421 under the same depth and albedo assumptions. A constant-absorptance run holds its coefficient fixed as the level changes. Select `solar_model = 'spectral'` or set `solar_absorptance = None` to use the nine-band reference. [ASTM G173 spectrum](https://www.nlr.gov/grid/solar-resource/spectra-am1.5) · [Segelstein optical data](https://omlc.org/spectra/water/abs/segelstein81.html)

**Implementation** in [pool.py](../../pool.py) and [solver.py](../../solver.py). See [Paulson and Simpson (1981)](https://doi.org/10.1029/JC086iC11p11044), [Yang et al. (2017), Table 1](https://publications.imp.fu-berlin.de/1930/1/lno10378.pdf), [Payne (1972)](https://doi.org/10.1175/1520-0469%281972%29029%3C0959%3AAOTSS%3E2.0.CO%3B2), [CE-QUAL-W2, Eq. 4-27](https://ce-qual-w2-erdc.github.io/cequalw2-docs/part2/04_temperature_and_water_quality_modeling/), [Subin et al. (2012)](https://doi.org/10.1029/2011MS000072), [Nouanegue et al. (2011)](https://publications.ibpsa.org/proceedings/bs/2011/papers/bs2011_1769.pdf) and [Lovell et al. (2019)](https://doi.org/10.1016/j.buildenv.2019.106167).
