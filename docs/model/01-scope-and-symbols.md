# 1. Physical scope, model architecture and symbols

## 1.1 Purpose and problem definition

HEATREM is a transient reduced-order thermal-hydraulic Python model for assessing heat rejection from a closed water circuit through a submerged tube to an open pool. Its target outputs are temperatures, heat flows, pool stratification, water inventory and evaporative losses. The Python model represents **one equivalent closed loop** with imposed mass flow, pressure and heating. Its purpose is to evaluate heat transfer from the loop into the pool and losses from the exposed water surface.

Heat from the equivalent heater is deposited in circulating water, conducted through the submerged tube wall into the pool, and ultimately removed through the free surface. During the transient, some energy is stored by the circuit water, the metal and the pool. The pool also stores energy, so the heater power and instantaneous heat delivered to the pool can differ.

In the reduced enthalpy formulation, the overall energy paths satisfy

**Equation (1.1)**

```math
\dot Q_H=\frac{dE_c}{dt}+\frac{dE_w}{dt}+\dot Q_{w\to p},
\qquad
\dot Q_{w\to p}=\frac{dE_p}{dt}
 +\dot m_{\mathrm{ev}}h_v+\dot Q_{\mathrm{conv}}+\dot Q_{\mathrm{rad}}
 -\dot Q_{\mathrm{solar}}-\dot m_{\mathrm{rain}}h_{\mathrm{rain}}.
```

Here $E_c=\sum_j M_{c,j}h_{c,j}$, $E_w=\sum_j (C_{w,i,j}T_{w,i,j}+C_{w,o,j}T_{w,o,j})$, and $E_p=\sum_i M_{p,i}h_{p,i}$. The chosen energy reference cancels in the differences used to test conservation. Changes in the pool's mass are included in the derivative of $E_p$. Gravitational, kinetic and mechanical-work terms are neglected in these equations.

The absorbed shortwave power and the incoming liquid enthalpy from collected rain are defined in [Section 5.1](05-pool.md#51-single-temperature-reference-model). The weather inputs and pilot runs are documented in [Section 8.8](08-operation-and-verification.md#88-ambient-forcing-and-giardini-reali-pilot-runs).

## 1.2 Discrete model organization

| Domain | Dynamic variables | Description |
|---|---|---|
| Circuit | $h_{c,j}(t)$ | Upwind 1-D enthalpy transport with prescribed $\dot m$ and pressure |
| Tube metal | $T_{w,i,j}(t)$, $T_{w,o,j}(t)$ | Two radial thermal capacities and one radial conduction resistance per coil cell |
| Pool | $h_{p,i}(t)$ and $M_p(t)$ | Configurable vertical multinode pool with evaporation and moving surface |
| Atmosphere | Cumulative $M_{\rm ev},E_v,E_{\rm conv},E_{\rm rad}$ | Empirical interfacial mass and energy exchanges to imposed surroundings |

The pool may alternatively be modeled as one well-mixed node. The number of circuit and pool nodes is an **input choice** to be tested by resolution studies; the default values appear in [Section 8](08-operation-and-verification.md).

The circuit flow rate is imposed. The model does not calculate natural-circulation flow, frictional pressure losses, pump curves, multidimensional external velocity, interfacial bubble transport, or internal two-phase flow. These limitations will be revisited only where they affect a specific equation.

## 1.3 Symbols and units

| Symbol | Definition | Unit |
|---|---|---|
| $t$, $\Delta t$, $n$ | Time, numerical time step, time-step index | s, s, — |
| $j$, $i$, $G$ | Circuit/coil cell, pool layer, group of mixed layers | — |
| $N_m,N_s,N_r,N_p$ | Supply, coil, return and pool control-volume counts | — |
| $L_m,L,L_r,L_H$ | Supply, coil, return and heated lengths | m |
| $x,z,H$ | Circuit/coil coordinate, vertical elevation, water level | m |
| $D_i,D_o,A,V,M,\rho$ | Inner/outer diameter, area, volume, mass, density | m, m, m², m³, kg, kg/m³ |
| $T,h,c_p$ | Temperature, specific enthalpy, specific heat capacity | K or °C, J/kg, J/(kg K) |
| $\mu,\nu,k,\alpha,\beta$ | Dynamic/kinematic viscosity, conductivity, thermal diffusivity, volume expansion coefficient | Pa s, m²/s, W/(m K), m²/s, K⁻¹ |
| $\dot m,F$ | Circuit mass flow; pool interlayer mass flow | kg/s |
| $\dot Q,q'',q'$ | Thermal power, surface heat flux, power per length | W, W/m², W/m |
| $h_{\rm HTC}$ | Heat-transfer coefficient, distinct from enthalpy $h$ | W/(m² K) |
| $C_w,R_w$ | Thermal capacity and resistance | J/K, K/W |
| $p,p_v,\omega$ | Absolute pressure, vapor partial pressure, humidity ratio | Pa, Pa, kg vapor/kg dry air |
| $h_{fg},\sigma,\sigma_{\rm SB}$ | Latent enthalpy difference, surface tension, Stefan–Boltzmann constant | J/kg, N/m, W/(m² K⁴) |
| $x_\ell,Y_\ell,\Phi_{\ell k}$ | Gas mole fraction, mass fraction and interaction parameter | — |
| $\mathrm{Re,Pr,Ra,Nu}$ | Reynolds, Prandtl, Rayleigh, Nusselt | — |

Subscripts $c,w,p,a$ designate circuit, wall, pool and air; $i,o$ on wall symbols mean inner/outer surface; $\rm sat$ indicates saturation and $\rm ev$ evaporation. A dot indicates a time rate, and superscripts $n$ and $n+1$ denote consecutive numerical time levels.

## 1.4 Abbreviations

| Abbreviation | Meaning |
|---|---|
| BE | Backward Euler |
| BDF | Backward differentiation formula |
| CHF | Critical heat flux |
| CHX | Intermediate compact heat exchanger |
| FV | Finite volume |
| HTC | Heat-transfer coefficient |
| IAPWS | International Association for the Properties of Water and Steam |
| LSODA | Livermore Solver for Ordinary Differential Equations with Automatic method switching |
| ONB | Onset of nucleate boiling |
| PRHR | Passive residual heat removal |
| RHS | Right-hand side of differential equation |

**Presentation convention:** equations are written generally; the default simulation input values are collected in Section 8. Quantities are in SI, with $T$ expressed in kelvin wherever absolute temperature is required.
