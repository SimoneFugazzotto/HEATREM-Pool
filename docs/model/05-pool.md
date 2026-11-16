# 5. Pool water inventory, stratification and conservative mixing

## 5.1 Single-temperature reference model

An open pool loses water through evaporation and exchanges heat with the immersed coil, ambient air and radiative surroundings. The uniform-pool option stores a single specific enthalpy $h_p$ and total liquid mass $M_p$:

**Equation (5.1)**

```math
\frac{dM_p}{dt}=-\dot m_{\rm ev},\qquad
\frac{d(M_ph_p)}{dt}=\dot Q_p-\dot Q_{\rm conv}-\dot Q_{\rm rad}-\dot m_{\rm ev}h_v.
```

Here $\dot Q_p=\sum_j \dot Q_{o,j}$, and $h_v$ is the specific enthalpy of saturated vapor at surface temperature. Expanding the second derivative yields the implemented evolution equation:

**Equation (5.2)**

```math
M_p\frac{dh_p}{dt}=\dot Q_p-\dot Q_{\rm conv}-\dot Q_{\rm rad}-\dot m_{\rm ev}(h_v-h_p).
```

The stored energy is $M_ph_p$, not simply $M_pc_pT$; no constant-$c_p$ approximation is required.

## 5.2 Stratified vertical control volumes

The stratified model resolves a vertical array of water layers at one temperature and enthalpy per layer. The tube deposits heat into its containing layer. Atmospheric loss is applied to the top layer. With $M_i$ and $h_i$ the layer mass [kg] and specific enthalpy [J/kg], the conservative backward-Euler discretization is

**Equation (5.3)**

```math
\frac{M_i^{n+1}h_i^{n+1}-M_i^nh_i^n}{\Delta t}
=S_i^{n+1}+\Phi_{i-1/2}^{n+1}-\Phi_{i+1/2}^{n+1}.
```

For the configured topology the source to the tube layer is $S_{\rm tube}=\dot Q_p$, while for the surface layer it is $S_{\rm top}=-(\dot m_{\rm ev}h_v+\dot Q_{\rm conv}+\dot Q_{\rm rad})$. If the tube-containing layer is also the surface layer, the source terms are added.

Mass conservation and the changing geometry determine the flow rates **relative to the layer faces**, even without a momentum equation:

**Equation (5.4)**

```math
F_{i+1/2}^{n+1}=-\sum_{k=1}^{i}\frac{M_k^{n+1}-M_k^n}{\Delta t}.
```

$F>0$ is upward [kg/s]. This kinematic interlayer transfer accounts for density changes and moving layer boundaries, not a prediction of convective circulation velocity. The advective energy flux uses the donor-cell specific enthalpy:

**Equation (5.5)**

```math
\Phi_{\rm adv,\,i+1/2}=F_{i+1/2}h_{\rm donor},\quad
h_{\rm donor}=\begin{cases}
h_i,&F_{i+1/2}\ge0,\\ h_{i+1},&F_{i+1/2}<0.
\end{cases}
```

Vertical molecular conduction through two half-cell resistances in series gives

**Equation (5.6)**

```math
\Phi_{\rm cond,\,i+1/2}=
\frac{A_p(T_i-T_{i+1})}
{\Delta z_i/(2k_i)+\Delta z_{i+1}/(2k_{i+1})}.
```

The total energy exchange through each internal face is $\Phi=\Phi_{\rm adv}+\Phi_{\rm cond}+\Phi_{\rm mix}$. Internal face exchanges cancel pairwise when all pool-layer balances are summed.

## 5.3 Instantaneous stability-driven mixing

Heating a lower water layer can create an unstable density inversion: warmer, lighter water beneath cooler, denser water. The numerical closure assumes rapid mixing of contiguous unstable layers, in the spirit of the multinode model by Cadafalch et al. (2015) [R9].

For each time step the solver first computes unconstrained layer temperatures; if a temperature inversion is present, it groups contiguous inverted layers, imposes a **single enthalpy** $h_G$ for each group, sums the group energy equations, and resolves the same time step. This repeats until the solution has no remaining inversion. Groups are reset before the next time step.

For a group $G$ the shared-enthalpy constraint and conservative aggregate equation are

**Equation (5.7)**

```math
h_i^{n+1}=h_G^{n+1}\ (i\in G),\qquad
\sum_{i\in G}(M_i^{n+1}h_G^{n+1}-M_i^nh_i^n)
=\Delta t\sum_{i\in G}(S_i+\Phi_{i-1/2}-\Phi_{i+1/2})^{n+1}.
```

This is the algebraic infinite-interlayer-mixing limit: it preserves the group's total enthalpy while removing an unstable temperature gradient. The interlayer mixing flux can then be reconstructed from individual layer-balance residuals. This closure does not resolve plume propagation or mechanically driven recirculation.

## 5.4 Mean temperature, masses and level

After solving the new state, the pool's reported temperature is obtained from its mass-averaged specific enthalpy:

**Equation (5.8)**

```math
\bar h_p=\frac{\sum_i M_ih_i}{M_p},\qquad
\bar T_p=T_{\rm IF97}(\bar h_p,p_a),\qquad
M_p=\sum_i M_i.
```

The free-surface elevation satisfies the geometrical constraint (2.7). The top-layer temperature determines atmospheric losses; the tube-containing layer temperature determines coil exchange. Since the surface and tube layers may differ, $\bar T_p$ is generally not the appropriate temperature for either heat-transfer boundary condition.

**Implementation:** piscina.py: prepara_piscina, geometria, trasporto, gruppi_invertiti, passo_implicito, integra_strati; solver.py: sorgenti and bilanci. Source [R9](09-references.md).
