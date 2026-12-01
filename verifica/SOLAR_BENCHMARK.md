# Solar source and hourly forcing benchmark

The benchmark crosses two solar source models with two time profiles. The pool remains stratified with six layers, starts at 0.30 m, and uses the 10 m coil and the non-solar inputs in `config.py`. The effective shortwave albedo is fixed at 0.06 in all four cases. The floor heat return is zero, as in the reference case. The benchmark holds air temperature, humidity, wind and longwave forcing fixed to isolate the solar changes.

- Solar models. Use the existing nine-band calculation or a linear least-squares fit of the normalized power for each layer and the floor versus water depth. The fit is specific to this geometry. Its lower limit of 0.2639 m is the lowest level reported in the previous solar sensitivity runs. The upper limit follows from expanding the initial water mass to the warmest liquid temperature allowed by the pool's saturation margin. Outside that interval the benchmark calls the nine-band function and records the number of fallbacks.
- Time profiles. Use eight consecutive hourly averages of global horizontal shortwave or their arithmetic mean on the same eight-hour window. The two profiles deliver equal incident energy. The stratified integrator splits time steps at hourly boundaries and uses the preceding interval's forcing up to each boundary. Exported instantaneous power on the boundary uses the new interval's forcing.
- Weather. The Torino Giardini Reali TMY is constructed from ARPA Piemonte data covering 2014–2023. Select the median day by incident solar energy in the file's typical summer week (17–23 August), over the original 09:00–17:00 operating interval in summer civil time. The EPW uses standard time, so the eight rows end at hours 9–16 in the file. The selected day is 18 August, with 4.092 kWh/m², or 511.5 W/m² averaged over eight hours.
- Timing. The runner defaults to three sequential passes through the four cases, reversing case order on the second pass. It reports the median wall time for `simulate()` and times the two source functions separately. Fitting, weather extraction and result export are outside the simulation timing. The initial comparison reported one full transient per case after widening the fit interval to accommodate water expansion.

The 0.06 albedo is a conventional constant over open water for this controlled comparison. Hsu et al. describe its use as a constant in climate models. ECMWF uses 0.06 for the diffuse component over open water. [Hsu et al., 2021, § 7](https://doi.org/10.1029/2020MS002131) · [ECMWF physical processes](https://www.ecmwf.int/sites/default/files/2023-06/Part-IV-Physical-Processes.pdf)

Run from the repository root in the HEATREM Python environment. The output folder holds one time series per case and a JSON summary with inputs, timings and numerical diagnostics.

```sh
python -m verifica.solar_benchmark path/to/TMY_TORINOGIARDINIREALI.epw
```

[Torino EPW data and provenance](https://zenodo.org/records/14905721) · [EnergyPlus EPW field definitions](https://energyplus.net/assets/nrel_custom/pdfs/pdfs_v24.2.0/AuxiliaryPrograms.pdf)
