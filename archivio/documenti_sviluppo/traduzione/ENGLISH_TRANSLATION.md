# English source translation — 16 November 2026

Reference: Git commit `1a85273e67fe268edf6dbc8eb03d456b2ea96718` from `main`. The translation was prepared and verified in a separate local checkout on 16 November 2026. Publication to `main` was authorized on 17 November 2026. The original Italian version is preserved by the tag [italian-before-english](https://github.com/SimoneFugazzotto/HEATREM-Pool/tree/italian-before-english).

## What changed

Operational modules, configuration, comments, docstrings, exceptions, option values, event labels, output fields, CSV/figure names and verification tools now use English. Physical symbols follow the manual, with unit suffixes in executable names. `piscina.py` is now `pool.py`; the Windows launcher is `run_windows.bat`. The manual code references and output dictionary were updated together. See [Code naming](../CODE_NAMING.md) and [public mapping](english_names.json).

No equation, numerical constant, configured input value, branch condition, operation order, tolerance, discretization or integration method was changed in the translation. The configurable stop/warn behavior requested in OQ-03 was implemented separately. See the [current applicability checks](../model/08-operation-and-verification.md#empirical-validity-and-model-limits). Historical sources, reference datasets and historical numerical reports were not rewritten. Small label adapters in verification tools preserve references to immutable archived APIs.

## Numerical equivalence

Run both original and English versions with the same scientific environment and physical inputs. Each case uses the current 15 m supply / 14 m return and the requested full eight hours. Compare every element of all 49 returned arrays, without interpolation or numerical tolerance.

| Pool | Coil [m] | Duration [h] | Arrays compared | Maximum absolute difference | RHS/residual evaluations |
|---|---:|---:|---:|---:|---:|
| stratified | 8 | 8 | 49 | **0 (bitwise identical)** | 88275 |
| stratified | 10 | 8 | 49 | **0 (bitwise identical)** | 70964 |
| stratified | 12 | 8 | 49 | **0 (bitwise identical)** | 67490 |
| uniform | 8 | 8 | 49 | **0 (bitwise identical)** | 18950 |
| uniform | 10 | 8 | 49 | **0 (bitwise identical)** | 22885 |
| uniform | 12 | 8 | 49 | **0 (bitwise identical)** | 23374 |

All cases reached `DURATION_COMPLETED`. Evaluation counts, terminal time, ONB branch arrays, temperatures, heat rates, mass/energy integrals, levels, interface transfers, CHF ratios and conservation residuals match. This is a translation-equivalence check, not a new spatial/time-refinement campaign or experimental validation.

## Additional checks

- Normalized Python syntax trees of all five operational modules match after identifier translation and exclusion of docstrings/text literals. Arithmetic and control flow are unchanged.
- Twelve stratification structural tests passed, including conservative mixing, variable cp, independent finite-difference Jacobians, cooling stops and tube uncovering.
- Seven atmospheric-correlation tests passed, including unchanged Shah fluxes against archived source, Ackermann, mixture properties, sign conventions and convection combinations.
- Exported all three eight-hour stratified cases: 15 CSVs and 16 PNG figures. Inspected the English pool-temperature/profile plot.
- Python compilation and whitespace checks passed.

Environment: Python 3.12.11, NumPy 2.5.4, SciPy 1.18.1, iapws 1.5.5. Verification used the existing scientific environment; this checkout does not include a dedicated `.venv`. Create one following the root README before using the Windows launcher.

## Reproduce

```powershell
python verifica/english_equivalence.py
python verifica/stratification.py --quick
python verifica/atmospheric_exchange.py --correlations-only
```

`english_equivalence.py` reads frozen source from local Git history and runs isolated processes, leaving source files untouched. Append `--quick` for one minute per case.

Not rerun: the complete historical atmosphere/refinement campaigns, twenty-vs-six-layer reduction campaign, or historical data-dependent reporting tools. The original reports remain scoped to their original inputs. The Windows batch launcher was inspected but not executed interactively.

## Operational source fingerprints

| File | SHA-256 |
|---|---|
| `config.py` | `f94afd3fce4955331f5d1f23a41f3817e80c99dff33edf09b9d5e0adf14bb11e` |
| `correlations.py` | `c4b2346f0dd54cc98d81a9b03ca02bee7d2b54911c175ce37ff783474eba63e8` |
| `pool.py` | `d9537ae9c7dc80a7d66a9f4f597f8cce90ab084bb900b2bae3c0f9300baf5bbb` |
| `solver.py` | `44514541ba74c657eb781d7bfe26010ec004ecd1ff1c1b88440af27e28b734f2` |
| `main.py` | `b6d93e30d22128de98914740afcb7e8ac85e2e1a9235b5a1dad9705f3463b40d` |
