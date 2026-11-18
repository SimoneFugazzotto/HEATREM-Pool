"""HEATREM, slide 8: compute surface heat losses and Shah evaporation rate with the model correlations.

Needs the HEATREM source folder (config.py, correlations.py):
    python make_data.py --source /path/to/HEATREM/source
Writes data/surface_losses.csv: for wind u = 0, 1, 3 m/s and surface temperature 20.5-94 deg C,
evaporative loss m_ev (h_v - h_l), sensible convection, radiation [kW] and evaporation rate [kg/h].
Pool area 2 x 4 m, air 20 deg C, 50 % relative humidity, 101325 Pa, epsilon = 0.96.
"""
import argparse, sys
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--source', required=True)
sys.path.insert(0, str(Path(ap.parse_args().source).resolve()))
import config
from correlations import (Table, saturation_temperature, vapor, evaporation, atmospheric_heat_transfer,
                          air_property_table)
ROOT = Path(__file__).resolve().parent
(ROOT / 'data').mkdir(exist_ok=True)
pa = config.p_a_Pa
tab = Table.construct(pa, 0.05, saturation_temperature(pa)-0.1, 0.5)
A = config.b_m*config.l_m
T = np.linspace(20.5, 94, 120)
cols, names = [T], ['T_s_C']
for u in (0.0, 1.0, 3.0):
    config.u_m_s = u
    pva = config.relative_humidity*vapor(config.T_a_C)[1]
    air = air_property_table(config, pva)
    ev, cv, rd, mk = [], [], [], []
    for t in T:
        m, Qv, hv = evaporation(t, config, A, pva)
        at = atmospheric_heat_transfer(t, config, A, pva, m, air)
        hl = float(tab.at_t(t)['h'])
        ev.append(m*(hv-hl)); cv.append(at['Q_conv']); rd.append(at['Q_rad']); mk.append(m*3600)
    cols += [np.array(ev)/1e3, np.array(cv)/1e3, np.array(rd)/1e3, np.array(mk)]
    names += [f'u{u:g}_evaporation_kW', f'u{u:g}_convection_kW', f'u{u:g}_radiation_kW', f'u{u:g}_evaporation_kg_h']
np.savetxt(ROOT/'data'/'surface_losses.csv', np.column_stack(cols), delimiter=',', header=','.join(names), comments='', fmt='%.12g')
