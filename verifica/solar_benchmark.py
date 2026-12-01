"""Compare the nine-band solar source with a linear fit on the TMY summer day."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter
from timeit import repeat
from types import SimpleNamespace

import numpy as np

import config
from correlations import liquid_water, saturation_temperature
from pool import shortwave_heating
from solver import simulate

COIL_LENGTH_M = 10.


def typical_day(path):
    """Select the median-energy day of the summer typical week (17–23 August)."""
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        location = next(reader)
        if location[1] != 'Torino_GiardiniReali' or float(location[8]) != 1:
            raise ValueError('Expected the Torino Giardini Reali EPW in standard time UTC+1')
        for _ in range(7):
            next(reader)
        # EPW hours mark interval ends in standard time; 09:00–17:00 CEST
        # corresponds to 08:00–16:00 standard time, with end hours 9–16.
        days = {day: {} for day in range(17, 24)}
        for row in reader:
            month, day, end_hour = map(int, row[1:4])
            if month == 8 and day in days and 9 <= end_hour <= 16:
                if end_hour in days[day]:
                    raise ValueError(f'Duplicate EPW hour {end_hour} on August {day}')
                days[day][end_hour] = float(row[13])
    if any(len(day) != 8 or any(not 0 <= g < 9999 for g in day.values())
           for day in days.values()):
        raise ValueError('Missing or invalid hourly EPW global horizontal radiation')
    energies = {day: sum(hours.values()) for day, hours in days.items()}
    day = sorted(days, key=energies.get)[len(days)//2]
    return day, np.array([days[day][hour] for hour in range(9, 17)])


def linear_model(c):
    # The lower limit is the minimum reported in the prior 10 m sensitivity runs.
    low = .2639
    # Bound the expansion using the initial mass and the warmest allowed liquid.
    area = c.b_m*c.l_m
    tube_volume = math.pi*c.D_o_m**2/4*COIL_LENGTH_M
    initial_density = liquid_water(c.T_p0_C, c.p_a_Pa).rho
    max_temperature = saturation_temperature(c.p_a_Pa)-c.pool_saturation_margin_K
    minimum_density = liquid_water(max_temperature, c.p_a_Pa).rho
    initial_mass = initial_density*(area*c.H0_m-tube_volume)
    high = (initial_mass/minimum_density+tube_volume)/area
    center = (low+high)/2
    fixed_faces = np.r_[np.linspace(0, c.z_b_m, c.N_b+1), c.z_b_m+c.D_o_m]

    def normalized(depth):
        faces = np.r_[fixed_faces, depth]
        powers, floor = shortwave_heating(faces, 1., 0.)
        return np.r_[powers, floor]

    depths = np.linspace(low, high, 1001)
    targets = np.array([normalized(depth) for depth in depths])
    design = np.column_stack((np.ones_like(depths), depths-center))
    intercept, gradient = np.linalg.lstsq(design, targets, rcond=None)[0]
    fallbacks = 0

    def fit(faces, entering_W, floor_heat_fraction):
        nonlocal fallbacks
        depth = faces[-1]
        if not low <= depth <= high:
            fallbacks += 1
            return shortwave_heating(faces, entering_W, floor_heat_fraction)
        fluxes = entering_W*(intercept + gradient*(depth-center))
        fluxes[0] += floor_heat_fraction*fluxes[-1]
        return fluxes[:-1], fluxes[-1]

    depths_check = (depths[:-1]+depths[1:])/2
    reference = np.array([normalized(depth) for depth in depths_check])
    predicted = intercept + (depths_check[:, None]-center)*gradient
    fit_errors = {
        'range_m': [low, high],
        'max_relative_per_layer': np.max(abs(predicted[:, :-1]/reference[:, :-1]-1), axis=0).tolist(),
        'max_relative_direct_absorption': float(np.max(abs(
            predicted[:, :-1].sum(axis=1)/reference[:, :-1].sum(axis=1)-1))),
        'max_partition_residual': float(np.max(abs(predicted.sum(axis=1)-1))),
    }
    faces = np.r_[fixed_faces, center]
    for name, method in [('nine_band', shortwave_heating), ('linear', fit)]:
        times = repeat(lambda: method(faces, 1., 0.), number=30000, repeat=5)
        fit_errors[f'{name}_microseconds'] = median(times)/30000*1e6
    return fit, fit_errors, lambda: fallbacks


def run(path, out, repeats, selected_cases=None):
    day, hourly = typical_day(path)
    parameters = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    c = SimpleNamespace(**(parameters | dict(pool_model='stratified', duration_h=8.,
                        N_u=1, solar_irradiance_W_m2=float(hourly.mean()),
                        solar_model='spectral', solar_absorptance=None,
                        solar_albedo=.06, solar_floor_heat_fraction=0.)))
    linear, fit_errors, fallbacks = linear_model(c)
    methods = [('nine_band', shortwave_heating), ('linear', linear)]
    cases = [(f'{name}_{forcing}', method, profile) for forcing, profile in
             [('mean', None), ('hourly', hourly)] for name, method in methods]
    if selected_cases is not None:
        cases = [case for case in cases if case[0] in selected_cases]
    records = {key: {'seconds': []} for key, _, _ in cases}
    fields = ['time_s', 'T_s_C', 'T_p_C', 'M_ev_kg', 'H_m', 'Q_solar_W',
              'Q_solar_incident_W', 'E_solar_J', 'R_E_J', 'R_M_kg']
    out.mkdir(parents=True, exist_ok=True)
    metadata = dict(epw_sha256=sha256(path.read_bytes()).hexdigest(), day=[8, day],
                    window='09:00–17:00 CEST', hourly_W_m2=hourly.tolist(),
                    config=vars(c), coil_length_m=COIL_LENGTH_M, optical_fit=fit_errors,
                    cases=records)
    for i in range(repeats):
        ordered_cases = cases if i % 2 == 0 else reversed(cases)
        for name, method, profile in ordered_cases:
            before = fallbacks()
            start = perf_counter()
            result = simulate(COIL_LENGTH_M, c, solar_hourly_W_m2=profile, solar_heating=method)
            elapsed = perf_counter()-start
            if result['event'] != 'DURATION_COMPLETED':
                raise RuntimeError(f"{name} stopped early: {result['event']}")
            record = records[name]
            record['seconds'].append(elapsed)
            record.update(event=result['event'], median_s=median(record['seconds']),
                          max_surface_C=float(np.max(result['T_s_C'])),
                          final_surface_C=float(result['T_s_C'][-1]),
                          final_mean_water_C=float(result['T_p_C'][-1]),
                          min_level_cm=float(100*np.min(result['H_m'])),
                          evaporated_kg=float(result['M_ev_kg'][-1]),
                          absorbed_MJ=float(result['E_solar_J'][-1]/1e6),
                          max_energy_residual_J=float(np.max(abs(result['R_E_J']))),
                          max_mass_residual_kg=float(np.max(abs(result['R_M_kg']))),
                          solver_evaluations=int(result['n_evaluations']),
                          optical_fallbacks=fallbacks()-before)
            if i == 0:
                np.savetxt(out/f'{name}.csv', np.column_stack([result[field] for field in fields]),
                           delimiter=',', header=','.join(fields), comments='')
            (out/'summary.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
            print(f'{name} #{i+1}: {elapsed:.3f} s, {record["max_surface_C"]:.6f} C', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('epw', type=Path)
    cli.add_argument('--out', type=Path, default=Path('results/solar_benchmark'))
    cli.add_argument('--repeats', type=int, default=3)
    cli.add_argument('--cases', nargs='+', choices=('nine_band_mean', 'nine_band_hourly',
                                                    'linear_mean', 'linear_hourly'))
    args = cli.parse_args()
    if args.repeats < 1:
        cli.error('--repeats must be at least one')
    run(args.epw, args.out, args.repeats, args.cases)
