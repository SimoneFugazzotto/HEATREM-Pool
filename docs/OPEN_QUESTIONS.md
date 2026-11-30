# HEATREM — Open questions

Work still to do on the model. Close an item only when the action and its verification are done, and update this file in the same commit as the work. IDs are not renumbered, because the manual cites them.

| ID | Open point | To do | Priority |
|---|---|---|---|
| OQ-01 | Facility data not confirmed: tube material, diameters (52.5/60.3 mm in the model, no source; 45 mm inner, indicative, in [H1]), circuit lengths, coil routing. | Get the as-built data, update `config.py`, rerun the reference cases. | Medium |
| OQ-04 | Onset of boiling: effect of $C_{sf}$ (0.008–0.0133 [R20]), of the abrupt switch and of the two-node wall not quantified. | Sensitivity study. | Medium |
| OQ-05 | No liquid film at the surface: $T_s$ is the top-volume bulk temperature. | Add an explicit film model as a selectable option, with an evaporation law defined on the interface temperature (Shah uses bulk [R28]). | Medium |
| OQ-07 | No CFD comparison of coil and pool. | CFD benchmark with the same geometry and boundary conditions. | High |
| OQ-09 | No sensitivity study to the environment with the current geometry. | (A) pool only with imposed $Q_p(t)$; (B) coupled. Vary $u$ (at 0.3 m [R28]), $T_a$, $\varphi$, $T_r$, evaporation ±20 %. | High |
| OQ-11 | Evaporation benchmark not in the repository. | Add `benchmark/` with data, sources and one script for all results. | High |
| OQ-12 | No solar radiation in the solver ([reduced study](../verifica/radiazione_solare/README.md)). | Implement the volumetric source $q'''=\alpha_{\rm eff}GA/V$ and rerun the reference cases. | High |
| OQ-13 | 15 and 7.5 s time-step runs only as reduced data. | Rerun and export them. | Low |

## Order of work

1. Solar radiation in the solver (OQ-12).
2. Wind at the pool from ARPA data (OQ-09).
3. Sensitivity to the environment (OQ-09).
4. In parallel: evaporation benchmark in the repository (OQ-11).
5. Later: CFD comparison (OQ-07).

## Closed or merged

- OQ-02 (radial wall nodes): merged into OQ-04.
- OQ-03 (stop or warn outside correlation ranges): done, commit `dbe61d9`.
- OQ-06 (figures and publication): done.
- OQ-08 (35 ONB bisections): runtime optimization only; not tracked.
- OQ-10 (pool-only versus coupled sensitivity): merged into OQ-09.
