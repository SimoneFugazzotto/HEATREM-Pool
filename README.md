# HEATREM

Transient reduced-order thermal model of an equivalent closed water circuit,
two-node coil wall and an open water pool. The circuit has imposed pressure,
mass flow and heater power. The pool can be uniform or vertically stratified.

Read the [technical manual](docs/README.md) for equations, assumptions,
correlation sources and numerical methods. [Code naming](docs/CODE_NAMING.md)
connects executable identifiers to the manual's symbols and lists previous names.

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
identify an earlier physical/model boundary. Existing warnings remain active.
Configurable strict-stop/warn flags are pending [OQ-03](docs/review/OPEN_QUESTIONS.md).

## Verification

```powershell
.\.venv\Scripts\python.exe verifica/stratification.py --quick
.\.venv\Scripts\python.exe verifica/atmospheric_exchange.py --correlations-only
.\.venv\Scripts\python.exe verifica/english_equivalence.py
```

The last command compares all six eight-hour cases against frozen Git revision
`1a85273`; append `--quick` for one minute per case. The revision must exist in
local Git history. See the [translation report](docs/review/ENGLISH_TRANSLATION.md).

Full campaigns and refinement tools remain in `verifica/`. Historical reports,
root-level design notes, archived sources and reference datasets retain their
original language and schemas. New schemas are documented in
[english_names.json](docs/review/english_names.json); old datasets are not rewritten.
The legacy comparison is guarded because its physics predates atmospheric exchange.
Numerical verification does not constitute experimental validation.
