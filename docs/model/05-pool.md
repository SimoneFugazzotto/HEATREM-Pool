# 5. Pool water inventory, stratification and conservative mixing

## 5.1 Single-temperature reference model

An open pool loses water through evaporation and exchanges heat with the immersed coil, ambient air and radiative surroundings. The uniform-pool option stores a single specific enthalpy $h_p$ and total liquid mass $M_p$:

**Equation (5.1)**

```math
\frac{dM_p}{dt}=\dot m_{\rm rain}-\dot m_{\rm ev},\qquad
\frac{d(M_ph_p)}{dt}=\dot Q_p+\dot Q_{\rm solar}-\dot Q_{\rm conv}-\dot Q_{\rm rad}
+\dot m_{\rm rain}h_{\rm rain}-\dot m_{\rm ev}h_v.
```

Here $\dot Q_p=\sum_j \dot Q_{o,j}$, and $h_v$ is the specific enthalpy of saturated vapor at surface temperature. The collected rainfall brings liquid enthalpy $h_{\rm rain}$ at its prescribed temperature. Expanding the second derivative gives the implemented evolution equation.

**Equation (5.2)**

```math
M_p\frac{dh_p}{dt}=\dot Q_p+\dot Q_{\rm solar}-\dot Q_{\rm conv}-\dot Q_{\rm rad}
+\dot m_{\rm rain}(h_{\rm rain}-h_p)-\dot m_{\rm ev}(h_v-h_p).
```

## 5.2 Stratified vertical control volumes

The pool is divided vertically into finite volumes. In each volume $i$, water has a uniform specific enthalpy $h_i$ [J/kg], temperature $T_i$ and mass $M_i$ [kg]; different volumes can have different temperatures. The tube heats the volume it occupies, while evaporation and atmospheric heat losses act at the surface volume.

![Vertical pool layers showing the tube band, surface layer and transport through layer interfaces](../figures/HEATREM_stratification.svg)

*Figure 5.1. The tube band receives the coil heat input, the surface layer exchanges heat and mass with the surroundings, and neighboring volumes exchange mass and energy across their shared interfaces.*

The energy of each volume changes because of these external sources and transport through its lower and upper faces. Conservation over a time step $\Delta t$ is written with backward Euler as

**Equation (5.3)**

```math
\frac{M_i^{n+1}h_i^{n+1}-M_i^nh_i^n}{\Delta t}
=S_i^{n+1}+\Phi_{i-1/2}^{n+1}-\Phi_{i+1/2}^{n+1}.
```

Add $\dot Q_p$ to the tube layer, add the incoming rain enthalpy rate $\dot m_{\rm rain}h_{\rm rain}$ to the surface layer, and subtract $\dot m_{\rm ev}h_v+\dot Q_{\rm conv}+\dot Q_{\rm rad}$ from that layer. Add absorbed shortwave power to each layer according to [Section 6.6](06-atmosphere.md#66-absorbed-shortwave-radiation). If the tube-containing layer is also the surface layer, the source terms are added.

As water heats and its density decreases, its mass in a **geometrically fixed** lower volume changes; the surface and upper-volume boundaries may also move. The water displaced across each numerical face must satisfy mass conservation. If $F_{i+1/2}$ [kg/s] is positive **upward** through the interface between volumes $i$ and $i+1$, the required *face-relative* mass rate is

**Equation (5.4)**

```math
F_{i+1/2}^{n+1}=-\sum_{k=1}^{i}\frac{M_k^{n+1}-M_k^n}{\Delta t}.
```

The sum counts all mass changes in volumes from the bottom through volume $i$. It is a **kinematic transfer relative to a possibly moving interface**, not a velocity or circulation predicted by a momentum equation. Energy carried by this mass transfer is calculated by an **upwind donor-cell rule**:

**Equation (5.5) — Upwind energy transfer**

```math
\Phi_{\rm adv,\,i+1/2}=F_{i+1/2}h_{\rm donor}.
```

When $F_{i+1/2}\geq0$ (upward flow), use the lower volume:

```math
h_{\rm donor}=h_i.
```

When $F_{i+1/2}<0$ (downward flow), use the upper volume:

```math
h_{\rm donor}=h_{i+1}.
```

Here $h_{\rm donor}$ [J/kg] means the enthalpy of the volume **from which the water crosses the interface**: the lower volume $i$ if $F\ge0$, or the upper volume $i+1$ if $F<0$. Vertical molecular conduction through the two water half-layers in series is

**Equation (5.6)**

```math
\Phi_{\rm cond,\,i+1/2}=
\frac{A_p(T_i-T_{i+1})}
{\Delta z_i/(2k_i)+\Delta z_{i+1}/(2k_{i+1})}.
```

The flux used in the free-volume solution is $\Phi=\Phi_{\rm adv}+\Phi_{\rm cond}$. When an unstable group is mixed, an additional $\Phi_{\rm mix}$ can be **reconstructed afterward** from the individual volume residuals. Internal exchanges cancel when summing all volumes, so they cannot create or destroy total pool energy.

## 5.3 Stability and instantaneous conservative mixing

When water is heated below colder water, the density of the lower water decreases. A hot, less-dense volume beneath a colder, denser volume is gravitationally unstable and tends to rise and mix. HEATREM does **not** calculate the velocity of that buoyant motion. Instead, it adopts an **instantaneous-mixing limit** for adjacent unstable volumes.

Cadafalch et al. (2015), Section 2.4 [R9], describe a *reversion elimination algorithm*: after solving the volume balances, they identify inverted adjacent temperatures and repeat the solve with an **effectively infinite intervolume mixing conductivity** until no inversions remain. HEATREM implements the same algebraic limit by imposing **one common enthalpy** on each contiguous group, without inserting a huge numerical conductivity. All circuit, wall and pool unknowns are then solved together again at the **same** time step. Groups are reassessed from scratch in the following step.

Consider an unstable group $G$ of adjacent water volumes, indexed from $a$ to $b$. The model imposes a **common final specific enthalpy** on all volumes in the group:

**Equation (5.7a) — Mixing constraint**

```math
h_i^{n+1}=h_G^{n+1}\qquad (i\in G).
```

The **initial stored energy** of the group is the sum of the individual volume energies:

**Equation (5.7b) — Initial energy**

```math
E_G^n=\sum_{i=a}^{b}M_i^n h_i^n.
```

Because the final specific enthalpy is common, the **final stored energy** is

**Equation (5.7c) — Final energy**

```math
E_G^{n+1}=h_G^{n+1}\sum_{i=a}^{b}M_i^{n+1}.
```

To express the net energy added, define the sum of the group source powers:

```math
S_G^{n+1}=\sum_{i=a}^{b}S_i^{n+1}.
```

When the individual volume balances are summed, transfers across **internal interfaces cancel**. Only the fluxes through the lower and upper boundaries remain:

**Equation (5.7d) — Conservative group balance**

```math
\frac{E_G^{n+1}-E_G^n}{\Delta t}
=S_G^{n+1}+\Phi_{a-1/2}^{n+1}-\Phi_{b+1/2}^{n+1}.
```

Here $S_G$ is the net external power applied within the group [W]. The terms $\Phi_{a-1/2}$ and $\Phi_{b+1/2}$ [W] are **signed upward** energy fluxes through its lower and upper faces, respectively. Equation (5.7d) conserves the group's energy while allowing mass to move between its constituent volumes.

For example, if two adjacent volumes neither exchange energy with their surroundings nor change mass, the common final enthalpy follows from conservation:

```math
h_G=\frac{M_a h_a+M_{a+1}h_{a+1}}{M_a+M_{a+1}}.
```

This example explains the conservation principle; the actual implicit model also updates layer masses and external fluxes. The mixing rule predicts the **final shared temperature** but not the time required for plumes to redistribute heat.

**Expected consequence before simulation.** In the heating configuration, the coil supplies heat near the pool bottom. A warmer tube-containing volume beneath a cooler surface volume tends to trigger this rule, making the heated region approximately well mixed. Therefore large *persistent* temperature differences between those two volumes are **not expected from this algorithm**; remaining stratification may occur below the coil or in otherwise stable regions. This expectation follows from the equations and should be stated before interpreting any numerical comparison; it is not proof that every stratified and uniform case must coincide.

## 5.4 Mean temperature, masses and level

After solving the new state, the pool's reported temperature is obtained from its mass-averaged specific enthalpy:

**Equation (5.8)**

```math
\bar h_p=\frac{\sum_i M_ih_i}{M_p},\qquad
\bar T_p=T_{\rm IF97}(\bar h_p,p_a),\qquad
M_p=\sum_i M_i.
```

The free-surface elevation satisfies the geometrical constraint (2.7). The top-layer temperature determines atmospheric losses; the tube-containing layer temperature determines coil exchange. Since the surface and tube layers may differ, $\bar T_p$ is generally not the appropriate temperature for either heat-transfer boundary condition.

**Implementation:** pool.py: prepare_pool, geometry, transport, inverted_groups, implicit_step, integrate_layers; solver.py: sources and balances. Source [R9](09-references.md).
