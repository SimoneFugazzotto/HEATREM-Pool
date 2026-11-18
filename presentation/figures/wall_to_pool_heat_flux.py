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
        d = np.genfromtxt(StringIO(payload['csv']['boiling_curve.csv']), delimiter=',', names=True)
        par = {k: float(v) for k, v in (l.split(',') for l in payload['csv']['boiling_parameters.csv'].split('\n')[1:] if l)}
        Tw, qNC, qP = d['T_wo_C'], d['q_natural_convection_kW_m2']*1e3, d['q_PRHR_combination_kW_m2']*1e3
        Tb, p_ext, Tsat, T_onb = par['T_b_C'], par['p_ext_Pa'], par['T_sat_C'], par['T_ONB_C']

        fig, ax = plt.subplots(figsize=(6.8, 5.4))
        ax.plot(Tw, qNC/1e3, color=BLUE, label='Natural convection')
        m2 = Tw >= T_onb
        ax.plot(Tw[m2], qP[m2]/1e3, color=HEAT, label='Subcooled boiling')
        i = np.argmin(abs(Tw-T_onb))
        ax.plot([T_onb, T_onb], [qNC[i]/1e3, qP[i]/1e3], color=HEAT, lw=1.0, ls=':')
        ax.plot([T_onb], [qNC[i]/1e3], 'o', color=BLUE, ms=5, zorder=5)
        ax.plot([T_onb], [qP[i]/1e3], 'o', color=HEAT, ms=5, zorder=5)
        ax.axvline(Tsat, color=GRAY, lw=1, ls='--')
        ax.axvline(T_onb, color=HEAT, lw=1, ls='--')
        ymax = 80
        ax.text(Tsat-0.4, ymax*0.97, r'$T_{\mathrm{sat}}(p_{\mathrm{ext}})$', ha='right', va='top', color=GRAY, fontsize=12)
        ax.text(T_onb+0.4, ymax*0.97, r'$T_{\mathrm{ONB}}$', ha='left', va='top', color=HEAT, fontsize=12)
        for L in (8.0, 10.0, 12.0):
            q = par['Q_H_kW']*1e3/(math.pi*par['D_o_m']*L)/1e3
            ax.axhline(q, color=LCOL[L], lw=1, ls=':', zorder=1)
            ax.text(79.0, q+0.5, f'mean flux, L = {L:g} m', color=LCOL[L], fontsize=9.5, va='bottom')
        ax.set(xlim=(Tb, 112), ylim=(0, ymax), xlabel=r'Outer wall temperature $T_{w,o}$ [°C]',
               ylabel=r"Wall heat flux $q^{\prime\prime}_o$ [kW/m²]")
        ax.legend(loc='upper left', bbox_to_anchor=(0.0, 0.88), fontsize=10)
        def num(x, y, n, c):
            ax.text(x, y, n, ha='center', va='center', fontsize=10, fontweight='bold', color='white', zorder=9,
                    bbox=dict(boxstyle='circle,pad=0.25', fc=c, ec='none'))
        num(96.5, 11.0, '1', ORANGE); num(T_onb-1.1, 37.0, '2', ORANGE); num(109.6, 58, '3', ORANGE)
        ax.set_title(f'Wall to pool heat flux\nTube-layer water: {Tb:.0f} °C, external pressure: {p_ext/1e3:.1f} kPa', fontsize=11, pad=12)
        save(fig, Path(output), 'wall_to_pool_heat_flux')

def from_runs(runs,output,spec):
    raise ValueError('This correlation chart uses fixed supplied tables; build with --source approved.')
