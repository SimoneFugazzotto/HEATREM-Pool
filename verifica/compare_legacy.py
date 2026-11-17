"""Historical reorganization comparison predating atmospheric exchange.

For current physics use python verifica/atmospheric_exchange.py.
Run both versions in separate processes to avoid module-name conflicts.
This verification script is not imported by the model."""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys
import time
import numpy as np

CURRENT_ROOT = Path(__file__).resolve().parents[1]
LEGACY_ROOT = CURRENT_ROOT/'archivio'/'versione_precedente'
if not (LEGACY_ROOT/'solver.py').is_file():
    raise FileNotFoundError('Previous version missing from archivio/versione_precedente')
OUT = CURRENT_ROOT/'results'/'confronto'

# Rewrite-equivalence tolerances, distinct from experimental uncertainty.
TOLERANCES = {
    'T_p_C': 0.01, 'T_c_C': 0.05,
    'T_w_i_C': 0.05, 'T_w_o_C': 0.05,
    'M_ev_kg': 0.05, 'M_p_kg': 0.05, 'H_m': 0.00002,
    'Q_p_W': 100.0, 'Q_i_W': 100.0,
    'E_w_J': 500.0, 'E_v_J': 20000.0,
}


def original_fingerprint():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(LEGACY_ROOT.glob('*.py'))}


def run(version, L):
    sys.path.insert(0, str(LEGACY_ROOT if version == 'originale' else CURRENT_ROOT))
    import config
    if version == 'originale':
        from dataclasses import asdict
        from properties import IAPWSWater
        from solver import LoopSimulator
        c = config.CFG
        # The historical simple model preserves this specific physical setup.
        assert c.usa_evaporazione_shah and c.usa_boiling_esterno
        assert not c.usa_convezione_aria and not c.usa_irraggiamento
        assert c.modello_onb == 'bergles_rohsenow'
        assert c.temperatura_iniziale_parete_C is None
        assert c.stop_bifase_interno and c.stop_limite_shah and c.stop_superamento_bordo
        parameters = asdict(c)
        r = LoopSimulator(c, L, IAPWSWater()).run()
        data = dict(time_s=r.t_s, T_p_C=r.pool_T, T_c_C=r.t_pipe,
                    T_w_i_C=r.coil_Tw_i_C, T_w_o_C=r.coil_Tw_o_C,
                    M_ev_kg=r.evap_mass, M_p_kg=r.pool_M,
                    H_m=r.pool_level_m, Q_p_W=r.q_pool_W,
                    Q_i_W=r.q_fluid_to_wall_W, Q_w_storage_W=r.wall_accumulation_rate_W,
                    E_w_J=r.wall_stored_energy_J, E_v_J=r.cumulative_evap_energy_J,
                    R_E_J=r.energy_residual_J, onb_length_m=r.onb_length_m,
                    onb_active=r.coil_regime, q_line_W_m=r.coil_q_W_m,
                    extra_W_m=r.coil_boiling_extra_W_m, event=r.event_name,
                    L=L, inlet_C=r.t_pipe[r.geometry_info['indice_ingresso_coil']],
                    outlet_C=r.t_pipe[r.geometry_info['indice_uscita_coil']])
    else:
        from solver import simulate
        from main import export
        parameters = {k: v for k, v in vars(config).items() if not k.startswith('_')}
        data = simulate(L)
        export(data)
        data.pop('warnings')
    np.savez_compressed(OUT/f'{version}_L{L:g}.npz', **data)
    (OUT/f'input_{version}.json').write_text(json.dumps(parameters, indent=2), encoding='utf-8')
    print(f'{version} L={L:g}: {data["event"]}; '
          f'T_b={data["T_p_C"][-1]:.9f} C; '
          f'max R_E={np.max(abs(data["R_E_J"])):.6f} J', flush=True)


def compare():
    sys.path.insert(0, str(CURRENT_ROOT))
    import config
    from main import plots
    OUT.mkdir(parents=True, exist_ok=True)
    before = original_fingerprint()
    (OUT/'impronta_originale_prima.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
    start = time.perf_counter()
    for L in config.coil_lengths_m:
        jobs = []
        for version in ('originale', 'semplice'):
            log = (OUT/f'{version}_L{L:g}.log').open('w', encoding='utf-8')
            p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), version, str(L)],
                                 stdout=log, stderr=subprocess.STDOUT)
            jobs.append((p, log, version))
        print(f'Started comparison L={L:g} m, duration {config.duration_h:g} h', flush=True)
        for p, log, version in jobs:
            code = p.wait()
            log.close()
            if code:
                raise RuntimeError(f'{version} L={L:g} failed: see results/confronto/*.log')
            print((OUT/f'{version}_L{L:g}.log').read_text(encoding='utf-8'), end='', flush=True)
    input_old = json.loads((OUT/'input_originale.json').read_text(encoding='utf-8'))
    input_new = json.loads((OUT/'input_semplice.json').read_text(encoding='utf-8'))
    assert all(input_old[k] == v for k, v in input_new.items()), 'Physical/numerical inputs differ'
    after = original_fingerprint()
    assert before == after, 'Original source changed during comparison'
    rows, summary, runs, success = [], [], [], True
    for L in config.coil_lengths_m:
        with np.load(OUT/f'originale_L{L:g}.npz') as f:
            a = dict(f)
        with np.load(OUT/f'semplice_L{L:g}.npz') as f:
            b = dict(f)
        runs.append(b)
        same_times = np.array_equal(a['time_s'], b['time_s'])
        same_event = str(a['event']) == str(b['event'])
        success &= same_times and same_event
        if not same_times:
            raise AssertionError('Different times: pointwise comparison is not applicable')
        for key, tol in TOLERANCES.items():
            err = float(np.max(abs(a[key]-b[key])))
            ok = err <= tol
            success &= ok
            rows.append(dict(L_m=L, quantity=key, max_absolute_difference=err,
                              tolerance=tol, outcome='OK' if ok else 'REVIEW_REQUIRED'))
        input_energy = config.Q_H_kW*1000*b['time_s'][-1]
        residuals = [float(np.max(abs(r['R_E_J']))) for r in (a, b)]
        residual_limit = max(1.0, input_energy*1e-5)
        success &= max(residuals) <= residual_limit
        summary.append(dict(L=L, T_old=float(a['T_p_C'][-1]),
                              T_new=float(b['T_p_C'][-1]),
                              Q_old=float(a['Q_p_W'][-1]), Q_new=float(b['Q_p_W'][-1]),
                              evap_old=float(a['M_ev_kg'][-1]), evap_new=float(b['M_ev_kg'][-1]),
                              R_old=residuals[0], R_new=residuals[1],
                              onb_difference_m=float(np.max(abs(a['onb_length_m']-b['onb_length_m']))),
                              cells_with_different_branch=int(np.count_nonzero(a['onb_active'] != b['onb_active'])),
                              event=str(b['event']), fine_h=float(b['time_s'][-1]/3600)))
    with (OUT/'differences.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    plots(runs)
    # Overlay results and show differences in a separate panel.
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for L in config.coil_lengths_m:
        with np.load(OUT/f'originale_L{L:g}.npz') as a, np.load(OUT/f'semplice_L{L:g}.npz') as b:
            line, = axes[0].plot(a['time_s']/3600, a['T_p_C'], label=f'Original {L:g} m')
            axes[0].plot(b['time_s']/3600, b['T_p_C'], '--', color=line.get_color(), label=f'Simple {L:g} m')
            axes[1].plot(b['time_s']/3600, b['T_p_C']-a['T_p_C'], label=f'{L:g} m')
    axes[0].set(ylabel='Pool temperature [°C]')
    axes[1].set(xlabel='Time [h]', ylabel='Simple - original [°C]')
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(CURRENT_ROOT/'results'/'images'/'confronto_originale.png', dpi=160)
    plt.close(fig)
    report = ['# HEATREM original/simple comparison', '',
              f'Outcome: **{"PASSED" if success else "REVIEW_REQUIRED"}**.', '',
              'Both versions run with real IAPWS water and identical current inputs',
              'in separate Python processes; no historical results reused.',
              'Compare all 120 s samples, the final point and every cell.',
              'Shared parameters were compared automatically; original-source SHA-256 fingerprints',
              'match before and after. Original source remains unchanged.', '',
              f'Python {sys.version.split()[0]}; NumPy {np.__version__}.',
              f'Total run, comparison and plot time: {time.perf_counter()-start:.1f} s.', '',
              '| L [m] | End [h] | T original [°C] | T simple [°C] | Q original [W] | Q simple [W] |',
              '|---|---|---|---|---|---|']
    for r in summary:
        report.append(f'| {r["L"]:g} | {r["fine_h"]:g} | {r["T_old"]:.9f} | {r["T_new"]:.9f} | {r["Q_old"]:.6f} | {r["Q_new"]:.6f} |')
    report += ['', '| L [m] | Evap. original [kg] | Evap. simple [kg] | Max R_E orig. [J] | Max R_E simple [J] |',
               '|---|---|---|---|---|']
    for r in summary:
        report.append(f'| {r["L"]:g} | {r["evap_old"]:.9f} | {r["evap_new"]:.9f} | {r["R_old"]:.6f} | {r["R_new"]:.6f} |')
    report += ['', '## Maximum differences over the entire transient', '',
               '| L [m] | Quantity | Max absolute difference | Tolerance | Outcome |',
               '|---|---|---|---|---|']
    for r in rows:
        report.append(f'| {r["L_m"]:g} | {r["quantity"]} | {r["max_absolute_difference"]:.6g} | {r["tolerance"]:g} | {r["outcome"]} |')
    report += ['', 'Tolerances are fixed in the comparison script. The maximum energy residual',
               'maximum deve inoltre restare below 1e-5 dell\'energy entrante (minimo 1 J).',
               'La rimozione dell\'accumulatore nullo verso aria e la diversa organizzazione delle',
               'can change the adaptive LSODA path; bitwise identity is not required here.', '',
               '## ONB and comparison scope', '',
               'ONB has a discontinuous threshold: report branch-mask differences',
               'senza usarla come criterio di convergenza fisica dell\'innesco. Nessuna legge e stata raccordata.', '']
    for r in summary:
        report.append(f'- L={r["L"]:g} m: {r["event"]}; maximum ONB-length difference {r["onb_difference_m"]:.6g} m; {r["cells_with_different_branch"]} cell/time pairs with different ONB branches.')
    report += ['', 'The check demonstrates numerical equivalence for the tested cases; it does not validate',
               'the real facility or repeat the full cell/tolerance convergence campaign.', '',
               'Complete data: `../results/confronto/`; Operational CSVs: `../results/csv/`;',
               'Plots: `../results/images/`. Exact inputs and original fingerprints are saved',
               'with comparison results.', '',
               'Reproduce: `python verifica/compare_legacy.py`, original in archivio/versione_precedente.', '']
    (Path(__file__).parent/'CONFRONTO.md').write_text('\n'.join(report), encoding='utf-8')
    (OUT/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('Comparison:', 'PASSED' if success else 'REVIEW_REQUIRED', flush=True)
    if not success:
        raise SystemExit(1)


if __name__ == '__main__':
    raise SystemExit('Historical equivalence check: equations have since changed. '
                     'Run verifica/atmospheric_exchange.py; previous report: CONFRONTO.md.')
