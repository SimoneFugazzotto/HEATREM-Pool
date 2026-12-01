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
| Atmosphere | Evaporation, convection and longwave radiation at the free surface. Configurable solar shortwave heating in the pool |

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
| Current limitations and ongoing research | [Open technical questions](docs/OPEN_QUESTIONS.md) |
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
| Relative humidity $\varphi$ | 0.50 |
| Imposed wind speed | 0 m/s |
| Requested simulation duration | 8 h |

The default pool has six volumes: four below the tube band, one within it and one above it. The main outputs include circuit and wall temperatures, pool temperature profiles, heat-transfer rates, evaporation rate, cumulative water loss, water level and conservation diagnostics.

## Repository map

| Path | Content | Status |
| --- | --- | --- |
| `config.py`, `main.py`, `solver.py`, `pool.py`, `correlations.py` | Model inputs, entry point and solver | Current |
| `run_plots.py`, `heatrem_style.py` | Figures of an ordinary run | Current |
| [`docs/`](docs/README.md) | Technical manual, open questions, symbols index, figures | Current |
| [`presentation/`](presentation/README.md) | Approved datasets, figure recipes and assets for slides | Current |
| [`verifica/`](verifica/README.md) | Numerical verification tools and reports | Tools current; reports in Italian, from earlier geometry |
| [`archivio/`](archivio/LEGGIMI.md) | Earlier implementations and development notes kept for traceability (mostly Italian) | Historical; not the current model |

## Run

Create a dedicated environment, install the requirements and edit `config.py`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On Windows, `run_windows.bat` runs the same entry point using `.venv`.
The VS Code workspace launches `main.py` with that environment.

For solar sensitivity, set `solar_irradiance_W_m2` and select `solar_model` in `config.py`. The `volumetric` reference uses a provisional effective absorptance of 0.60. See [Shortwave radiation](docs/model/06-atmosphere.md#66-absorbed-shortwave-radiation).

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
mixed-convection policy, wind speed and evaporation law. Output fields are
defined in [Section 8.3](docs/model/08-operation-and-verification.md#83-output-fields--definitions-and-units)
of the manual, which also describes the figures.

`DURATION_COMPLETED` means the requested duration was reached. Other event values
identify an earlier physical or empirical boundary. The default
`correlation_validity = 'stop'` halts at the first detected range limit;
`'warn'` continues with a textual warning. See the
[checked ranges and model assumptions](docs/model/08-operation-and-verification.md#empirical-validity-and-model-limits).

## Verification

```powershell
.\.venv\Scripts\python.exe verifica/stratification.py --quick
.\.venv\Scripts\python.exe verifica/atmospheric_exchange.py --correlations-only
```

These checks verify that the implemented equations are solved consistently;
they are not experimental validation. The [verification index](verifica/README.md)
describes each tool and report. The stored verification reports predate the
current 15/14 m circuit geometry; check the recorded inputs before interpreting
saved results. See [open technical questions](docs/OPEN_QUESTIONS.md).

## Reproducible presentation figures

Approved verification data, inputs, PNG/SVG assets and shared figure recipes
are in [presentation/](presentation/README.md). `python presentation/build.py`
regenerates figures from approved CSVs without simulations. Only an explicit
`python presentation/run.py` calculates the required cases; generated runs stay
under ignored `results/presentation/`. The ordinary `main.py` workflow is unchanged.

## Versions and Git

The reference implementation is on `main`. The `ambient-sensitivity` branch adds shortwave solar forcing for sensitivity studies. The last Italian version is preserved at the tag [italian-before-english](https://github.com/SimoneFugazzotto/HEATREM-Pool/tree/italian-before-english). Earlier implementations, development notes and the translation record are in [`archivio/`](archivio/LEGGIMI.md); they are not the current model. Python environments, generated results, caches and logs are excluded from version control (`.gitignore`). Update the manual and the related tests in the same commit or pull request as any change to the numerical model.
