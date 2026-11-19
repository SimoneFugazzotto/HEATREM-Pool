# HEATREM

Transient reduced-order thermal model of an equivalent closed water circuit,
two-node coil wall and an open water pool. The circuit has imposed pressure,
mass flow and heater power. The pool can be uniform or vertically stratified.

- [Run](#run) for setup, configuration and the simulation command.
- [Technical manual](docs/README.md) for equations, assumptions and design notes.
- [Verification](#verification) for regression checks and refinement studies.
- [Figures](presentation/README.md) for presentation assets and how to reproduce them.

The English implementation is the current `main`. The last Italian version is
preserved at the tag [italian-before-english](https://github.com/SimoneFugazzotto/HEATREM/tree/italian-before-english).

## Run

Create a dedicated environment, install requirements and edit `config.py`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On Windows, `run_windows.bat` runs the same entry point using `.venv`.
The VS Code workspace launches `main.py` with that environment.

Reference inputs: 50 kW, 0.10 kg/s, 80 bar absolute, 15 m supply, 14 m return,
coil lengths 8/10/12 m, eight-hour requested duration. All remain configurable.
Circuit water starts at 30 C; pool and wall start at 20 C. The default pool
has six volumes: four below the tube band, one in its band and one above.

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
Translation leaves these algorithms and every numerical input unchanged.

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

The last command compares all six eight-hour cases against frozen Git revision
`1a85273`; append `--quick` for one minute per case. The revision must exist in
local Git history. See the [translation report](docs/review/ENGLISH_TRANSLATION.md).

Full campaigns and refinement tools are in `verifica/`. Historical reports,
design notes, archived sources and reference datasets retain their original
language and schemas. New schemas are documented in
[english_names.json](docs/review/english_names.json); old datasets are not rewritten.
The legacy comparison is guarded because its physics predates atmospheric exchange.
Numerical verification does not constitute experimental validation.

## Reproducible presentation figures

Approved verification data, inputs, PNG/SVG assets and shared figure recipes
are in [presentation/](presentation/README.md). `python presentation/build.py`
regenerates figures from approved CSVs without simulations. Only an explicit
`python presentation/run.py` calculates the required cases; generated runs stay
under ignored `results/presentation/`. The ordinary `main.py` workflow is unchanged.

## Plot palette

Ordinary `main.py` plots use the shared `heatrem_style.py` palette. The default
curve order is blue, brick red, teal green, ochre, grey. Reference coil lengths
8/10/12 m retain blue/red/green even when selected separately or reordered.
Temperature components use consistent physical roles (surface/pool blue, mean
or inner wall ochre, bottom or hot inlet red) and line styles. The style applies
inside plotting only; model inputs, CSV exports and numerical calculations are
unchanged. Previously saved images keep their original appearance until redrawn.


## Ordinary run figures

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
