"""Approved correlation chart from unchanged original supplied CSV tables."""
from pathlib import Path
from io import StringIO
import json
import math
import numpy as np
from ._correlation_style import INK,GRAY,BLUE,HEAT,TEAL,METAL,ORANGE,LCOL,STYLE,save,plt

def from_csv(path,output,spec):
    payload=json.loads(Path(path).read_text(encoding='utf-8'))
    with plt.rc_context(STYLE):
        d = np.genfromtxt(StringIO(payload['csv']['surface_losses.csv']), delimiter=',', names=True)
        T = d['T_s_C']
        fig, axs = plt.subplots(2, 1, figsize=(6.8, 6.0), sharex=True, gridspec_kw=dict(hspace=0.30))
        ax = axs[0]
        ax.stackplot(T, d['u0_evaporation_kW'], d['u0_convection_kW'], d['u0_radiation_kW'], colors=[BLUE, METAL, HEAT], alpha=0.85,
                     labels=[r'Evaporation  $\dot m_{\mathrm{ev}}(h_v-h_l)$', 'Sensible convection', 'Radiation'])
        ax.axhline(50, color=INK, lw=1, ls='--')
        ax.text(55, 52, r'$\dot Q_H$ = 50 kW', color=INK, fontsize=10, ha='right')
        ax.set(xlim=(20, 94), ylim=(0, 100), ylabel='Heat loss [kW]')
        ax.set_title('Surface heat losses (no wind)', fontsize=11)
        ax.legend(loc='upper left', fontsize=9.5)
        ax = axs[1]
        for u, c in [(0.0, BLUE), (1.0, HEAT), (3.0, TEAL)]:
            ax.plot(T, d[f'u{u:g}_evaporation_kg_h'], color=c, label=f'u = {u:g} m/s')
        ax.set(xlim=(20, 94), ylim=(0, None), xlabel=r'Surface temperature $T_s$ [°C]', ylabel='Evaporation rate [kg/h]')
        ax.set_title('Shah evaporation rate', fontsize=11)
        ax.legend(loc='upper left', fontsize=9.5)
        save(fig, Path(output), 'surface_loss_correlations')

def from_runs(runs,output,spec):
    raise ValueError('This correlation chart uses fixed supplied tables; build with --source approved.')
