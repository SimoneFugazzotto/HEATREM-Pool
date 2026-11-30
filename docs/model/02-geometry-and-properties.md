# 2. Geometry, finite volumes and thermophysical properties

## 2.1 From physical tube to control volumes

The modeled flow path is closed: **supply leg (mandata) → submerged coil → return leg → supply leg**. Its segment lengths are $L_m$, $L$ and $L_r$, divided into $N_m$, $N_s$ and $N_r$ control volumes. The respective lengths per cell are $L_m/N_m$, $L/N_s$ and $L_r/N_r$.

![Schematic of the HEATREM circuit, submerged coil, pool and free-surface exchanges](../figures/HEATREM_schema.svg)

*Figure 2.1. The equivalent heater supplies the closed circuit, which transfers heat to the pool through the submerged coil. Evaporation, convection and radiation act at the free surface.*

For cell $j$ with internal diameter $D_i$ and axial length $\Delta x_j$:

**Equation (2.1)**

```math
A_i=\frac{\pi D_i^2}{4},\quad V_{c,j}=A_i\Delta x_j,\quad
A_{w,i,j}=\pi D_i\Delta x_j,\quad A_{w,o,j}=\pi D_o\Delta x_j .
```

$A_i$ is the cross section; $V_{c,j}$ the fluid volume; $A_{w,i,j}$ and $A_{w,o,j}$ the inside and outside heat-transfer surfaces. The constant reference mass assigned to a circuit cell is

**Equation (2.2)**

```math
M_{c,j}=\rho_{\rm ref}V_{c,j},\qquad
\rho_{\rm ref}=\rho_{\rm IF97}(T_{\rm ref},p_c).
```

Actual temperature-dependent density remains available for transport-property evaluation; the approximation concerns **stored circuit mass**, which does not change.

### Equivalent heat source

A prescribed $\dot Q_H$ is distributed over a heated section $[0,L_H]$ at the beginning of the supply leg. If supply cell $j$ covers $[x_{j-1/2},x_{j+1/2}]$, the heated overlap and assigned cell power are

**Equation (2.3)**

```math
\ell_{H,j}=\max\{0,\min(x_{j+1/2},L_H)-x_{j-1/2}\},
\qquad
\dot Q_{H,j}=\dot Q_H\frac{\ell_{H,j}}{\sum_{k\in\mathrm{supply}}\ell_{H,k}} .
```

Thus $\sum_j\dot Q_{H,j}=\dot Q_H$. The heater is a fluid enthalpy source. It has no separate structural temperature or thermal inertia.

## 2.2 Tube metal

Each coil cell contains two thermal degrees of freedom, representing its inner and outer metal temperatures. The mass, node heat capacities and exact cylindrical radial resistance used by the model are

**Equation (2.4)**

```math
M_{w,j}=\rho_w\frac{\pi}{4}(D_o^2-D_i^2)\Delta x_j,\qquad
C_{w,i,j}=C_{w,o,j}=\frac{M_{w,j}c_{p,w}}{2},
```

**Equation (2.5)**

```math
R_{w,j}=\frac{\ln(D_o/D_i)}{2\pi k_w\Delta x_j}.
```

**Material identification still required.** The actual metal/alloy of the submerged tube has **not yet been determined**. Until it is identified, the program uses provisional wall properties ($\rho_w=7850\ \mathrm{kg/m^3}$, $c_{p,w}=500\ \mathrm{J/(kg\,K)}$, $k_w=16\ \mathrm{W/(m\,K)}$); these should **not** be presented as measured properties of a known tube material. Once the metal and grade are confirmed, the corresponding density, specific heat and thermal conductivity must be entered in `config.py`, and the thermal calculations repeated. This unresolved action is tracked as [OQ-01](../OPEN_QUESTIONS.md). **Analytical appraisal of wall resolution.** With the provisional inputs $D_o=60.3$ mm, $D_i=52.5$ mm, $k_w=16$ W/(m K), $\rho_w=7850$ kg/m³ and $c_{p,w}=500$ J/(kg K), the metal is $\delta=(D_o-D_i)/2=3.9$ mm thick, its thermal diffusivity is $\alpha_w=k_w/(\rho_wc_{p,w})\simeq4.08\times10^{-6}$ m²/s and its through-thickness diffusion scale is $t_d\sim\delta^2/\alpha_w\simeq3.7$ s. For slow variations over minutes/hours, a finer radial discretization is therefore **unlikely to have a major effect on integral pool temperature or cumulative evaporation**, because (2.5) already gives the correct steady cylindrical radial resistance for constant $k_w$. This does **not** prove equivalence during sudden heating or abrupt ONB switching, where a local refinement check could still be useful. No finer-mesh run has yet been completed; this check is part of [OQ-04](../OPEN_QUESTIONS.md).

## 2.3 Water pool, displaced volume and level

![Top and side views of the HEATREM pool and submerged coil, with a tube cross-section and reference dimensions](../figures/HEATREM_geometry.svg)

*Figure 2.2. Reference geometry of the pool, circuit and tube cross-section. The top view locates the supply, return and equivalent heater. The side view shows the initial water level and clearance below the tube. The schematic is not to scale.*

For pool plan area $A_p=b\,l$, initial level $H_0$ and immersed coil length $L$, the modeled tube displacement and initial water mass are

**Equation (2.6)**

```math
V_{\rm tube}=\frac{\pi D_o^2}{4}L,\qquad
M_{p,0}=\rho_{\rm IF97}(T_{p,0},p_a)\left(A_pH_0-V_{\rm tube}\right).
```

In the vertically stratified option, $N_b$ nodes occupy the clearance between floor and tube bottom $z_b$, one node occupies the full tube-diameter band from $z_b$ to $z_c=z_b+D_o$, and $N_u$ nodes occupy the region above it. The number of pool nodes is $N_p=N_b+1+N_u$.

The lower and tube-band volumes are fixed geometrically; their mass changes as density changes, with compensating transfers across the layer faces. The tube-band water volume is $A_pD_o-V_{\rm tube}$. The upper region has variable level and therefore variable volume. The total mass and geometry obey

**Equation (2.7)**

```math
M_p=\sum_i M_i,\qquad
A_p H(t)=V_{\rm tube}+\sum_i\frac{M_i(t)}{\rho_i(t)}.
```

The outer pressure supplied to the coil heat-transfer closure includes the hydrostatic head above the tube-containing band:

**Equation (2.8)**

```math
p_{\rm ext}=p_a+\frac{g}{A_p}\sum_{i>\mathrm{tube\ band}}M_i,\qquad g=9.80665\ \mathrm{m/s^2}.
```

The geometric tank height $H_{\rm tank}$ is used only to detect the modeled overflow limit; in the current equations it does not modify any heat-transfer coefficient.

## 2.4 Water-property functions

The Python package `iapws` evaluates liquid-water properties according to IAPWS-IF97 [R1]:

**Equation (2.9)**

```math
(h,\rho,c_p,\mu,k,\beta)=\mathcal P_{\rm IF97}(T,p),\qquad
T=\mathcal T_{\rm table}(h;p).
```

A liquid-water lookup table is generated at each imposed pressure. Values of $h$ and $c_p$ from the package are converted from kJ-based units to SI. Temperature, enthalpy and transport properties are linked by piecewise-linear interpolation. Because $c_p(T,p)$ is variable, the model does not obtain temperature by dividing an enthalpy by a constant $c_p$: instead it **inverts the tabulated function $h(T,p)$** to obtain $T(h,p)$.

The saturation conditions follow

**Equation (2.10)**

```math
T_{\rm sat}(p)=T_{\rm IF97}(p,x=0),\qquad
h_{fg}(p)=h_v(p,x=1)-h_l(p,x=0).
```

The surface tension expression [R2] is

**Equation (2.11)**

```math
\sigma=0.2358\,\tau^{1.256}(1-0.625\tau),\qquad
\tau=1-\frac{T_K}{647.096},
```

with $\sigma$ in N/m and absolute $T_K$ in kelvin. This is used in nucleate boiling and CHF diagnostics.

**Implementation:** `solver.simulate`, `pool.prepare_pool`, `pool.geometry`, `correlations.Table`, `correlations.liquid_water`, `correlations.saturation_state`. See [R1–R2](09-references.md).
