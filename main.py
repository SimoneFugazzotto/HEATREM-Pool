"""Run this file to read config.py and save CSVs and plots in separate folders."""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import config
from solver import simulate

# Separate mixed-convection options and wind speeds to preserve comparisons.
CASE = f'{config.mixed_convection_model}_wind{config.u_m_s:g}ms'.replace('.', 'p')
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
        'Q_v_kW': r['Q_v_W']/1000,
        'Q_conv_kW': r['Q_conv_W']/1000,
        'Q_rad_kW': r['Q_rad_W']/1000,
        'E_conv_MJ': r['E_conv_J']/1e6,
        'E_rad_MJ': r['E_rad_J']/1e6,
        'h_n_W_m2K': r['h_n_W_m2K'],
        'h_f_W_m2K': r['h_f_W_m2K'],
        'h0_W_m2K': r['h0_W_m2K'],
        'h_eff_W_m2K': r['h_eff_W_m2K'],
        'phi': r['phi'], 'F_A': r['F_A'],
        'Ra_n': r['Ra_n'], 'Re_f': r['Re_f'],
        'mixed_convection_model': [r['mixed_convection_model']]*len(r['time_s']),
        'u_m_s': [r['u_m_s']]*len(r['time_s']),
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


def plots(runs, folder=RESULTS/'images'):
    """Compare coil lengths and plot temperatures along each tube."""
    folder.mkdir(parents=True, exist_ok=True)
    # One plot per quantity, with coil lengths overlaid.
    for key, scale, label, name in [
        ('T_p_C', 1, 'Pool mean enthalpy temperature [°C]', 'pool_temperature'),
        ('T_s_C', 1, 'Water-surface temperature [°C]', 'surface_temperature'),
        ('Q_p_W', 0.001, 'Heat rate into the pool [kW]', 'pool_power'),
        ('Q_w_storage_W', 0.001, 'Wall thermal storage rate [kW]', 'wall_storage'),
        ('Q_conv_W', 0.001, 'Outgoing convective power [kW]', 'surface_convection'),
        ('Q_rad_W', 0.001, 'Outgoing radiative power [kW]', 'surface_radiation'),
        ('M_ev_kg', 1, 'Evaporated mass [kg]', 'evaporated_mass'),
        ('H_m', 100, 'Pool water level [cm]', 'pool_level'),
        ('onb_length_m', 1, 'Length in subcooled boiling [m]', 'onb_length'),
        ('R_E_J', 1, 'Energy-balance residual [J]', 'energy_balance')]:
        fig, ax = plt.subplots(figsize=(9, 5))
        for r in runs:
            ax.plot(r['time_s']/3600, r[key]*scale, label=f'L = {r["L"]:g} m')
            if r['event'] != 'DURATION_COMPLETED':
                # The X distinguishes a terminal event from completion of the requested duration.
                ax.plot(r['time_s'][-1]/3600, r[key][-1]*scale, 'x', ms=9)
        ax.set(xlabel='Time [h]', ylabel=label)
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(folder/f'{name}.png', dpi=160)
        plt.close(fig)
    for r in runs:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        for key, label in [('inlet_C', 'Coil inlet'),
                              ('outlet_C', 'Coil outlet'), ('T_p_C', 'Pool')]:
            axes[0].plot(r['time_s']/3600, r[key], label=label)
        for key, label in [('T_coil_C', 'Fluid'),
                              ('T_w_i_C', 'Inner wall'),
                              ('T_w_o_C', 'Outer wall')]:
            axes[1].plot(r['x_m'], r[key][:, -1], label=label)
        axes[0].set(xlabel='Time [h]', ylabel='Temperature [°C]')
        axes[1].set(xlabel='Coil coordinate [m]', ylabel='Final temperature [°C]')
        for ax in axes:
            ax.grid(alpha=0.25)
            ax.legend()
        fig.suptitle(f'L = {r["L"]:g} m — {r["event"]}')
        fig.tight_layout()
        fig.savefig(folder/f'coil_L{r["L"]:g}m.png', dpi=160)
        plt.close(fig)
    for r in runs:
        fig, axes = plt.subplots(1,2,figsize=(12,4.5))
        for values, label in [(r['T_p_C'],'Enthalpy mean'),
                              (r['T_s_C'],'Surface'),
                              (r['T_b_C'],'Tube band'),
                              (r['T_layers_C'][0],'Bottom layer')]:
            axes[0].plot(r['time_s']/3600,values,label=label)
        for j in np.unique(np.linspace(0,len(r['time_s'])-1,5,dtype=int)):
            z=(r['z_faces_m'][:-1,j]+r['z_faces_m'][1:,j])/2
            # Values are volume averages: draw the full height of each cell up to
            # the surface, including cases with only one volume above the tube band.
            line,=axes[1].plot(np.repeat(r['T_layers_C'][:,j],2),
                               np.repeat(r['z_faces_m'][:,j],2)[1:-1]*100,
                               label=f'{r["time_s"][j]/3600:.2f} h')
            axes[1].plot(r['T_layers_C'][:,j],z*100,'o',ms=3,color=line.get_color())
        axes[0].set(xlabel='Time [h]',ylabel='Water temperature [°C]')
        axes[1].set(xlabel='Water temperature [°C]',ylabel='Elevation above floor [cm]')
        for ax in axes:
            ax.grid(alpha=.25)
            ax.legend()
        fig.suptitle(f'Pool {r["pool_model"]} — L = {r["L"]:g} m')
        fig.tight_layout()
        fig.savefig(folder/f'layers_L{r["L"]:g}m.png',dpi=160)
        plt.close(fig)


def main():
    """Read configured cases, run simulations and save CSVs and figures."""
    runs = []
    RESULTS.mkdir(parents=True, exist_ok=True)
    parameters = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    (RESULTS/'input.json').write_text(json.dumps(parameters, indent=2), encoding='utf-8')
    print(f'Convection: {config.mixed_convection_model}; wind: {config.u_m_s:g} m/s')
    print(f'Pool: {getattr(config,"pool_model","uniform")}')
    # Run an independent simulation for each configured coil length.
    for L in config.coil_lengths_m:
        print(f'L = {L:g} m: simulating {config.duration_h:g} hours...', flush=True)
        r = simulate(L)
        # Export each case immediately and retain it for comparison plots.
        export(r)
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
    plots(runs)
    print('Results:', RESULTS)
    return runs


if __name__ == '__main__':
    main()
