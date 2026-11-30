# Verification tools and reports

This folder contains numerical verification of the implemented equations. It
does not contain experimental validation. The folder name and the older
reports are in Italian; this index is the English entry point.

## Checks to run on the current code

| Command | What it checks | Run time |
|---|---|---|
| `python verifica/stratification.py --quick` | Twelve structural tests of the stratified pool: conservative mixing, variable $c_p$, Jacobian against independent finite differences, stopping events, tube uncovering | about 15 s |
| `python verifica/atmospheric_exchange.py --correlations-only` | Ten tests of the free-surface correlations: Shah against the archived source, evaporation-law selection, Ackermann factor, gas-mixture properties, signs, validity policy | about 4 s |
| `python verifica/english_equivalence.py --quick` | Bitwise equality of all 49 result arrays with the pre-translation revision `1a85273` (six cases, one simulated minute each); needs the local Git history | about 15 s |
| `python -m pytest presentation/tests` | Integrity of the approved presentation datasets and figure recipes (requires `pytest`) | about 6 s |
| `python verifica/reproduce_approved_cases.py` | Reruns the six approved eight-hour cases and compares them with the stored CSVs (see below) | about 6 min |

Without `--quick`, `stratification.py` and `english_equivalence.py` also run
eight-hour transients and refinement cases, which take much longer.

## Historical reports (Italian)

These reports were produced between 11 and 13 November 2026 with the earlier
circuit geometry (8.5 m supply, 6.5 m return). The current reference geometry
is 15 m supply and 14 m return. Their numbers must not be quoted as results of
the current configuration.

| Report | Content | Tool |
|---|---|---|
| [STRATIFICAZIONE_ESITO.md](STRATIFICAZIONE_ESITO.md) | Stratified pool checks, 20 layers, 30 s step | `stratification.py`, `stratification_report.py` |
| [RIDUZIONE_STRATI_ESITO.md](RIDUZIONE_STRATI_ESITO.md) | Six versus twenty pool volumes during heating | `layer_reduction.py` |
| [SCAMBI_ATMOSFERICI_ESITO.md](SCAMBI_ATMOSFERICI_ESITO.md) | Atmospheric exchange: correlations and LSODA transients | `atmospheric_exchange.py` |
| [CONFRONTO.md](CONFRONTO.md) | Previous class-based model versus the simplified model | `compare_legacy.py` (uses `archivio/versione_precedente/`) |

Supporting tools: `before_after.py` and `compare_level.py` compare saved
results before and after atmospheric exchange was added, without new
simulations; `legacy_data.py` maps archived Italian result labels to the
current names. `regressione_uniforme.json` and `stratificazione/` hold reference
data used by these tools.

## Studies

| Folder | Content | Status |
|---|---|---|
| [radiazione_solare/](radiazione_solare/README.md) | Reduced-order sensitivity of pool temperature and evaporation to absorbed solar radiation (Italian) | Preliminary; coil power imposed from a stored case, not a coupled solver result ([OQ-12](../docs/review/OPEN_QUESTIONS.md)) |

## Current-code reproduction of the approved cases

`python verifica/reproduce_approved_cases.py` reruns the six approved
eight-hour cases in `presentation/data/cases/thermal_*` (uniform and
stratified pool, coil lengths 8, 10 and 12 m) with the current code and
compares every exported CSV value with the approved data. Settings absent from
the stored inputs take the current defaults (`evaporation_model = 'shah'`,
`correlation_validity = 'stop'`). It takes about 6 minutes.

Result on 30 November 2026 (Python 3.13, NumPy 2.5.5, SciPy 1.18.1,
iapws 1.5.5): all six cases reached `DURATION_COMPLETED` without a validity
stop. The largest relative difference was 2.7e-6, on the wall storage rate
`Q_w_storage_kW` of the uniform 12 m case; in the other five cases it was at
most 2.6e-8. The energy residual `R_E_J` differed by at most 0.035 J, against
the 1.44e9 J supplied by the heater over eight hours. The approved data were
produced before the evaporation selector and the validity checks were added;
this run shows that both changes leave these cases unchanged.
