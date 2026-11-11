"""Diagnosi della legge esistente, senza integrazione/modifica fisica."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
import json,numpy as np
from boiling import ExternalBoiling,natural_convection_flux,rohsenow_saturated_heatflux
from solver import LoopSimulator
from config import CFG
from properties import IAPWSWater
ExternalBoiling.onset_T=lru_cache(maxsize=2048)(ExternalBoiling.onset_T)
records=[]
for L in (8,12):
 s=LoopSimulator(CFG,L,IAPWSWater());a=np.load(f'verification_results/L{L}_base/states.npz')
 rows=[]
 for y in a['y'].T[::max(1,len(a['t'])//150)]:
  d=s.evaluate(y)[-1];two=y[s.wall_o_slice];tp=float(s.pool_table.at_h(y[s.N]));rho=float(s.pool_table.at_t(tp)['rho']);p=CFG.pressione_atm_Pa+rho*9.80665*max(s.pool.level(y[s.N+1],tp)-s.pool.tube_top,0)
  sat=s.boiling.sat(p);ton=d['t_onb'];qnc,h,_,_=natural_convection_flux(ton,tp,CFG.diametro_esterno_m,s.pool_table);qnb=float(rohsenow_saturated_heatflux(ton,sat,CFG.csf_rohsenow,CFG.rohsenow_n));qsn=float(h*(ton-sat.temperature_C));jump=float(np.hypot(qnc,qnb-qsn)-qnc)
  rows.append(dict(pool_C=tp,p_Pa=p,tsat_C=sat.temperature_C,tonb_C=ton,qnc=float(qnc),qnb=qnb,qsat_nc=qsn,jump_W_m2=jump,jump_percent=float(100*jump/qnc),min_wall_gap_K=float(min(abs(two-ton)))))
 records.append(dict(length_m=L,samples=rows))
Path('verification_results/onb_law.json').write_text(json.dumps(records,indent=2))
for r in records:
 print(r['length_m'],r['samples'][-1]);print('jump range',min(x['jump_percent'] for x in r['samples']),max(x['jump_percent'] for x in r['samples']))
