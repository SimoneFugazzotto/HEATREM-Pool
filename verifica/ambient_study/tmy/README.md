# Ambient study — TMY year

Every day of the Torino Giardini Reali TMY (`../Meteo/tmy_hourly.csv`) simulated from 09:00 to 17:00 civil time, L = 10 m, rain collection off, `correlation_validity = 'warn'`, pool 20 °C and circuit 30 °C at 09:00. CSV only; figures come from post-processing.

| File | Purpose |
|---|---|
| `run_tmy_year.py` | Parallel, resumable batch of the 365 days (default 5 workers, below-normal priority) |
| `benchmark.py` | Timing and parallel-throughput benchmark used to choose the number of workers |
| `results/` | Outputs (git-ignored): `year_L10m/` and `benchmark_20261202/` |

Run from the HEATREM folder:

```powershell
.\.venv\Scripts\python.exe verifica\ambient_study\tmy\run_tmy_year.py
```

`results/year_L10m/` holds `manifest.json` (settings and commit), `progress.txt`, `summary.csv` (one row per day) and `days/<date>/` with the CSVs, `done.json` or `error.txt`.
