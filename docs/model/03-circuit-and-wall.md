# 3. Circuit, heater and wall equations

## Circuit conservation

Each cell of the closed circuit is described by its specific enthalpy. The mass flow is prescribed; periodic indexing connects the return outlet to the supply inlet.

**Equation (3.1)**

```math
M_j\frac{dh_j}{dt}=\dot m(h_{j-1}-h_j)+\dot Q_{H,j}-\dot Q_{i,j}.
```

Here $M_j$ is the fixed cell reference mass [kg], $h_j$ the specific enthalpy [J/kg], $\dot m$ the imposed mass flow [kg/s], $\dot Q_{H,j}$ heater power [W], and $\dot Q_{i,j}$ power transferred into the coil wall [W]. The latter is zero outside the coil.

## Inside convection: Gnielinski

Local fluid properties come from IAPWS. For each coil cell,

**Equation (3.2)**

```math
Re_j=\frac{4\dot m}{\pi D_i\mu_j},\quad Pr_j=\frac{c_{p,j}\mu_j}{k_j},\quad h_{i,j}=\frac{Nu_j k_j}{D_i}.
```

The turbulent formula includes the **Darcy friction factor** as a heat-transfer correlation parameter [R4]:

**Equation (3.3)**

```math
f_D=(0.79\ln Re-1.64)^{-2},\qquad
Nu_t=\frac{(f_D/8)(Re-1000)Pr}{1+12.7\sqrt{f_D/8}(Pr^{2/3}-1)}.
```

For fully developed laminar flow with a constant-temperature wall, the model adopts $\mathrm{Nu}_{l}=3.66$ [R3]. In the laminar–turbulent transition interval, it uses the **linear interpolation of Gnielinski (2013)** [R4], with $\gamma=(\mathrm{Re}-2300)/1700$:

**Equation (3.4) — Laminar, transitional and turbulent regimes**

For $\mathrm{Re}\leq2300$ (laminar):

```math
\mathrm{Nu}=3.66.
```

For $2300<\mathrm{Re}<4000$ (transition):

```math
\mathrm{Nu}=(1-\gamma)\,3.66+
\gamma\,\mathrm{Nu}_{t}(4000,\mathrm{Pr}).
```

For $\mathrm{Re}\geq4000$ (turbulent):

```math
\mathrm{Nu}=\mathrm{Nu}_{t}(\mathrm{Re},\mathrm{Pr}).
```

The laminar value neglects thermal entrance effects; the interpolation uses a simplified laminar endpoint rather than the full developing-flow expression discussed by Gnielinski. The implemented heat rate leaving the liquid and entering the metal is

**Equation (3.5)**

```math
\dot Q_{i,j}=h_{i,j}\pi D_i\Delta x_j(T_{c,j}-T_{w,i,j}).
```

## Radial wall heat transfer

The inner and outer wall nodes have equal half-wall heat capacities $C_{w,i,j}=C_{w,o,j}=M_{w,j}c_{p,w}/2$. Radial heat conduction crosses the full cylindrical resistance $R_{w,j}$ defined in Section 2.

**Equation (3.6)**

```math
\dot Q_{\mathrm{cond},j}=\frac{T_{w,i,j}-T_{w,o,j}}{R_{w,j}},\qquad
\dot Q_{o,j}=q''_{o,j}\pi D_o\Delta x_j.
```

**Equation (3.7)**

```math
C_{w,i,j}\frac{dT_{w,i,j}}{dt}=\dot Q_{i,j}-\dot Q_{\mathrm{cond},j},\qquad
C_{w,o,j}\frac{dT_{w,o,j}}{dt}=\dot Q_{\mathrm{cond},j}-\dot Q_{o,j}.
```

The wall accumulates $\sum_j(\dot Q_{i,j}-\dot Q_{o,j})$. Radial wall-grid sensitivity to four or more nodes is a proposed test, not an established result. The external flux $q''_o$ is derived in Chapter 4.

Implementation: solver.py, simulate/heat_transfer/sources; correlations.py, gnielinski_2013_nusselt.