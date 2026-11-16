# HEATREM — Open technical questions

This file tracks **unresolved technical or scientific questions**. An item is closed only when the requested action and any necessary verification have actually been completed. Update this file in the same pull request as the corresponding work.

| ID | Topic | Current state | Required action | Priority |
|---|---|---|---|---|
| **OQ-01 / Acrobat 019** | **Actual submerged-tube metal and thermal properties** | **Open.** The alloy/grade has not been identified. The source currently uses provisional wall values: density **7850 kg/m³**, specific heat **500 J/(kg K)** and conductivity **16 W/(m K)**. These must not be attributed to any identified alloy yet. | Identify the selected tube material/grade, then set the corresponding `densita_parete_kg_m3`, `cp_parete_J_kgK` and `k_parete_W_mK` in `config.py`; decide whether temperature-dependent properties are needed; update Section 2.2 and Section 8.1 and re-run relevant cases. | Low |
| OQ-02 / Acrobat 034 | Radial wall discretization | **Analytical estimate completed:** 3.9 mm wall, $\alpha_w\approx4.08\times10^{-6}$ m²/s, diffusion scale $\sim3.7$ s using provisional metal properties. The current two-node model already includes exact steady cylindrical radial resistance (constant $k_w$). Significant changes in hour-scale integral outputs are not expected; local ONB transients remain uncertain. | If local wall temperatures or ONB switching prove sensitive, compare with a finer radial mesh and a shorter time-step before increasing production-model complexity. | Low |
| OQ-03 / Acrobat 032, 036, 078 | Correlation applicability checks | Shah temperature limits are already terminal events; other validity ranges are unevenly enforced. | Decide on configurable stop/warn behaviors; implement and unit-test the requested policies. | High |
| OQ-04 / Acrobat 045–049 | ONB model applicability and switching | Empirical incipience and boiling closure can produce a discontinuity near the switch. | Verify scientific provenance, assess numerical sensitivity and compare alternative onset/transition choices. | High |
| OQ-05 / Acrobat 075–076 | Explicit liquid-side interface-temperature comparison | Reviewer recalled a sensitivity result, but inputs and numerical outputs have not been independently recovered. | Locate original formulation, code, configuration and output before adding quantitative claims. | Medium |
| OQ-06 / Acrobat 022, 098 | Documentation illustrations and publication quality | Illustrations have not been replaced or rendered as a full site. | Prepare accurate tube geometry figure and check all equations/links in published pages. | Medium |

| OQ-08 / Acrobat 039 | Optimize the fixed 35 ONB bisections | **Open — low priority.** Thirty-five iterations are a numerical implementation choice; any reduction has not been tested for impact on runtime or solution. | Profile the time spent in ONB threshold evaluation; compare iteration counts (or tolerance-based termination) against the current reference. Check wall temperatures, onset time, heat fluxes, pool/evaporation results and conservation audits before changing the implementation. | Low |

## Notes

- **Model inputs vs. material identity:** Values in `config.py` are valid *numerical inputs* but not automatically validated *physical properties of the manufactured tube*.
- **Version traceability:** The technical manual and model must be interpreted against the current Git commit. Previously recorded simulation outcomes must not be presented as if re-run with changed geometry.
- **Acrobat annotations:** [Detailed review ledger](ACROBAT_2026-11-16.md) preserves the reviewer comment identifiers and their disposition.
