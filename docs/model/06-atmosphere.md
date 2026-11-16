# 6. Evaporation and heat transfer at the free surface

## 6.1 Physical boundary

The pool free surface loses liquid through evaporation, sensible heat through natural and wind-driven convection, and thermal radiation. The atmosphere is represented by prescribed pressure $p_a$, temperature $T_a$, relative humidity $\varphi$, wind speed $u$ and effective radiative temperature $T_r$. The exposed surface area is $A_p$. The **surface temperature $T_s$ is the uppermost pool-layer temperature**; no independent water-side temperature boundary layer is solved.

For temperatures in absolute kelvin, the vapor partial pressures are $p_{v,s}=p_{\rm sat}(T_s)$ and $p_{v,a}=\varphi p_{\rm sat}(T_a)$. Define the humidity ratio and the dry-air component density:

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

## 6.2 Shah free-surface evaporation

The Shah empirical relations, reported in ASHRAE Fundamentals, Chapter 6 [R10], estimate surface evaporation rates in $\mathrm{kg/(m^2\,h)}$:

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

The model adopts the greater flux, rather than their sum:

**Equation (6.5)**

```math
\dot m_{\rm ev}=\frac{A_p}{3600}\max(e_{\rm nat},e_{\rm forced}),\qquad
\dot Q_v=\dot m_{\rm ev}h_v(T_s).
```

$\dot m_{\rm ev}$ is the total evaporation rate [kg/s], and $\dot Q_v$ is outgoing *vapor enthalpy power* [W]. The lower wind term in (6.4) is intrinsic to the coded empirical expression; an input of $u=0$ remains a zero imposed wind speed. The temperature range $7.1^\circ$C to $94.2^\circ$C is a hard event limit in the present code. Liquid-side ONB flux is not itself an evaporation mass source.

Shah uses the pool's chosen surface-layer temperature $T_s$ directly. The **gas-film** temperature used below to evaluate convective properties is not an additional water-film state. An earlier separate liquid-interfacial-film sensitivity calculation reported by the reviewer should only be incorporated quantitatively after its input files, equations and output data have been independently located and checked.

## 6.3 Moist-gas film properties

For convective transport through air, the film state is prescribed by $T_f=(T_s+T_a)/2$ and $p_{v,f}=(p_{v,s}+p_{v,a})/2$. Let gas species $\ell$ be dry air or water vapor, with mole fraction $x_\ell$ and molecular weight $W_\ell$. The mass fraction and mixture heat capacity are

**Equation (6.6)**

```math
x_v=p_{v,f}/p_a,\quad x_d=1-x_v,\quad
Y_\ell=\frac{x_\ell W_\ell}{\sum_kx_kW_k},\quad
c_{p,f}=\sum_\ell Y_\ell c_{p,\ell}.
```

Pure dry-air transport properties come from the Air formulation in the iapws package [R11]; vapor transport properties are approximated using IAPWS-95 at very low vapor density (the dilute-gas limit). This is a closure for calculating gas properties, not an assumption that the actual atmosphere has such low vapor pressure.

The coded interaction factor is of Wilke type [R12]:

**Equation (6.7)**

```math
\Phi_{\ell k}=
\frac{\left[1+\sqrt{\mu_\ell/\mu_k}(W_k/W_\ell)^{1/4}\right]^2}
{\sqrt{8(1+W_\ell/W_k)}}.
```

Viscosity and thermal conductivity are evaluated as

**Equation (6.8)**

```math
\mu_f=\sum_\ell\frac{x_\ell\mu_\ell}{\sum_kx_k\Phi_{\ell k}},
\qquad
k_f=\sum_\ell\frac{x_\ell k_\ell}{\sum_kx_k\Phi_{\ell k}}.
```

The conductivity expression applies a Wassiljewa–Mason–Saxena-type mixture rule with the same interaction factor [R13]. Thus $\mu_f$ [Pa s] and $k_f$ [W/(m K)] are approximations used in the convective film; species mass transfer and fog formation are not separately solved.

## 6.4 Natural and forced sensible convection

Let the pool plan perimeter be $P_p=2(b+l)$, the natural-convection characteristic length $L_n=A_p/P_p$, and the wind-flow length $L_f$ be an independently configured characteristic length. Set

**Equation (6.9)**

```math
\nu_f=\frac{\mu_f}{\rho_f},\quad
\alpha_f=\frac{k_f}{\rho_fc_{p,f}},\quad Pr_f=\frac{\nu_f}{\alpha_f},\quad
Ra_n=\frac{gL_n^3|\rho_a-\rho_s|}{\rho_f\nu_f\alpha_f}.
```

$\rho_s$ and $\rho_a$ are the total moist-gas densities at surface and ambient states; $\rho_f$ is that of the film. The density difference includes thermal and composition effects on buoyancy. For a horizontal surface, the coded natural-convection correlations [R14] are

**Equation (6.10)**

```math
Nu_n=\begin{cases}
0.54Ra_n^{1/4},&\rho_s<\rho_a,\ Ra_n<10^7,\\
0.15Ra_n^{1/3},&\rho_s<\rho_a,\ Ra_n\ge10^7,\\
0.27Ra_n^{1/4},&\rho_s\ge\rho_a,
\end{cases}
\qquad h_n=\frac{k_fNu_n}{L_n}.
```

The reference Rayleigh ranges for the three branches are respectively $10^4\!-\!10^7$, $10^7\!-\!10^{11}$ and $10^5\!-\!10^{10}$. Outside these ranges the current code emits a warning, while still computing the extrapolated result.

For forced flow over an isothermal plate [R14]:

**Equation (6.11)**

```math
Re_f=\frac{uL_f}{\nu_f},\quad
Nu_f=\begin{cases}
0.664Re_f^{1/2}Pr_f^{1/3},&Re_f\le5\times10^5,\\
(0.037Re_f^{4/5}-871)Pr_f^{1/3},&Re_f>5\times10^5,
\end{cases}
\quad h_f=\frac{k_fNu_f}{L_f}.
```

The two alternative combinations implemented for sensible convection are

**Equation (6.12)**

```math
h_0=\begin{cases}
(h_n^{3.5}+h_f^{3.5})^{1/3.5},&\text{combined},\\
\max(h_n,h_f),&\text{maximum}.
\end{cases}
```

The exponent $3.5$ follows an ASTM C680 mixed-convection combination used here with independently defined $L_n$ and $L_f$ [R15]. This choice is documented as a model assumption.

## 6.5 Evaporation-corrected sensible heat and radiation

Define vapor mass flux $j_{\rm ev}=\dot m_{\rm ev}/A_p$ [kg/(m² s)]. The film-blowing parameter and Ackermann correction [R16] are

**Equation (6.13)**

```math
\phi=\frac{j_{\rm ev}c_{p,v,f}}{h_0},\quad
F_A=\frac{\phi}{e^\phi-1},\quad F_A(0)=1,\quad
h_{\rm eff}=h_0F_A,\quad
\dot Q_{\rm conv}=A_ph_{\rm eff}(T_s-T_a).
```

$\phi$ and $F_A$ are dimensionless; $c_{p,v,f}$ is vapor heat capacity at the gas-film temperature. A stable numerical form evaluates $F_A$ near zero.

The net radiative heat loss to an equivalent isothermal radiative surrounding [R17] is

**Equation (6.14)**

```math
\dot Q_{\rm rad}=\epsilon\sigma_{\rm SB}A_p(T_{s,K}^4-T_{r,K}^4),
\quad \sigma_{\rm SB}=5.670374419\times10^{-8}\ {\rm W/(m^2K^4)}.
```

Both sensible and radiative powers are signed positive **out of the pool**; they can become negative when the surroundings heat the water.

**Implementation:** correlations.py, evaporazione, proprieta_aria_umida, scambi_atmosfera, combina_convezione, fattore_ackermann. Bibliography: [R10–R17](09-references.md).
