"""HEATREM reduced-order solar sensitivity, Python port of the original study.

Run: python verifica/radiazione_solare/solar_sensitivity.py
Only the standard library is required. The coil power is prescribed from
baseline_L12.csv; the coupled circuit/coil solver is not executed.
"""
import argparse
import csv
import math
from bisect import bisect_left
from pathlib import Path
from time import perf_counter

AREA = 8.0
CP = 4185.0
V_FIXED = [0.1] * 4 + [AREA * 0.0603 - math.pi * 0.0603**2 / 4 * 12]
P = 101325.0


def rho(t):
    return 1000 * (1 - (t + 288.9414) / (508929.2 * (t + 68.12963)) * (t - 3.9863)**2)


def ps(t):
    return 611.21 * math.exp((18.678 - t / 234.5) * t / (257.14 + t))


PVA = 0.5 * ps(20)


def evaporation(t):
    pv = ps(t)
    rs = (P - pv) / (287.05 * (t + 273.15))
    ra = (P - PVA) / (287.05 * 293.15)
    natural = 35 * rs * max(0, ra - rs)**(1/3) * max(0, 0.621945 * (pv / (P - pv) - PVA / (P - PVA)))
    forced = 5e-5 * max(0, pv - PVA)
    return AREA / 3600 * max(natural, forced)


def geometry(t, mass):
    m = [v * rho(x) for v, x in zip(V_FIXED, t)]
    m.append(mass - sum(m))
    upper_volume = m[5] / rho(t[5])
    return m, 0.1103 + upper_volume / AREA, V_FIXED + [upper_volume]


def weights(mode, volumes):
    uniform = [v / sum(volumes) for v in volumes]
    if mode == 'uniform':
        return uniform
    if mode == 'surface':
        return [0, 0, 0, 0, 0, 1]
    if mode == 'half':
        return [0.5 * v + (0.5 if j == 5 else 0) for j, v in enumerate(uniform)]
    if mode == 'bottom':
        return [1, 0, 0, 0, 0, 0]
    raise ValueError(mode)


def simulate(data, G, alpha, mode, dt=2):
    m0 = data[0]['M_p_kg']
    series = sorted((d['T_s_C'], d['Q_conv_kW'] * 1000,
                     d['m_dot_ev_kg_h'] / 3600 / evaporation(d['T_s_C'])) for d in data)
    ts_grid = [x[0] for x in series]

    def interp(t, col):
        if t <= ts_grid[0]:
            return series[0][col]
        if t >= ts_grid[-1]:
            value = series[-1][col]
            return value * ((t - 20) / (ts_grid[-1] - 20))**1.1 if col == 1 else value
        hi = bisect_left(ts_grid, t)
        a, b = series[hi-1], series[hi]
        return a[col] + (b[col] - a[col]) * (t - a[0]) / (b[0] - a[0])

    t, mass = [20.0] * 6, m0
    q_solar = AREA * G * alpha
    history = []
    for time in range(0, 28800, dt):
        m, height, volumes = geometry(t, mass)
        if time % 120 == 0:
            history.append([time, *t, m0 - mass, height * 100])
        h = [0.0125] * 4 + [0.0603, height - 0.1103]
        i = min(len(data) - 2, time // 120)
        w = (time - data[i]['time_s']) / 120
        q_p = 1000 * (data[i]['Q_p_kW'] * (1-w) + data[i+1]['Q_p_kW'] * w)
        s = [0.0] * 6
        s[4] = q_p
        ts = t[5]
        me = evaporation(ts) * interp(ts, 2)
        latent = 2501000 - 2361 * ts
        s[5] -= me * latent + interp(ts, 1) + 0.96 * 5.670374419e-8 * AREA * ((ts + 273.15)**4 - 293.15**4)
        for j, f in enumerate(weights(mode, volumes)):
            s[j] += q_solar * f
        for j in range(5):
            k = 0.598 + 0.0013 * ((t[j] + t[j+1]) / 2 - 20)
            flux = AREA * k * (t[j] - t[j+1]) / ((h[j] + h[j+1]) / 2)
            s[j] -= flux
            s[j+1] += flux
        nxt = [x + dt * q / (CP * mj) for x, q, mj in zip(t, s, m)]
        new_mass = mass - me * dt
        nm, _, _ = geometry(nxt, new_mass)
        accum = 0.0
        for j in range(5):
            accum += nm[j] - m[j]
            f = -accum / dt
            if f > 0:
                nxt[j+1] += dt * f * (t[j] - t[j+1]) / nm[j+1]
            else:
                nxt[j] += dt * (-f) * (t[j+1] - t[j]) / nm[j]
        # Merge contiguous thermally inverted layers by mass-weighted temperature.
        groups = []
        for j in range(6):
            groups.append(([j], nm[j], nm[j] * nxt[j]))
            while len(groups) > 1:
                a, b = groups[-2:]
                if a[2] / a[1] <= b[2] / b[1]:
                    break
                groups[-2:] = [(a[0] + b[0], a[1] + b[1], a[2] + b[2])]
        for ids, gm, ge in groups:
            for j in ids:
                nxt[j] = ge / gm
        t, mass = nxt, new_mass
    m, height, _ = geometry(t, mass)
    history.append([28800, *t, m0 - mass, height * 100])
    case = [G, alpha, mode, dt]
    summary = case + [sum(x * mj for x, mj in zip(t, m)) / mass, t[5], t[0], m0-mass, height*100]
    return summary, [case + row for row in history]


SUMMARY = 'G_W_m2,alpha,mode,dt_s,T_mean_C,T_surface_C,T_bottom_C,evaporated_kg,level_cm'
HISTORY = 'G_W_m2,alpha,mode,dt_s,time_s,T_layer1_C,T_layer2_C,T_layer3_C,T_layer4_C,T_layer5_C,T_layer6_C,evaporated_kg,level_cm'


def cases():
    yield 0, 0.85, 'uniform', 2
    for g in (200, 400, 800):
        for mode in ('uniform', 'surface', 'half', 'bottom'):
            yield g, 0.85, mode, 2
    for a in (0.6, 1.0):
        for mode in ('uniform', 'surface'):
            yield 400, a, mode, 2
    for mode in ('uniform', 'surface'):
        yield 400, 0.85, mode, 1


def write_csv(path, header, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        f.write(header + '\n')
        for row in rows:
            f.write(','.join(v if isinstance(v, str) else f'{v:.8f}' for v in row) + '\n')


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', nargs='?', type=Path, default=here / 'baseline_L12.csv')
    parser.add_argument('output', nargs='?', type=Path, default=here)
    args = parser.parse_args()
    with args.baseline.open(encoding='utf-8-sig', newline='') as f:
        data = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f, delimiter=';')]
    if len(data) != 241 or any(d['time_s'] != i * 120 for i, d in enumerate(data)):
        raise ValueError('Expected 241 baseline samples, every 120 s from 0 to 28800 s.')
    summaries, histories = [], []
    start = perf_counter()
    for case in cases():
        summary, history = simulate(data, *case)
        summaries.append(summary)
        histories.extend(history)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / 'results_summary.csv', SUMMARY, summaries)
    write_csv(args.output / 'results_transients.csv', HISTORY, histories)
    print(f'Completed {len(summaries)} cases, {len(histories)} time samples in {perf_counter()-start:.3f} s')


if __name__ == '__main__':
    main()
