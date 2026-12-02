"""Run every TMY day from 09:00 to 17:00 (civil time) in parallel, CSV only.

Usage (from the HEATREM folder):
    .venv/Scripts/python.exe verifica/ambient_study/tmy/run_tmy_year.py              # 365 days, 5 workers
    .venv/Scripts/python.exe verifica/ambient_study/tmy/run_tmy_year.py --workers 6
    .venv/Scripts/python.exe verifica/ambient_study/tmy/run_tmy_year.py --days 2026-01-20 2026-08-22

Resumable: a day with done.json is skipped, so after a stop just run it again.
Each day: results/year_L10m/days/<date>/ (next to this script) with run.log, CSVs and done.json
(or error.txt).
Progress: progress.txt (one line per finished day) and summary.csv (rebuilt at the end).
"""
import argparse
import csv
import ctypes
import json
import os
from datetime import datetime
from pathlib import Path
import subprocess as sp
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]  # HEATREM repository
sys.path.insert(0, str(ROOT))
WEATHER = (ROOT/'..'/'Meteo'/'tmy_hourly.csv').resolve()
OUT = HERE/'results'/'year_L10m'
START_HOUR, DURATION_H, LENGTH_M = 9, 8.0, 10.0
SETTINGS = dict(weather_mode='hourly', duration_h=DURATION_H, rain_enabled=False,
                coil_lengths_m=(LENGTH_M,), correlation_validity='warn',
                T_p0_C=20.0, T_c0_C=30.0)


def day_stamps():
    """civil_start of the 09:00 row of every day in the TMY file."""
    with WEATHER.open(encoding='utf-8-sig') as source:
        return {row['civil_start'][:10]: row['civil_start'] for row in csv.DictReader(source)
                if datetime.fromisoformat(row['civil_start']).hour == START_HOUR}


def worker(stamp, out):
    """Run one day in this process and write done.json."""
    t0 = time.perf_counter()
    import main
    for name, value in SETTINGS.items():
        setattr(main.config, name, value)
    main.config.weather_start = stamp
    main.RESULTS = out
    main.plots = lambda *args, **kwargs: None  # CSV only; figures come from post-processing
    r = main.main()[0]
    done = dict(stamp=stamp, event=r['event'], end_h=float(r['time_s'][-1]/3600),
                T_p_final_C=float(r['T_p_C'][-1]), T_s_final_C=float(r['T_s_C'][-1]),
                M_ev_kg=float(r['M_ev_kg'][-1]), max_abs_R_E_J=float(max(abs(r['R_E_J']))),
                warnings=r['warnings'], seconds=time.perf_counter()-t0)
    (out/'done.json').write_text(json.dumps(done, indent=2), encoding='utf-8')


def keep_awake(on):
    """Stop Windows from sleeping while the batch runs (display may still turn off)."""
    if os.name == 'nt':
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))


def commit():
    try:
        return sp.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True,
                      text=True).stdout.strip() + (' (dirty)' if sp.run(
                          ['git', 'status', '--porcelain', '--untracked-files=no'], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip() else '')
    except OSError:
        return 'unknown'


def write_summary():
    rows = []
    for day in sorted((OUT/'days').glob('*')):
        if (day/'done.json').exists():
            d = json.loads((day/'done.json').read_text(encoding='utf-8'))
            rows.append(dict(date=day.name, status='done', event=d['event'], end_h=d['end_h'],
                             T_p_final_C=d['T_p_final_C'], T_s_final_C=d['T_s_final_C'],
                             M_ev_kg=d['M_ev_kg'], max_abs_R_E_J=d['max_abs_R_E_J'],
                             seconds=round(d['seconds'], 1), warnings=' | '.join(d['warnings'])))
        elif (day/'error.txt').exists():
            rows.append(dict(date=day.name, status='error',
                             event=(day/'error.txt').read_text(encoding='utf-8').strip()[-300:]))
    if rows:
        fields = ['date', 'status', 'event', 'end_h', 'T_p_final_C', 'T_s_final_C', 'M_ev_kg',
                  'max_abs_R_E_J', 'seconds', 'warnings']
        with (OUT/'summary.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, delimiter=';')
            writer.writeheader()
            writer.writerows(rows)


def batch(workers, selected):
    stamps = day_stamps()
    days = sorted(selected or stamps)
    missing = [d for d in days if d not in stamps]
    if missing:
        raise SystemExit(f'Days not in the TMY: {missing}')
    todo = [d for d in days if not (OUT/'days'/d/'done.json').exists()]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'manifest.json').write_text(json.dumps(dict(
        settings=SETTINGS, start_hour=START_HOUR, weather_csv=str(WEATHER), commit=commit(),
        workers=workers, launched=datetime.now().isoformat(timespec='seconds')), indent=2),
        encoding='utf-8')
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
               PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1',
               MPLCONFIGDIR=str(OUT/'mpl'))
    flags = sp.BELOW_NORMAL_PRIORITY_CLASS if os.name == 'nt' else 0
    print(f'{len(days)} days requested, {len(days)-len(todo)} already done, {len(todo)} to run '
          f'with {workers} workers. Output: {OUT}', flush=True)
    keep_awake(True)
    running, finished, failed, start = {}, 0, 0, time.time()
    try:
        while todo or running:
            while todo and len(running) < workers:
                day = todo.pop(0)
                out = OUT/'days'/day
                out.mkdir(parents=True, exist_ok=True)
                (out/'error.txt').unlink(missing_ok=True)
                log = (out/'run.log').open('wb')
                proc = sp.Popen([sys.executable, __file__, 'worker', stamps[day], str(out)],
                                cwd=ROOT, stdout=log, stderr=sp.STDOUT, env=env, creationflags=flags)
                running[day] = (proc, log)
            time.sleep(1)
            for day, (proc, log) in list(running.items()):
                if proc.poll() is None:
                    continue
                log.close()
                del running[day]
                out = OUT/'days'/day
                if proc.returncode == 0 and (out/'done.json').exists():
                    finished += 1
                    status = json.loads((out/'done.json').read_text(encoding='utf-8'))['event']
                else:
                    failed += 1
                    tail = (out/'run.log').read_text(encoding='utf-8', errors='replace')[-2000:]
                    (out/'error.txt').write_text(tail, encoding='utf-8')
                    status = 'ERROR (see error.txt)'
                elapsed = time.time()-start
                total = finished+failed
                eta = elapsed/total*(len(todo)+len(running))/3600
                line = (f'{datetime.now():%H:%M:%S} {day} {status} | done {finished}, errors {failed},'
                        f' remaining {len(todo)+len(running)} | elapsed {elapsed/3600:.2f} h,'
                        f' ETA {eta:.2f} h')
                print(line, flush=True)
                with (OUT/'progress.txt').open('a', encoding='utf-8') as progress:
                    progress.write(line+'\n')
    except KeyboardInterrupt:
        print('Stopping: terminating running days (they will be rerun next time).', flush=True)
        for proc, log in running.values():
            proc.terminate()
            proc.wait()
            log.close()
    finally:
        keep_awake(False)
        write_summary()
    print(f'Finished: {finished} done, {failed} errors. Summary: {OUT/"summary.csv"}', flush=True)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'worker':
        worker(sys.argv[2], Path(sys.argv[3]))
    else:
        parser = argparse.ArgumentParser(description=__doc__,
                                         formatter_class=argparse.RawDescriptionHelpFormatter)
        parser.add_argument('--workers', type=int, default=5)
        parser.add_argument('--days', nargs='*', help='YYYY-MM-DD (default: all)')
        args = parser.parse_args()
        batch(args.workers, args.days)
