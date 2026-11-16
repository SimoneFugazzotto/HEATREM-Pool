# 7. Time integration, coupling and terminal events

## 7.1 Structure of the algebraic evaluation

Each numerical RHS evaluation begins with a candidate state: circuit enthalpies, pool enthalpies and mass, cumulative losses, and coil metal-node temperatures. The code reconstructs the fluid temperatures by inverse IAPWS interpolation, calculates the pool layer geometry and outer hydrostatic pressure, and evaluates the constitutive laws in Sections 3–6. It then returns the energy and mass source rates.

**The physical domains are coupled at each time step.** The order in which their source functions are called does not mean the circuit is integrated to completion before the wall and pool. The solver advances a shared system with simultaneous unknowns.

## 7.2 Uniform-pool system: LSODA

For a well-mixed pool, the ODE state contains circuit enthalpies, one pool enthalpy, pool mass, cumulative evaporated mass and atmospheric energies, and inner/outer wall-node temperatures. The mathematical form is

**Equation (7.1)**

```math
\frac{d\mathbf y}{dt}=\mathbf f(t,\mathbf y)
```

where the component RHSs are (3.1), (3.7), (5.1)–(5.2), and the cumulative loss rates defined below. The program calls SciPy solve_ivp with method='LSODA' [R18], a variable-step algorithm that detects stiffness and switches automatically between Adams and backward-differentiation methods. The configured relative and component-specific absolute tolerances control the integration error estimate; max_step sets a **maximum permitted** time step, not a fixed mandatory time step. Near ONB's discontinuous branch selection, the numerical method may take very small trial steps.

## 7.3 Stratified system: implicit time stepping

The stratified model advances the same circuit and wall equations, plus the layerwise conservative mass/enthalpy balances, with first-order backward Euler. If $\mathbf U(\mathbf y)$ represents the stored mass, energy and wall heat capacity contributions, the coupled nonlinear residual is

**Equation (7.2)**

```math
\mathbf R(\mathbf y^{n+1})
=\mathbf U(\mathbf y^{n+1})-\mathbf U(\mathbf y^n)
-\Delta t\,\mathbf S(\mathbf y^{n+1})=\mathbf 0 .
```

The components of $\mathbf U$ are $M_{c,j}h_{c,j}$, $M_ih_i$, $M_p$ and $C_{w,j}T_{w,j}$, with interlayer energy transport included in $\mathbf S$. Unknown enthalpies are scaled by a reference heat capacity and pool mass by a reference mass to improve conditioning. SciPy optimize.root(method='hybr') [R19] solves the coupled residual. An analytic/finite-difference hybrid Jacobian is tried first, with a finite-difference fallback. A root is accepted only if its **scaled residual** is sufficiently small, even if the optimizer reports convergence.

The model uses a backward-Euler *time integrator*, not a stability guarantee of physical accuracy. Although backward Euler is A-stable for linear test problems, excessively large time steps still create temporal error, especially for the ONB branch selector and fast wall heating. The code limits each step to the minimum of the configured stratification time step, the maximum step, and the time until the next output sample. If a nonlinear step fails, it retries from the same previous state at half the step. A persistent failure at very small steps is reported as an error.

## 7.4 Mixing and the ONB selector

For each stratified time step the solver: (1) determines the ONB selector from the previous accepted state; (2) solves the implicit coupled balances with that branch fixed; (3) detects density inversions; (4) imposes uniform enthalpy within each unstable contiguous group and re-solves the same step; (5) repeats until the temperature profile has no inversion; and (6) commits the new state and cumulative energies. The ONB selector is updated on the following time step.

Mixing groups are not carried over as permanent constraints. Keeping the step's ONB selector fixed is a numerical treatment of the non-smooth empirical switch and does not remove the model's uncertainty in onset.

## 7.5 Cumulative mass and energy states

The additional integrated quantities are

**Equation (7.3)**

```math
\frac{dM_{\rm ev}}{dt}=\dot m_{\rm ev},\quad
\frac{dE_v}{dt}=\dot m_{\rm ev}h_v,\quad
\frac{dE_{\rm conv}}{dt}=\dot Q_{\rm conv},\quad
\frac{dE_{\rm rad}}{dt}=\dot Q_{\rm rad}.
```

For the stratified integrator these are advanced by the heat and mass rates associated with the accepted implicit step; for uniform LSODA they are ODE states. They are not reconstructed solely from sparsely sampled CSV output.

## 7.6 Terminal physical/model events

A run stops when a defined applicability boundary is reached. The current events are: pool approach to saturation; internal circuit enthalpy approaching the liquid-property table ceiling; surface temperature approaching the upper Shah bound of $94.2^\circ$C; any layer approaching its lower $7.1^\circ$C bound; water level reaching the configured vessel rim; uncovering the tube; or reaching a surface state favoring condensation (not implemented).

LSODA detects terminal event roots with interpolation inside its accepted integration trajectory. The stratified solver uses repeated **fresh implicit solves with trial substep durations**, bisecting a time interval to locate the first invalid boundary. It does not interpolate between two water profiles that may belong to different sets of mixing constraints.

## 7.7 Conservation audits

At sampled time $t$, define stored-energy changes relative to the initial state:

**Equation (7.4)**

```math
\Delta E_c=\sum_jM_{c,j}[h_{c,j}(t)-h_{c,j}(0)],\quad
\Delta E_p=\sum_iM_i(t)h_i(t)-M_{p,0}h_{p,0},
```

**Equation (7.5)**

```math
\Delta E_w=\sum_j[C_{w,i,j}(T_{w,i,j}(t)-T_{w,i,j}(0))
+C_{w,o,j}(T_{w,o,j}(t)-T_{w,o,j}(0))].
```

For constant heater input $\dot Q_H$ the global audit residual is

**Equation (7.6)**

```math
R_E(t)=\Delta E_c+\Delta E_w+\Delta E_p-\dot Q_Ht
+E_v(t)+E_{\rm conv}(t)+E_{\rm rad}(t),\qquad
R_M(t)=M_p(t)+M_{\rm ev}(t)-M_{p,0}.
```

These residuals quantify conservation consistency for the **chosen model equations**. Their magnitude is not an estimate of the empirical-correlation uncertainty.

**Implementation:** solver.py: simula, sorgenti, bilanci, stopping events; piscina.py: passo_implicito, integra_strati. Sources [R18–R19](09-references.md).
