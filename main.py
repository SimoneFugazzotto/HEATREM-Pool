"""Run this file to read config.py and save CSVs and plots in separate folders."""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import config
from correlations import evaporation_model
from solver import AMBIENT_FIELDS, shortwave_model, simulate
from heatrem_style import PLOT_STYLE
from run_plots import draw as draw_run_plots
from weather import civil_time, read_hourly_weather

# Keep results separate for different evaporation, convection and wind inputs.
CASE = f'{config.mixed_convection_model}_wind{config.u_m_s:g}ms'.replace('.', 'p')
CASE += f'_evap-{evaporation_model(config)}'
if config.solar_irradiance_W_m2 > 0:
    solar_case = (f'_solar-{config.solar_irradiance_W_m2:g}'
                  f'_albedo-{config.solar_albedo:g}_floor-{config.solar_floor_heat_fraction:g}')
    solar_model = shortwave_model(config)
    if solar_model in ('volumetric', 'hybrid', 'bottom'):
        solar_case += f'_{solar_model}'
    if solar_model != 'spectral':
        solar_case += f'_eta-{config.solar_absorptance:.12g}'
    CASE += solar_case.replace('.', 'p')
RESULTS = Path(__file__).resolve().parent/'results'/'atmospheric_exchange'/CASE
if getattr(config, 'pool_model', 'uniform') == 'stratified':
    N_p = config.N_b+1+config.N_u
    GRID = f'layers{N_p}_step{min(config.dt_strat_max_s, config.dt_max_s):g}s'
    RESULTS = Path(__file__).resolve().parent/'results'/'stratification'/GRID/CASE


def write_csv(path, columns):
    """Write ordered name-to-vector columns with the existing semicolon delimiter."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(columns)
        writer.writerows(zip(*columns.values()))


def export(r, folder=RESULTS/'csv'):
    """Save time histories, coil profiles and pool-volume temperatures."""
    # r contains the result for one coil length, returned by simulate.
    tag = f'L{r["L"]:g}m'.replace('.', 'p')
    # Convert export units only; computations retain SI units.
    write_csv(folder/f'transient_{tag}.csv', {
        'time_s': r['time_s'], 'time_h': r['time_s']/3600,
        'T_p_C': r['T_p_C'], 'H_cm': r['H_m']*100,
        'T_s_C': r['T_s_C'], 'T_b_C': r['T_b_C'],
        'T_bottom_C': r['T_layers_C'][0],
        'pool_model': [r['pool_model']]*len(r['time_s']),
        'M_p_kg': r['M_p_kg'], 'M_ev_kg': r['M_ev_kg'],
        'T_inlet_C': r['inlet_C'], 'T_outlet_C': r['outlet_C'],
        'Q_p_kW': r['Q_p_W']/1000, 'Q_i_kW': r['Q_i_W']/1000,
        'Q_w_storage_kW': r['Q_w_storage_W']/1000,
        'E_w_MJ': r['E_w_J']/1e6, 'E_v_MJ': r['E_v_J']/1e6,
        'm_dot_ev_kg_h': r['m_dot_ev_kg_s']*3600,
        'rain_mm_h': r['rain_mm_h'],
        'm_dot_rain_kg_h': r['m_dot_rain_kg_s']*3600,
        'M_rain_kg': r['M_rain_kg'],
        'Q_rain_kW': r['Q_rain_W']/1000,
        'E_rain_MJ': r['E_rain_J']/1e6,
        'evaporation_model': [r.get('evaporation_model', 'shah')]*len(r['time_s']),
        'Q_v_kW': r['Q_v_W']/1000,
        'Q_conv_kW': r['Q_conv_W']/1000,
        'Q_rad_kW': r['Q_rad_W']/1000,
        'E_conv_MJ': r['E_conv_J']/1e6,
        'E_rad_MJ': r['E_rad_J']/1e6,
        'Q_solar_kW': r['Q_solar_W']/1000,
        'Q_solar_incident_kW': r['Q_solar_incident_W']/1000,
        'Q_solar_reflected_kW': r['Q_solar_reflected_W']/1000,
        'Q_solar_floor_kW': r['Q_solar_floor_W']/1000,
        'Q_solar_floor_return_kW': r['Q_solar_floor_return_W']/1000,
        'E_solar_MJ': r['E_solar_J']/1e6,
        'h_n_W_m2K': r['h_n_W_m2K'],
        'h_f_W_m2K': r['h_f_W_m2K'],
        'h0_W_m2K': r['h0_W_m2K'],
        'h_eff_W_m2K': r['h_eff_W_m2K'],
        'phi': r['phi'], 'F_A': r['F_A'],
        'Ra_n': r['Ra_n'], 'Re_f': r['Re_f'],
        'mixed_convection_model': [r['mixed_convection_model']]*len(r['time_s']),
        **r['weather'],
        'p_ext_Pa': r['p_ext_Pa'],
        'T_w_i_max_C': r['T_w_i_C'].max(axis=0),
        'T_w_o_max_C': r['T_w_o_C'].max(axis=0),
        'onb_length_m': r['onb_length_m'], 'T_ONB_C': r['T_ONB_C'],
        'extra_boiling_kW': r['extra_W_m'].sum(axis=0)*(r['L']/len(r['x_m']))/1000,
        'chi_CHF': r['chi_CHF'], 'R_E_J': r['R_E_J'],
        'R_M_kg': r['R_M_kg'],
        'simulation_status': [r['event']]*len(r['time_s'])})
    write_csv(folder/f'final_coil_profile_{tag}.csv', {
        'x_m': r['x_m'], 'T_c_C': r['T_coil_C'][:, -1],
        'T_w_i_C': r['T_w_i_C'][:, -1],
        'T_w_o_C': r['T_w_o_C'][:, -1],
        'q_line_W_m': r['q_line_W_m'][:, -1],
        'branch_0_convection_1_subcooled': r['onb_active'][:, -1].astype(int),
        'extra_boiling_W_m': r['extra_W_m'][:, -1]})
    n, nt = r['T_layers_C'].shape
    write_csv(folder/f'layers_{tag}.csv', {
        'time_s': np.repeat(r['time_s'], n), 'layer_from_bottom': np.tile(np.arange(1,n+1),nt),
        'z_lower_m': r['z_faces_m'][:-1].T.ravel(),
        'z_upper_m': r['z_faces_m'][1:].T.ravel(),
        'T_C': r['T_layers_C'].T.ravel(),
        'mass_kg': r['M_layers_kg'].T.ravel(),
        'h_J_kg': r['h_layers_Jkg'].T.ravel(),
        'Q_solar_W': r['Q_solar_layers_W'].T.ravel(),
    })
    write_csv(folder/f'final_pool_profile_{tag}.csv', {
        'layer_from_bottom': np.arange(1,n+1),
        'z_lower_m': r['z_faces_m'][:-1,-1],
        'z_upper_m': r['z_faces_m'][1:,-1],
        'T_C': r['T_layers_C'][:,-1], 'mass_kg': r['M_layers_kg'][:,-1],
    })
    if n > 1:
        # Interface fluxes are positive upward and averaged over the last implicit step.
        write_csv(folder/f'interfaces_{tag}.csv', {
            'time_s': np.repeat(r['time_s'], n-1),
            'interface_from_bottom': np.tile(np.arange(1,n),nt),
            'z_m': r['z_faces_m'][1:-1].T.ravel(),
            'F_relative_kg_s': r['F_kg_s'].T.ravel(),
            'Phi_cond_W': r['Phi_cond_W'].T.ravel(),
            'Phi_mix_W': r['Phi_mix_W'].T.ravel(),
        })


def plots(runs, folder=RESULTS/'images', *, weather_rows=None):
    """Draw ordinary run results with the shared HEATREM palette."""
    with plt.rc_context(PLOT_STYLE):
        _plots(runs, folder, weather_rows=weather_rows)


def _plots(runs, folder, *, weather_rows=None):
    """Draw supplied ordinary results; never calculate additional cases."""
    draw_run_plots(runs, folder, config, weather_rows=weather_rows)


def main():
    """Read configured cases, run simulations and save CSVs and figures."""
    runs = []
    mode = getattr(config, 'weather_mode', 'constant')
    if mode not in ('constant', 'hourly'):
        raise ValueError('weather_mode: choose constant or hourly')
    folder = RESULTS
    options = {}
    weather = None
    rain_enabled = getattr(config, 'rain_enabled', False)
    parameters = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    if mode == 'hourly':
        if getattr(config, 'pool_model', 'uniform') != 'stratified':
            raise ValueError('Hourly weather requires the stratified pool')
        weather_path = (Path(__file__).resolve().parent/Path(config.weather_csv)).resolve()
        weather = read_hourly_weather(weather_path, config.weather_start, config.duration_h,
                                      include_rain=rain_enabled)
        options = dict(ambient_hourly={name: [row[name] for row in weather]
                                       for name in AMBIENT_FIELDS},
                       solar_hourly_W_m2=[row['solar_irradiance_W_m2'] for row in weather])
        if rain_enabled:
            options['rain_hourly_mm_h'] = [row['rain_mm_h'] for row in weather]
        first = civil_time(weather[0]['civil_start'])
        folder = RESULTS/'hourly'/f'{weather_path.stem}_{first:%Y%m%dT%H%M%z}'
        parameters['weather_csv'] = str(weather_path)
        parameters['weather_rows'] = weather
        print(f'Convection: {config.mixed_convection_model}; hourly weather from {first.isoformat()}')
    else:
        print(f'Convection: {config.mixed_convection_model}; wind: {config.u_m_s:g} m/s')
    if rain_enabled:
        folder /= 'rain'
        print('Rain collection enabled')
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'input.json').write_text(json.dumps(parameters, indent=2), encoding='utf-8')
    print(f'Evaporation: {evaporation_model(config)}')
    if mode == 'hourly' or config.solar_irradiance_W_m2 > 0:
        if mode == 'constant':
            print(f'Incident solar irradiance: {config.solar_irradiance_W_m2:g} W/m2')
        print(f'Solar model: {shortwave_model(config)}')
    print(f'Pool: {getattr(config,"pool_model","uniform")}')
    print(f'Correlation validity: {config.correlation_validity}')
    # Run an independent simulation for each configured coil length.
    for L in config.coil_lengths_m:
        print(f'L = {L:g} m: simulating {config.duration_h:g} hours...', flush=True)
        r = simulate(L, **options)
        # Export each case immediately and retain it for comparison plots.
        export(r, folder/'csv')
        runs.append(r)
        print(f'  {r["event"]} at {r["time_s"][-1]/3600:.3f} h; '
              f'pool {r["T_p_C"][-1]:.3f} °C; '
              f'surface {r["T_s_C"][-1]:.3f} °C; '
              f'evaporated {r["M_ev_kg"][-1]:.3f} kg; '
              f'Qconv {r["Q_conv_W"][-1]/1000:.3f} kW; '
              f'Qrad {r["Q_rad_W"][-1]/1000:.3f} kW; '
              f'max R_E {np.max(abs(r["R_E_J"])):.1f} J', flush=True)
        for warning in r['warnings']:
            print('  Warning:', warning)
    # Overlay results from different lengths after all runs finish.
    plots(runs, folder/'images', weather_rows=weather)
    print('Results:', folder)
    return runs


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
