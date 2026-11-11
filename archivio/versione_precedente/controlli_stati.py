"""Controlli di stato e identita energetiche sui passi accettati campionati."""
from pathlib import Path
from dataclasses import replace
from functools import lru_cache
import json,numpy as np
from boiling import ExternalBoiling
from config import CFG
from properties import IAPWSWater
from solver import LoopSimulator
ExternalBoiling.onset_T=lru_cache(maxsize=2048)(ExternalBoiling.onset_T)
records={}
for p in Path('verification_results').glob('*/metrics.json'):
 d=json.loads(p.read_text());s=LoopSimulator(replace(CFG,**d['config']),d['length_m'],IAPWSWater());a=np.load(p.parent/'states.npz')
 vals=[]
 for t,y in zip(a['t'][::10],a['y'].T[::10]):
  td,q,wi,wo,ql,diag=s.evaluate(y);f=s.rhs(t,y);tp=float(s.pool_table.at_h(y[s.N]));M=y[s.N+1]
  w=s.wall_capacity_half@(f[s.wall_i_slice]+f[s.wall_o_slice]);fw=np.sum(diag['Q_in_W']-diag['Q_out_W'])
  total=s.m_cell_ref@f[:s.N]+w+M*f[s.N]+y[s.N]*f[s.N+1]+f[s.N+3]+f[s.N+4]-50000
  vals.append([total,w-fw,min(wi-wo),min(wo-tp),min(td[s.coil_idx]-wi),min(ql),max(diag['Ra']),min(diag['Ra']),diag['chf_ratio']])
 v=np.array(vals);records[p.parent.name]=dict(all_states_finite=bool(np.isfinite(a['y']).all()),sample_count=len(v),max_instant_global_identity_W=float(max(abs(v[:,0]))),max_instant_wall_identity_W=float(max(abs(v[:,1]))),minimum_Twi_minus_Two_K=float(min(v[:,2])),minimum_Two_minus_pool_K=float(min(v[:,3])),minimum_fluid_minus_Twi_K=float(min(v[:,4])),min_qline_W_m=float(min(v[:,5])),Ra_max=float(max(v[:,6])),Ra_min=float(min(v[:,7])),max_chf_ratio=float(max(v[:,8])))
Path('verification_results/state_checks.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
