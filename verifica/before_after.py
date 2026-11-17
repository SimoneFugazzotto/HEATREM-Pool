"""Compare saved results before and after adding atmospheric exchange.

No new simulation: check inputs and read the existing transient outputs."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from legacy_data import english_labels


def compare(root_path, output):
    previous = root_path/'results'/'confronto'
    updated = root_path/'results'/'atmospheric_exchange'/'combined_wind0ms'
    before = json.loads((previous/'input_semplice.json').read_text(encoding='utf-8-sig'))
    after = json.loads((updated/'input.json').read_text(encoding='utf-8-sig'))
    before, after = english_labels(before), english_labels(after)
    differences = {k: (v, after.get(k)) for k, v in before.items() if after.get(k) != v}
    if differences:
        raise ValueError(f'Common inputs differ: {differences}')
    assert before['u_m_s'] == 0 and before['duration_h'] == 8
    output.mkdir(parents=True, exist_ok=True)
    rows, fingerprints = [], {}
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    colors = ['#1764a3', '#d9750a', '#23934b']
    for L, color in zip(before['coil_lengths_m'], colors):
        old = previous/f'semplice_L{L:g}.npz'
        next_state = updated/'csv'/f'transient_L{L:g}m.csv'
        with np.load(old, allow_pickle=False) as p:
            p = english_labels(dict(p))
            tp = p['time_s'].copy()
            T_before = p['T_p_C'].copy()
            m_before = p['M_ev_kg'].copy()
            assert str(p['event']) == 'DURATION_COMPLETED'
        with next_state.open(encoding='utf-8-sig') as f:
            data = [english_labels(row) for row in csv.DictReader(f, delimiter=';')]
        columns = {k: np.array([float(r[k]) for r in data]) for k in
                   ['time_s', 'T_p_C', 'M_ev_kg', 'Q_conv_kW',
                    'Q_rad_kW', 'E_conv_MJ', 'E_rad_MJ']}
        assert all(r['simulation_status'] == 'DURATION_COMPLETED' for r in data)
        assert all(r['mixed_convection_model'] == 'combined' and
                   float(r['u_m_s']) == 0 for r in data)
        np.testing.assert_allclose(tp, columns['time_s'], rtol=0, atol=1e-8)
        assert tp[-1] == 28800
        T_after, m_after = columns['T_p_C'], columns['M_ev_kg']
        for axis, p, n in [(axes[0, 0], T_before, T_after), (axes[0, 1], m_before, m_after)]:
            axis.plot(tp/3600, p, '--', color=color, linewidth=1.6, label=f'{L:g} m, before')
            axis.plot(tp/3600, n, '-', color=color, linewidth=1.9, label=f'{L:g} m, after')
        axes[1, 0].plot(tp/3600, m_before-m_after, color=color, label=f'L = {L:g} m')
        if L == 10:
            axes[1, 1].plot(tp/3600, columns['Q_conv_kW'], label='Sensible convection')
            axes[1, 1].plot(tp/3600, columns['Q_rad_kW'], label='Radiation')
            axes[1, 1].plot(tp/3600, columns['Q_conv_kW']+columns['Q_rad_kW'],
                            color='#333333', label='Sum')
        reduction = m_before[-1]-m_after[-1]
        rows.append(dict(L_m=L, T_before_C=float(T_before[-1]), T_after_C=float(T_after[-1]),
                          M_ev_before_kg=float(m_before[-1]), M_ev_after_kg=float(m_after[-1]),
                          reduction_kg=float(reduction), reduction_percent=float(100*reduction/m_before[-1]),
                          Q_conv_final_kW=float(columns['Q_conv_kW'][-1]),
                          Q_rad_final_kW=float(columns['Q_rad_kW'][-1]),
                          Econv_MJ=float(columns['E_conv_MJ'][-1]),
                          Erad_MJ=float(columns['E_rad_MJ'][-1])))
        for p in [old, next_state]:
            fingerprints[str(p.relative_to(root_path))] = hashlib.sha256(p.read_bytes()).hexdigest()
    for axis, title, ylabel in [
        (axes[0, 0], 'Pool temperature', 'Temperature [°C]'),
        (axes[0, 1], 'Cumulative evaporated mass', 'Evaporated mass [kg]'),
        (axes[1, 0], 'Evaporation reduction: before − after', 'Reduction [kg]'),
        (axes[1, 1], 'Added surface losses — 10 m coil', 'Outgoing power [kW]')]:
        axis.set(title=title, xlabel='Time [h]', ylabel=ylabel, xlim=(0, 8))
        axis.grid(alpha=0.22)
        axis.legend(fontsize=8, ncol=2 if axis in axes[0] else 1)
    fig.suptitle('HEATREM: before and after convection and radiation\n'
                 '8 hours · 50 kW · initial water 20 °C · air 20 °C · RH 50% · wind 0 m/s', fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(output/'before_after.png', dpi=170)
    fig.savefig(output/'before_after.pdf')
    plt.close(fig)
    with (output/'summary.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    (output/'provenance.json').write_text(json.dumps(dict(
        input_before=before, input_after=after, data_sha256=fingerprints), indent=2), encoding='utf-8')
    text = ['# Before/after atmospheric-exchange comparison', '',
             'Saved eight-hour simulation results; no new integration.',
             'Common inputs checked: identical. Power 50 kW, wind 0 m/s, air 20 C, RH 50%.',
             'Before: surface evaporation only. After: Shah evaporation, sensible convection',
             'with Ackermann and radiation (radiative surroundings 20 C, emissivity 0.96).', '',
             '| L [m] | T before [C] | T after [C] | Evaporated before [kg] | Evaporated after [kg] | Reduction [kg] | Reduction [%] |',
             '|---|---|---|---|---|---|---|']
    for r in rows:
        text.append(f'| {r["L_m"]:g} | {r["T_before_C"]:.3f} | {r["T_after_C"]:.3f} | '
                     f'{r["M_ev_before_kg"]:.3f} | {r["M_ev_after_kg"]:.3f} | '
                     f'{r["reduction_kg"]:.3f} | {r["reduction_percent"]:.3f} |')
    text += ['', 'Power previously used for heating and evaporation is now also released',
              'by sensible convection and radiation: the pool remains cooler',
              'and the Shah correlation returns a lower evaporation flux.',
              'The Shah law is unchanged; the temperature calculated by the balance changes.', '',
              'Coil-length curves are close because input power is imposed.',
              'The result depends on these conditions; the reduction is not universal.', '',
              'Plots: before_after.png / before_after.pdf. Data: summary.csv.',
              'Inputs and transient fingerprints: provenance.json.',
              'Reproduce from the repository root: `.venv/Scripts/python.exe verifica/before_after.py`.']
    (output/'CONFRONTO.md').write_text('\n'.join(text)+'\n', encoding='utf-8')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root_path', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    compare(args.root_path, args.output or args.root_path/'results'/'before_after_exchange')
