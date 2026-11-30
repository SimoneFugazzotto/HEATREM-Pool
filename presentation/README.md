# Reproducible presentation material

The normal main workflow is unchanged. Presentation simulations run only through
an explicit `presentation/run.py` command. Building never starts simulations or
replaces approved assets. Data export never calls the normal plot routine.

## Shared data and selected figures

- `cases/`: complete fixed simulation input recipes.
- `data/cases/<case>/`: approved shared datasets: `input.json`, provenance and
  integrity `metadata.json`, and the normal main CSV files under `csv/`.
- `data/cases/index.json`: shared case aliases and explicitly deferred datasets.
- `figures/`: reusable drawing modules.
- `decks/heatrem.json`: figure recipes, dataset references and asset hashes.
- `assets/`: selected approved PNG/SVG images. No PDF exports.
- `results/presentation/`: ignored working results and regenerated previews.

Complete datasets do not automatically generate all possible figures.
Historical reduced per-figure CSVs remain for traceability; thermal and spatial
approved builds now read shared complete main CSVs instead.

## Exactly the CSVs exported by main

`_csv_results.export_csv` calls `main.export` directly: same filenames, columns,
units, semicolon delimiter and UTF-8 BOM.

| File | Contents |
|---|---|
| `transient_L…m.csv` | Time histories, pool mass/level, temperatures, inlet/outlet, powers, cumulative energies, atmospheric correlations, boiling indicators and conservation residuals |
| `layers_L…m.csv` | Every time/layer: moving faces, temperature, water mass and specific enthalpy |
| `interfaces_L…m.csv` | Every time/interface: elevation, relative mass flux, conduction and mixing; stratified only |
| `final_coil_profile_L…m.csv` | Final axial fluid/wall temperatures, heat flux and ONB branch |
| `final_pool_profile_L…m.csv` | Final elevations, layer temperatures and masses |

As in normal main output, circuit/wall spatial profiles are exported at the
final time only. For intermediate full circuit/wall arrays, use optional
`--save-full` NPZ saving. CSV completeness means the same coverage as main,
not every internal solver state.

Column names specify units. Layer/interface indices start at 1 from the floor.
Interface mass flux is relative to moving faces, positive upward. `E_v_MJ` is
outgoing vapor enthalpy, not latent cooling alone. `T_p_C` is the temperature
corresponding to mass-weighted specific enthalpy.

Inputs and CSV hashes are stored per case. Thermal input recipes were
reconstructed from matching source configuration/campaign overrides; original
thermal per-run input/environment manifests were unavailable. Spatial run inputs
were saved originally and checked during export. Source/provenance is recorded.

## Build without running simulations

```sh
python presentation/build.py
python presentation/build.py --figure pool_temperatures
python presentation/build.py --figure vertical_profiles_L8
```

Outputs go under `results/presentation/figures/heatrem/approved/`. Both thermal
plot types are retained at L = 8, 10, 12 m. Unsuffixed IDs refer to L = 10 m;
other IDs end in `_L8` or `_L12`. Profiles use actual moving faces at exactly
1, 2, 4, 6, 8 h, without interpolation; dots mark free-surface heights and the
tube layer spans 5.00–11.03 cm.

## Explicit simulations and cache reuse

```sh
python presentation/run.py --plan
python presentation/run.py --figure pool_temperatures
python presentation/run.py --figure vertical_profiles_L8
python presentation/build.py --figure vertical_profiles_L8 --source runs
```

Every completed case saves all standard main CSVs under
`results/presentation/cases/<case-id>/csv/`, plus inputs, metadata, hashes and
conservation audits. An internal reduced `runs.csv` remains for old-cache
compatibility. It is not the complete dataset. `--save-full` optionally saves
all solver arrays as NPZ. Layer CSVs suffice for rebuilding vertical profiles.

Cases are identified by full input, length, model source and environment,
independently of figure/deck name. Thermal L = 8 m stratified and verification
Medium share the approved snapshot. Old verified full NPZ caches can be exported
without rerunning. Reduced-only, altered or interrupted caches are preserved
and refused: choose a new `--output-root` when explicitly ready to rerun.
Physical early stops and failed conservation audits are not successful runs.

## Verification and deferred complete temporal data

| Spatial case | Supply / tube / return cells | Below / tube / above layers |
|---|---|---|
| Coarse | 6/20/6 | 4/1/1 |
| Medium | 12/40/12 | 4/1/1 |
| Fine | 24/80/24 | 8/1/2 |
| Finest comparator | 48/160/48 | 16/1/4 |

Spatial cases use L = 8 m and a nominal 30 s step. Complete CSVs were exported
from their saved arrays. The temporal study uses 30, 15, 7.5 s at fixed Medium
grid. Complete original 15 s and 7.5 s results were unavailable; replacement
long calculations were interrupted at the user's request. Their complete
exports are explicitly deferred. Original temporal reduced data and approved
images are preserved, without labelling the reduced datasets complete.

Temporal error uses an assumed first-order Richardson difference fit: its 2:1
scaling is imposed. Raw observed order and fit residuals are separate diagnostics.
Spatial plots show differences against Finest, not Richardson error estimates;
observed spatial order was unstable. Coarse/Medium changes only the circuit;
later refinements change circuit and pool together. These are numerical
verification studies, distinct from experimental validation.

## Checks

```sh
python presentation/tests/test_verification.py
```

Short-duration checks verify orchestration/export/reuse, not eight-hour
convergence. Approved figures/data are not replaced by exploratory runs.


## Coil inlet and outlet temperatures

The approved `coil_temperatures` figure compares the three existing stratified
cases at L = 8, 10 and 12 m. Blue, red and green identify length; solid/dashed
lines identify inlet/outlet. It reuses the complete shared case CSV exports,
input recipes and run identities already used by thermal figures.

```sh
python presentation/build.py --figure coil_temperatures
```

Selected PNG/SVG assets are in `assets/heat_transfer/`; the reusable source is
`figures/coil_temperatures.py`. No extra simulation, PDF or data copy is needed.


## Outer-wall profile

`python presentation/build.py --figure outer_wall_profile` rebuilds the approved
8 h wall profiles from shared main CSVs, with ONB flags as dots. Both horizontal
reference lines (T_b and T_ONB) use L = 8 m, as in the original supplied figure.
T_b is the tube-layer water temperature. PNG/SVG assets are in `assets/heat_transfer/`.


## Water evaporation

`python presentation/build.py --figure water_evaporation` rebuilds the approved
two-axis plot. Solid blue/red/green curves are rates for stratified L = 8/10/12 m
on the left axis; matching dashed curves are cumulative masses on the right.
The dotted gray curve is cumulative mass for the separate uniform L = 10 m case.
Both zooms cover 4.00–4.10 h, use original saved samples and have corner connections.
The plot reuses existing shared case CSVs. No simulation, new reduced data or
PDF export is needed. Selected PNG/SVG files are in `assets/evaporation/`.


## Surface losses versus coil heat

`python presentation/build.py --figure surface_losses` rebuilds the approved
L = 10 m figure from the shared stratified case, with its legend below the plot.
Evaporation is cooling of the remaining liquid, not total outgoing vapor enthalpy:

```math
\dot Q_{\mathrm{ev,cool}}=\dot m_{\mathrm{ev}}(h_v-h_s),
```

where $h_v$ is the specific enthalpy of the outgoing vapor and $h_s$ the
specific enthalpy of the liquid in the uppermost pool volume.

The light-blue hatched gap is labelled Pool heating, with the same convention
as the supplied energy-partition bar:

```math
\dot Q_{\mathrm{heat}}=\dot Q_p-\dot Q_{\mathrm{ev,cool}}
-\dot Q_{\mathrm{conv}}-\dot Q_{\mathrm{rad}}
=\frac{dE_{\mathrm{pool}}}{dt}+\dot m_{\mathrm{ev}}h_s.
```

It is not an additional atmospheric loss, and it is not the derivative of
energy stored in the remaining variable-mass water inventory. Only its positive
part is hatched; the brief initial negative gap is unfilled. Original physical
power curves are preserved. The L = 8 m percentages from the original partition
bar are not assigned to this L = 10 m figure. PNG/SVG assets are in
`assets/evaporation/`, with source in `figures/surface_losses.py`.


Surface losses are also available as `surface_losses_L8` and
`surface_losses_L12`, with separate PNG/SVG assets and the same approved layout.
The unsuffixed `surface_losses` remains the L = 10 m reference. All three reuse
their existing complete stratified case CSVs. Water evaporation uses uniform
L = 10 m as its gray dotted cumulative-mass reference.


All three surface-loss figures also show the light-gray reverse-hatched band
between coil-to-pool power and the heater-power line (50 kW for these inputs),
labelled **Circuit and wall heating**. It is heater power minus coil-to-pool
power: energy accumulation in the circulating water plus the metal walls, not
wall metal alone and not an atmospheric loss. Only positive storage is hatched;
physical power curves are unchanged. Heater power comes from each case recipe.


## Pool water level

`python presentation/build.py --figure pool_level` rebuilds the approved
comparison of stratified L = 8, 10 and 12 m with uniform L = 10 m. The level
comes directly from saved H_m, converted to centimeters and checked against
the top face in the layer CSV. It includes both temperature-dependent volume
changes and evaporative mass loss, together with displaced tube volume.
PNG/SVG assets are in `assets/evaporation/`; no new simulation is needed.


## ONB active coil length

`python presentation/build.py --figure onb_extent` rebuilds the approved
stratified L = 8, 10 and 12 m comparison from the shared complete main CSVs.
The ordinate is the percentage of coil length with ONB active,
`100 * onb_length_m / L`. Linear segments join the saved samples; no smoothing
or subcell front reconstruction is applied. Plateaus reflect cell activation.
PNG/SVG assets are in `assets/heat_transfer/`; no new simulation is needed.


## Correlation charts

`python presentation/build.py --figure surface_loss_correlations` rebuilds
the approved two-panel surface heat losses and Shah evaporation chart.
`python presentation/build.py --figure wall_to_pool_heat_flux` rebuilds
the approved external heat-transfer chart. Titles are centered, length/wind
colors follow blue/red/green, and the boiling legend says Subcooled boiling.
Original supplied CSV tables are retained in the JSON datasets under
`data/correlations/`, together with the original data-generation scripts.
These are fixed correlation sweeps, not transient cases; no simulations run.
The original tables have not been regenerated against the current model.
PNG/SVG assets are under `assets/correlations/`; no PDFs are exported.


## Outdoor evaporation and solar radiation decks

The two 25 November 2026 decks in `slides/` were built by standalone scripts,
not by `build.py`. They are kept unchanged under `scripts/`, with their inputs
in `data/`, the approved figures in `assets/` and hashes plus verification
notes in each `provenance.json`.

| Deck | Scripts | Inputs | Approved figures |
|---|---|---|---|
| `HEATREM_evaporation_outdoor_pools_2026-11-25.pptx` | `scripts/outdoor_evaporation/` | `data/outdoor_evaporation/inputs/*.xlsx` | `assets/outdoor_evaporation/` (7) |
| `HEATREM_solar_radiation.pptx` | `scripts/solar_radiation/` | `verifica/radiazione_solare/results_summary.csv` | `assets/solar_radiation/` (2) |

The approved PNGs are byte-identical to the images embedded in the decks.
On 30 November 2026 both pipelines were rerun: numbers matched within 1e-9,
figures matched visually (a few pixels of layout from font rendering), and
the rebuilt decks had identical slide text, tables and notes.
Equations are native PowerPoint math; their PNGs are only fallbacks and are
regenerated by the scripts. Extra packages: `pandas`, `openpyxl`,
`python-pptx`, `lxml`. Use `-X utf8` on Windows.

Outdoor evaporation, from the repository root (outputs in the ignored `results/`):

```sh
mkdir -p results/presentation/outdoor_evaporation
python -X utf8 presentation/scripts/outdoor_evaporation/analysis.py presentation/data/outdoor_evaporation/inputs/HEATREM_benchmark_evaporazione.xlsx presentation/data/outdoor_evaporation/inputs/HEATREM_Shah_dataset_pubblicato.xlsx results/presentation/outdoor_evaporation presentation/data/outdoor_evaporation/inputs/HEATREM_BAM_Shah_30_prove.xlsx
python -X utf8 presentation/scripts/outdoor_evaporation/figures.py presentation/data/outdoor_evaporation/inputs/HEATREM_Shah_dataset_pubblicato.xlsx results/presentation/outdoor_evaporation
python -X utf8 presentation/scripts/outdoor_evaporation/eqs.py results/presentation/outdoor_evaporation/eq
python -X utf8 presentation/scripts/outdoor_evaporation/build_tpl.py <HEATREM.pptx template> results/presentation/outdoor_evaporation deck.pptx
```

`build_tpl.py` takes the main `HEATREM.pptx` deck as template; it is not in
the repository. The input workbooks are copies of the files in the research
`Data/` folder as of 25 November 2026.

Solar radiation, run inside an output folder (figures are written there):

```sh
mkdir -p results/presentation/solar_radiation && cd results/presentation/solar_radiation
python -X utf8 ../../../presentation/scripts/solar_radiation/figs.py ../../..
python -X utf8 ../../../presentation/scripts/solar_radiation/build_deck.py ../../../presentation/slides/HEATREM_evaporation_outdoor_pools_2026-11-25.pptx ../../.. deck.pptx
```

The Qiu daily comparison found with these scripts is not used in either deck
and is not included.
