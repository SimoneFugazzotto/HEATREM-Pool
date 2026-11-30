# HEATREM — Open questions

Work still to do on the model. Close an item only when the action and its verification are done, and update this file in the same commit as the work. IDs are not renumbered, because the manual cites them.

| ID | Topic | Priority |
|---|---|---|
| [OQ-01](#oq-01--facility-data) | Facility data | Medium |
| [OQ-04](#oq-04--onset-of-boiling-onb) | Onset of boiling (ONB) | Medium |
| [OQ-05](#oq-05--liquid-side-surface-film) | Liquid-side surface film | Medium |
| [OQ-07](#oq-07--cfd-comparison) | CFD comparison | High |
| [OQ-09](#oq-09--sensitivity-to-the-environment) | Sensitivity to the environment | High |
| [OQ-11](#oq-11--evaporation-benchmark) | Evaporation benchmark | High |
| [OQ-12](#oq-12--solar-radiation) | Solar radiation | High |
| [OQ-13](#oq-13--time-step-data) | Time-step data | Low |

## OQ-01 · Facility data

**Missing:** tube material, tube diameters (model: 52.5/60.3 mm, no documented source; technical attachment [H1], Table 2: 45 mm inner, indicative), circuit lengths (15/14 m, preliminary) and coil routing are not confirmed. Wall properties are provisional.

**Action:** obtain the as-built data, update `config.py` and Sections 2.2 and 8.1, rerun the reference cases.

## OQ-04 · Onset of boiling (ONB)

**Missing:** literature sources are documented (Sections 4.3–4.4), but the effect on the results of $C_{sf}$ (0.008–0.0133 for water on stainless steel [R20]), of the abrupt switch and of the two-node wall is not quantified. ONB is active in all reference cases.

**Action:** sensitivity study on $C_{sf}$, switching criterion and radial wall nodes.

## OQ-05 · Liquid-side surface film

**Missing:** $T_s$ is the bulk temperature of the top pool volume; no cooler liquid film at the interface is modeled. In stratified cases the top volume and the pool mean can differ by about 3 K (Section 6.2).

**Action:** implement an explicit liquid-film model as a selectable option and compare it with the default. The evaporation law used with it must be defined on the interface temperature, because Shah is defined on the bulk water temperature [R28].

## OQ-07 · CFD comparison

**Missing:** no CFD comparison of the coil and pool.

**Action:** CFD benchmark with the same geometry and boundary conditions, comparing wall temperature and heat flux, plumes, stratification and $Q_p(t)$; evaporation only if the CFD model resolves it. Starting notes: `archivio/documenti_sviluppo/design/STRATIFICAZIONE_MODELLO_SCELTO.md`.

## OQ-09 · Sensitivity to the environment

**Missing:** no sensitivity study with the current geometry. Wind must be taken at 0.3 m above the water and scaled from other heights with the 1/7 power law [R28, Eq. 8]. Hourly ARPA data are not yet available.

**Action:** two campaigns: (A) pool only, with the same imposed $Q_p(t)$; (B) coupled circuit–wall–pool. Vary $u$, $T_a$, $\varphi$, $T_r$, and evaporation by ±20 % (Shah uncertainty, OQ-11).

## OQ-11 · Evaporation benchmark

**Missing:** the comparison of the evaporation laws with measured data is not in the repository.

**Action:** add `benchmark/` with data and sources, a verification log, and one script that regenerates every number and figure.

## OQ-12 · Solar radiation

**Missing:** the solver has long-wave radiation only. A reduced study ([`verifica/radiazione_solare/`](../verifica/radiazione_solare/README.md)) proposes a uniform volumetric source, $q'''=\alpha_{\rm eff}GA/V$, with $\alpha_{\rm eff}=0.85$ assumed.

**Action:** implement it in the coupled solver and rerun the reference cases with irradiance series.

## OQ-13 · Time-step data

**Missing:** the 30/15/7.5 s comparison for the current geometry exists only as reduced data (`presentation/data/verification/time_step_runs.csv`); full exports of the 15 and 7.5 s runs are missing.

**Action:** rerun and export the 15 and 7.5 s cases.

## Order of work

1. Solar radiation in the solver (OQ-12).
2. Wind at the pool from ARPA data (OQ-09).
3. Sensitivity to the environment (OQ-09).
4. In parallel: evaporation benchmark in the repository (OQ-11).
5. Later: CFD comparison (OQ-07).

## Closed or merged

- OQ-02 (radial wall nodes): merged into OQ-04.
- OQ-03 (stop or warn outside correlation ranges): done, commit `dbe61d9`.
- OQ-06 (figures and publication): done; figures added, links checked.
- OQ-08 (35 ONB bisections): runtime optimization only, not a scientific question; not tracked.
- OQ-10 (pool-only versus coupled sensitivity): merged into OQ-09.
