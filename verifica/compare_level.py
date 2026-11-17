"""Compare water levels from saved before/after transients without new simulations."""
from pathlib import Path
import argparse
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from legacy_data import english_labels


def compare(root_path, output):
    before = root_path/'results'/'confronto'
    after = root_path/'results'/'atmospheric_exchange'/'combined_wind0ms'
    cp = json.loads((before/'input_semplice.json').read_text(encoding='utf-8-sig'))
    cn = json.loads((after/'input.json').read_text(encoding='utf-8-sig'))
    cp, cn = english_labels(cp), english_labels(cn)
    assert all(cn.get(k) == v for k, v in cp.items()), 'Common inputs differ'
    assert cp['u_m_s'] == 0 and cp['duration_h'] == 8
    output.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    rows = []
    for L, color in zip(cp['coil_lengths_m'], ['#1764a3', '#d9750a', '#23934b']):
        with np.load(before/f'semplice_L{L:g}.npz', allow_pickle=False) as r:
            r = english_labels(dict(r))
            t = r['time_s'].copy()
            H_before = r['H_m'].copy()
        with (after/'csv'/f'transient_L{L:g}m.csv').open(encoding='utf-8-sig') as f:
            data = [english_labels(row) for row in csv.DictReader(f, delimiter=';')]
        np.testing.assert_allclose(t, [float(r['time_s']) for r in data], atol=1e-8, rtol=0)
        H_after = np.array([float(r['H_cm'])/100 for r in data])
        np.testing.assert_allclose([H_before[0], H_after[0]], [0.30, 0.30], atol=1e-12)
        axes[0].plot(t/3600, H_before*100, '--', color=color, label=f'{L:g} m, before')
        axes[0].plot(t/3600, H_after*100, '-', color=color, label=f'{L:g} m, after')
        axes[1].plot(t/3600, (H_after-H_before)*1000, color=color, label=f'L = {L:g} m')
        rows.append(dict(L_m=L, H_initial_cm=30,
                          H_final_before_cm=float(H_before[-1]*100),
                          H_final_after_cm=float(H_after[-1]*100),
                          after_minus_before_mm=float((H_after[-1]-H_before[-1])*1000)))
    axes[0].set(title='Pool level: before and after', ylabel='Water level above floor [cm]')
    axes[1].set(title='Higher water level in the updated model', ylabel='Level after − level before [mm]')
    for ax in axes:
        ax.set(xlabel='Time [h]', xlim=(0, 8))
        ax.grid(alpha=0.22)
        ax.legend(fontsize=8)
    fig.suptitle('HEATREM · initial level 30 cm · 50 kW · wind 0 m/s')
    fig.tight_layout()
    fig.savefig(output/'level_before_after.png', dpi=170)
    fig.savefig(output/'level_before_after.pdf')
    plt.close(fig)
    with (output/'level_summary.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root_path', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    compare(args.root_path, args.output or args.root_path/'results'/'before_after_exchange')
