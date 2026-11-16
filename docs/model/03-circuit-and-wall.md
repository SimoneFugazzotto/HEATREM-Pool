# 3. Circuit, heater and wall equations

## Circuit conservation

Each cell of the closed circuit is described by its specific enthalpy. The mass flow is prescribed; periodic indexing connects the return outlet to the supply inlet.

$$
M_j\frac{dh_j}{dt}=\dot m(h_{j-1}-h_j)+\dot Q_{H,j}-\dot Q_{i,j}. \tag{3.1}
$$

Here $M_j$ is the fixed cell reference mass [kg], $h_j$ the specific enthalpy [J/kg], $\dot m$ the imposed mass flow [kg/s], $\dot Q_{H,j}$ heater power [W], and $\dot Q_{i,j}$ power transferred into the coil wall [W]. The latter is zero outside the coil.

## Inside convection: Gnielinski

Local fluid properties come from IAPWS. For each coil cell,

$$
Re_j=\frac{4\dot m}{\pi D_i\mu_j},\quad Pr_j=\frac{c_{p,j}\mu_j}{k_j},\quad h_{i,j}=\frac{Nu_j k_j}{D_i}. \tag{3.2}
$$

The turbulent formula includes the **Darcy friction factor** as a heat-transfer correlation parameter [R4]:

$$
f_D=(0.79\ln Re-1.64)^{-2},\qquad
Nu_t=\frac{(f_D/8)(Re-1000)Pr}{1+12.7\sqrt{f_D/8}(Pr^{2/3}-1)}. \tag{3.3}
$$

For $Re\le2300$, the code takes $Nu=3.66$ for a fully developed laminar circular tube under uniform wall temperature [R3]. For $2300<Re<4000$, the code interpolates [R4] between $3.66$ and the turbulent expression evaluated at $Re=4000$ using $\gamma=(Re-2300)/1700$. For $Re\ge4000$, $Nu=Nu_t(Re,Pr)$.

$$
\dot Q_{i,j}=h_{i,j}\pi D_i\Delta x_j(T_{c,j}-T_{w,i,j}). \tag{3.4}
$$

## Radial wall heat transfer

The inner and outer wall nodes have equal half-wall heat capacities $C_{w,i,j}=C_{w,o,j}=M_{w,j}c_{p,w}/2$. Radial heat conduction crosses the full cylindrical resistance $R_{w,j}$ defined in Section 2.

$$
\dot Q_{\mathrm{cond},j}=\frac{T_{w,i,j}-T_{w,o,j}}{R_{w,j}},\qquad
\dot Q_{o,j}=q''_{o,j}\pi D_o\Delta x_j. \tag{3.5}
$$

$$
C_{w,i,j}\frac{dT_{w,i,j}}{dt}=\dot Q_{i,j}-\dot Q_{\mathrm{cond},j},\qquad
C_{w,o,j}\frac{dT_{w,o,j}}{dt}=\dot Q_{\mathrm{cond},j}-\dot Q_{o,j}. \tag{3.6}
$$

The wall accumulates $\sum_j(\dot Q_{i,j}-\dot Q_{o,j})$. Radial wall-grid sensitivity to four or more nodes is a proposed test, not an established result. The external flux $q''_o$ is derived in Chapter 4.

Implementation: solver.py, simula/scambi/sorgenti; correlations.py, gnielinski_2013_nusselt.