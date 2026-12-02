"""Timing and parallel-throughput benchmark of 8 h TMY runs (2026-12-02).

Usage (from the HEATREM folder):
    .venv/Scripts/python.exe verifica/ambient_study/tmy/benchmark.py GROUP N STAMP POLICY LENGTHS PLOTS
e.g. GROUP=summer_8h_parallel5 N=5 STAMP=2026-08-22T09:00:00+02:00 POLICY=warn LENGTHS=10 PLOTS=0.
Writes results/benchmark_20261202/GROUP.json next to this script.
"""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import time

ROOT = Path(__file__).resolve().parent/'results'/'benchmark_20261202'
REPO = Path(__file__).resolve().parents[3]
os.chdir(REPO)
sys.path.insert(0, str(REPO))

class Memory(C.Structure):
    _fields_ = [('size', W.DWORD), ('load', W.DWORD)] + [
        (name, C.c_ulonglong) for name in
        ('total', 'free', 'paging', 'paging_free', 'virtual', 'virtual_free', 'extended')]

class ProcessMemory(C.Structure):
    _fields_ = [('size', W.DWORD), ('faults', W.DWORD)] + [
        (name, C.c_size_t) for name in
        ('peak', 'current', 'q1', 'q2', 'q3', 'q4', 'paging', 'peak_paging')]

def machine():
    data = Memory()
    data.size = C.sizeof(data)
    if C.windll.kernel32.GlobalMemoryStatusEx(C.byref(data)):
        return [round(data.total/2**30, 2), round(data.free/2**30, 2)]
    return [None, None]

def peak_mib():
    process = C.windll.kernel32.GetCurrentProcess
    process.restype = W.HANDLE
    data = ProcessMemory()
    data.size = C.sizeof(data)
    if C.windll.psapi.GetProcessMemoryInfo(W.HANDLE(process()), C.byref(data), data.size):
        return round(data.peak/2**20, 1)

def worker(out, stamp, policy, lengths, with_plots):
    start = time.perf_counter()
    import main
    from matplotlib.figure import Figure
    main.config.weather_mode = 'hourly'
    main.config.weather_start = stamp
    main.config.duration_h = 8.
    main.config.rain_enabled = False
    main.config.coil_lengths_m = lengths
    main.config.correlation_validity = policy
    main.RESULTS = out
    stages = {'solver': [], 'csv': 0., 'figures': 0., 'savefig': 0., 'png_count': 0}
    original_savefig = Figure.savefig
    def savefig(self, *args, **kwargs):
        t = time.perf_counter()
        result = original_savefig(self, *args, **kwargs)
        stages['savefig'] += time.perf_counter()-t
        stages['png_count'] += 1
        return result
    Figure.savefig = savefig
    original_simulate, original_export, original_plots = main.simulate, main.export, main.plots
    def simulate(*args, **kwargs):
        t, cpu = time.perf_counter(), time.process_time()
        r = original_simulate(*args, **kwargs)
        stages['solver'].append(dict(seconds=time.perf_counter()-t, cpu=time.process_time()-cpu,
            length=r['L'], end_h=r['time_s'][-1]/3600, event=r['event'], rain=float(r['M_rain_kg'][-1]),
            points=len(r['time_s']), warnings=r['warnings'], max_R_E=float(max(abs(r['R_E_J'])))))
        return r
    def export(*args, **kwargs):
        t = time.perf_counter()
        original_export(*args, **kwargs)
        stages['csv'] += time.perf_counter()-t
    def plots(*args, **kwargs):
        if with_plots:
            t = time.perf_counter()
            original_plots(*args, **kwargs)
            stages['figures'] = time.perf_counter()-t
    main.simulate, main.export, main.plots = simulate, export, plots
    stages['imports'] = time.perf_counter()-start
    t = time.perf_counter()
    main.main()
    stages['main'] = time.perf_counter()-t
    stages['total'] = time.perf_counter()-start
    stages['peak_MiB'] = peak_mib()
    stages['png_MiB'] = round(sum(x.stat().st_size for x in out.rglob('*.png'))/2**20, 2)
    (out/'measure.json').write_text(json.dumps(stages, indent=2))

def cpu_snapshot():
    values = [C.c_ulonglong() for _ in range(3)]
    if not C.windll.kernel32.GetSystemTimes(*(C.byref(x) for x in values)):
        return None
    return [x.value for x in values]

def cpu_busy(before, after):
    if before is None or after is None:
        return None
    idle, kernel, user = (end-start for start, end in zip(before, after))
    return round(100*(kernel+user-idle)/(kernel+user), 1)

def batch(group, n, stamp, policy, lengths, with_plots):
    matplotlib_cfg = ROOT/'mpl'
    matplotlib_cfg.mkdir(exist_ok=True)
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
        PYTHONDONTWRITEBYTECODE='1', MPLCONFIGDIR=str(matplotlib_cfg), PYTHONIOENCODING='utf-8')
    duration_h = 8

    jobs = []
    before = machine()
    start_cpu = cpu_snapshot()
    free = before[1]
    t = time.perf_counter()
    for i in range(n):
        out = ROOT/group/str(i+1)
        out.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, __file__, 'worker', str(out), stamp, policy, lengths, with_plots]
        with (out/'run.log').open('wb') as log:
            jobs.append((out, sp.Popen(cmd, stdout=log, stderr=sp.STDOUT, env=env,
                                       creationflags=sp.BELOW_NORMAL_PRIORITY_CLASS)))
    while any(p.poll() is None for _, p in jobs):
        current = machine()[1]
        if current is not None:
            free = min(free, current)
        time.sleep(0.1)
    elapsed = time.perf_counter()-t
    stats = []
    for out, proc in jobs:
        if proc.returncode:
            print((out/'run.log').read_text(encoding='utf-8', errors='replace'))
        else:
            stats.append(json.loads((out/'measure.json').read_text()))
    result = dict(group=group, n=n, stamp=stamp, policy=policy, lengths=lengths, with_plots=with_plots,
        duration_h=duration_h, makespan=elapsed, memory=before, lowest_free_GiB=free, system_cpu_pct=cpu_busy(start_cpu, cpu_snapshot()), stats=stats)
    (ROOT/f'{group}.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result), flush=True)
    if len(stats) != n:
        sys.exit(1)

if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'worker':
        worker(Path(args[1]), args[2], args[3], tuple(map(float,args[4].split(','))), bool(int(args[5])))
    else:
        batch(args[0], int(args[1]), *args[2:])
