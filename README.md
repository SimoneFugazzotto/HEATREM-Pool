# HEATREM

## Research context and objective

HEAT REMoval (HEATREM) is an experimental facility conceived at the Department of Energy of Politecnico di Torino to investigate heat transfer and natural circulation for passive heat removal systems. Its two water circuits are thermally coupled through a heat exchanger; the final heat sink is an open water pool with a submerged heat exchanger.

This repository contains a transient, reduced-order Python model focused on the **final heat sink**. The objective is to assess the thermal response of the pool, the heat exchanged by the submerged coil and the water inventory lost through evaporation, and to investigate the influence of geometry and atmospheric conditions on these quantities.

## Physical model

![Equivalent circuit, submerged coil, pool and atmospheric heat exchange](docs/figures/HEATREM_schema.svg)

The model represents one equivalent closed water circuit with imposed pressure, mass flow rate and heater power. It couples four domains:

| Domain | Modeling approach |
| --- | --- |
| Circuit water | One-dimensional finite-volume enthalpy transport |
| Submerged tube wall | Two radial thermal nodes per axial cell |
| Open pool | Well-mixed or vertically stratified water, with a variable free-surface level |
| Atmosphere | Evaporation, convection and thermal radiation at the free surface |

Water properties are evaluated using IAPWS-IF97. Shah is the default evaporation correlation; alternative correlations are available for sensitivity studies. The heat delivered to the pool is calculated by the coupled model and is not imposed independently of the circuit and wall.

**Scope:** the model does not solve the natural-circulation mass flow, the full two-loop facility, the intermediate compact heat exchanger or multidimensional fluid dynamics. Numerical verification and experimental validation are distinct; this is a research model under development.

## Where to start

| Topic | Entry point |
| --- | --- |
| Physical assumptions and equations | [Technical manual](docs/README.md) |
| Geometry and thermophysical properties | [Geometry](docs/model/02-geometry-and-properties.md) |
| Pool heat transfer and stratification | [External boiling](docs/model/04-external-boiling.md), [Pool model](docs/model/05-pool.md) |
| Evaporation and atmospheric losses | [Atmospheric exchange](docs/model/06-atmosphere.md) |
| Numerical methods and verification | [Numerical methods](docs/model/07-numerical-methods.md), [Verification](#verification) |
| Figures and source data | [Presentation material](presentation/README.md) |
| Configuration and execution | [Run](#run), [config.py](config.py) |
| Current limitations and ongoing research | [Open technical questions](docs/review/OPEN_QUESTIONS.md) |
| Literature | [Bibliography](docs/model/09-references.md) |

## Reference configuration

The following values are the current default inputs, not necessarily final facility design specifications. All can be changed in [config.py](config.py).

| Parameter | Value |
| --- | --- |
| Imposed heater power | 50 kW |
| Circuit mass flow rate | 0.10 kg/s |
| Circuit pressure (absolute) | 80 bar |
| Supply / return length | 15 / 14 m |
| Coil lengths | 8, 10, 12 m |
| Pool plan dimensions | 2 × 4 m |
| Initial water depth | 0.30 m |
| Initial circuit water temperature | 30 °C |
| Initial pool and wall temperature | 20 °C |
| Ambient temperature | 20 °C |
| Relative humidity | 50% |
| Imposed wind speed | 0 m/s |
| Requested simulation duration | 8 h |

The default pool has six volumes: four below the tube band, one within it and one above it. The main outputs include circuit and wall temperatures, pool temperature profiles, heat-transfer rates, evaporation rate, cumulative water loss, water level and conservation diagnostics.

## Run

Create a dedicated environment, install requirements and edit `config.py`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On Windows, `run_windows.bat` runs the same entry point using `.venv`.
The VS Code workspace launches `main.py` with that environment.

## Source files

| File | Role |
|---|---|
| `config.py` | Physical inputs and numerical controls |
| `correlations.py` | IAPWS tables, heat-transfer and evaporation correlations |
| `pool.py` | Pool geometry, interlayer transport, conservative mixing and implicit integration |
| `solver.py` | Circuit/wall balances, coupling, events and diagnostics |
| `main.py` | Run cases, export CSVs and create figures |

Uniform cases use adaptive LSODA. Stratified cases use coupled backward Euler
with conservative instantaneous mixing and an ONB selector fixed for each step.


## Results

Each run writes `input.json`, semicolon-separated UTF-8 CSVs and PNG figures.
Uniform outputs are under `results/atmospheric_exchange/`; stratified outputs
are under `results/stratification/`, separated by layer count, step limit,
mixed-convection policy and wind speed. New field and file names are English.

`DURATION_COMPLETED` means the requested duration was reached. Other event values
identify an earlier physical or empirical boundary. Set `correlation_validity`
in [`config.py`](config.py) to `'warn'` to continue with a textual warning.
The default, `'stop'`, halts at the first detected range limit. See the
[checked ranges and model assumptions](docs/model/08-operation-and-verification.md#empirical-validity-and-model-limits).

## Verification

```powershell
.\.venv\Scripts\python.exe verifica/stratification.py --quick
.\.venv\Scripts\python.exe verifica/atmospheric_exchange.py --correlations-only
.\.venv\Scripts\python.exe verifica/english_equivalence.py
```

The translation-equivalence tool is a historical regression check. It compares all six eight-hour cases against frozen Git revision
`1a85273`; append `--quick` for one minute per case. The revision must exist in
local Git history. See the [translation report](docs/review/ENGLISH_TRANSLATION.md).

Full campaigns and refinement tools are in `verifica/`. Historical reports,
design notes, archived sources and reference datasets retain their original
language and schemas. New schemas are documented in
[english_names.json](docs/review/english_names.json); old datasets are not rewritten.
The legacy comparison is guarded because its physics predates atmospheric exchange.
Numerical verification does not constitute experimental validation. The technical manual identifies previous verification reports that predate the current 15/14 m geometry; check the recorded inputs and provenance before interpreting saved results. See [open technical questions](docs/review/OPEN_QUESTIONS.md).

## Reproducible presentation figures

Approved verification data, inputs, PNG/SVG assets and shared figure recipes
are in [presentation/](presentation/README.md). `python presentation/build.py`
regenerates figures from approved CSVs without simulations. Only an explicit
`python presentation/run.py` calculates the required cases; generated runs stay
under ignored `results/presentation/`. The ordinary `main.py` workflow is unchanged.

## Plotting details

### Plot palette

Ordinary `main.py` plots use the shared `heatrem_style.py` palette. The default
curve order is blue, brick red, teal green, ochre, grey. Reference coil lengths
8/10/12 m retain blue/red/green even when selected separately or reordered.
Temperature components use consistent physical roles (surface/pool blue, mean
or inner wall ochre, bottom or hot inlet red) and line styles. The style applies
inside plotting only; model inputs, CSV exports and numerical calculations are
unchanged. Previously saved images keep their original appearance until redrawn.


### Ordinary run figures

`main.plots(runs)` uses `run_plots.py` and the common HEATREM palette to draw
only the results supplied by the normal run. Output remains under the existing
run-specific `results/.../images/` directory; CSV exports and solver behavior
are unchanged. Titles are centered and legends placed below the axes.

Alongside the existing diagnostics and combined coil/layer figures, PNG plots
now include separate pool temperatures and vertical profiles for each coil,
coil inlet/outlet comparisons, evaporation rate (solid, left) and cumulative
mass (dashed, right), outer wall profiles with ONB dots, normalized ONB-active
length, and surface losses versus coil heat with heating bands. Axes use the
actual case duration and values. Uniform pools get a single temperature curve;
no uniform reference or refinement simulations are launched automatically.

Surface evaporative cooling subtracts the liquid enthalpy carried away from
the outgoing vapor enthalpy. Pool heating includes that liquid enthalpy term
and is not simply the time derivative of the remaining pool enthalpy.
Circuit and wall heating is heater power minus coil-to-pool power. Hatching
shows only positive heating contributions; curves retain their signed values.
Correlation sweeps and refinement campaigns remain explicit presentation or
verification tools. Existing saved images change only when plots are redrawn.

## Historical versions

The last Italian version is preserved at the tag [italian-before-english](https://github.com/SimoneFugazzotto/HEATREM/tree/italian-before-english). Archived implementations and reports are retained for traceability; they are not the current model.
