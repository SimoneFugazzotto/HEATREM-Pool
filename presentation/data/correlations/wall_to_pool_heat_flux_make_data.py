"""HEATREM, slide 6: compute the boiling-curve data with the model correlations.

Needs the HEATREM source folder (config.py, correlations.py):
    python make_data.py --source /path/to/HEATREM/source
Writes data/boiling_curve.csv and data/boiling_parameters.csv.
Case shown: tube-band pool layer at T_b = 78 deg C, external pressure at the tube depth
(pool level 0.268 m, top of the tube band at 0.1103 m), Csf = 0.013, n_R = 1.
"""
import argparse, math, sys
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--source', required=True)
sys.path.insert(0, str(Path(ap.parse_args().source).resolve()))
import config
from correlations import (Table, saturation_temperature, onb_threshold, saturation_state,
                          natural_convection_flux, rohsenow_saturated_heatflux)
ROOT = Path(__file__).resolve().parent
(ROOT / 'data').mkdir(exist_ok=True)
pa = config.p_a_Pa
tab = Table.construct(pa, 0.05, saturation_temperature(pa)-0.1, 0.5)
Tb = 78.0
p_ext = pa+9.80665*972.7*(0.268-0.1103)
sat = saturation_state(p_ext)
T_onb = onb_threshold(Tb, p_ext, config.D_o_m, tab)
Tw = np.linspace(Tb+0.05, 112, 600)
qNC, h_o, _, _ = natural_convection_flux(Tw, Tb, config.D_o_m, tab)
qNB = rohsenow_saturated_heatflux(Tw, sat, config.C_sf, config.n_R)
qsat = h_o*np.maximum(Tw-sat.temperature_C, 0)
qP = np.hypot(qNC, qNB-qsat)                      # PRHR combination
np.savetxt(ROOT/'data'/'boiling_curve.csv', np.column_stack([Tw, qNC/1e3, qP/1e3]), delimiter=',',
           header='T_wo_C,q_natural_convection_kW_m2,q_PRHR_combination_kW_m2', comments='', fmt='%.12g')
par = dict(T_b_C=Tb, p_ext_Pa=p_ext, T_sat_C=sat.temperature_C, T_ONB_C=float(T_onb),
           Q_H_kW=config.Q_H_kW, D_o_m=config.D_o_m, Csf=config.C_sf, n_R=config.n_R)
open(ROOT/'data'/'boiling_parameters.csv', 'w').write('name,value\n'+''.join(f'{k},{v!r}\n' for k, v in par.items()))
print(par)
