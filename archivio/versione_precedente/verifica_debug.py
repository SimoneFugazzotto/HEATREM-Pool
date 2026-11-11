"""Verifiche riproducibili HEATREM 10 m, 8 ore.
Uso: python verifica_debug.py fixed
Gli stati sono salvati ai passi accettati; le grandezze CSV ai tempi richiesti.
La cache esatta ONB riduce solo valutazioni identiche nelle prove severe.
"""
from dataclasses import replace, asdict
from pathlib import Path
import sys, time, json
import numpy as np
import solver
from functools import lru_cache
from boiling import ExternalBoiling
# Cache ESATTA solo nelle prove: nessun arrotondamento o modifica del calcolo ONB.
ExternalBoiling.onset_T=lru_cache(maxsize=2048)(ExternalBoiling.onset_T)
from config import CFG
from properties import IAPWSWater
from analysis import export_run

case=sys.argv[1]
opts={
    'baseline': {},
    'step': dict(max_passo_s=5.),
    'tight': dict(max_passo_s=5.,rtol=1e-7,atol_entalpia_Jkg=.001,atol_parete_K=1e-6),
    'fixed': {},
    'fixed_quad': {},
    'fixed_refined': dict(max_passo_s=15.,rtol=1e-5,atol_entalpia_Jkg=.05,atol_parete_K=3e-5),
    'fixed80_refined': dict(n_celle_serpentina=80,max_passo_s=15.,rtol=1e-5,atol_entalpia_Jkg=.05,atol_parete_K=3e-5),
    'fixed_medium': dict(max_passo_s=10.,rtol=1e-6,atol_entalpia_Jkg=.01,atol_parete_K=1e-5),
    'fixed80_medium': dict(n_celle_serpentina=80,max_passo_s=10.,rtol=1e-6,atol_entalpia_Jkg=.01,atol_parete_K=1e-5),
    'fixed_tight': dict(max_passo_s=5.,rtol=1e-7,atol_entalpia_Jkg=.001,atol_parete_K=1e-6),
}
if case not in opts:
    raise SystemExit('Caso non riconosciuto. Scegli: '+', '.join(opts))
c=replace(CFG,**opts[case]); s=solver.LoopSimulator(c,10.,IAPWSWater())
original=solver.solve_ivp
capture={}
def wrap(*a,**kw):
    kw['method']='BDF' if case in ('baseline','step','tight') else 'LSODA'
    sol=original(*a,**kw); print('SOLVED',sol.success,sol.t[-1],sol.message,flush=True); capture['sol']=sol;
    if not sol.success: np.savez('failed_'+case+'.npz',t=sol.t,y=sol.y)
    return sol
solver.solve_ivp=wrap
start=time.time(); r=s.run(); sol=capture['sol']
out=Path('debug_results')/case;out.mkdir(parents=True,exist_ok=True)
export_run(r,out)
np.savez_compressed(out/'states.npz',t=sol.t,y=sol.y)
# Compare derivative of continuous interpolant with RHS, not two sampled powers.
t=r.t_s[1:-1]; eps=.001
yp=(sol.sol(t+eps)-sol.sol(t-eps))/(2*eps)
dE=s.wall_capacity_half@(yp[s.wall_i_slice]+yp[s.wall_o_slice])
err=dE-r.wall_accumulation_rate_W[1:-1]
np.savetxt(out/'difetto_parete_W.csv',np.c_[t,dE,r.wall_accumulation_rate_W[1:-1],err],delimiter=';',header='tempo_s;derivata_Ewall_W;Qin_meno_Qout_W;difetto_W',comments='')
# Integral using 1-s sampling, distinct from instantaneous identity.
quad_step=1. if case in ('baseline','tight','fixed_quad') else 10.
tfine=np.arange(0,r.t_final_s+0.01,quad_step); powers=[]
for chunk in np.array_split(tfine,100):
    for y in sol.sol(chunk).T:
        d=s.evaluate(y)[-1];powers.append(np.sum(d['Q_in_W']-d['Q_out_W']))
integral=np.trapezoid(powers,tfine)
summary=dict(case=case,config=asdict(c),seconds=time.time()-start,nfev=int(sol.nfev),njev=int(sol.njev),nlu=int(sol.nlu),steps=len(sol.t),pool_final_C=float(r.pool_T[-1]),qpool_final_W=float(r.q_pool_W[-1]),wallrate_final_W=float(r.wall_accumulation_rate_W[-1]),wall_energy_final_J=float(r.wall_stored_energy_J[-1]),wall_quadrature_step_s=quad_step,wall_integral_J=float(integral),wall_integral_error_J=float(integral-r.wall_stored_energy_J[-1]),max_global_residual_J=float(max(abs(r.energy_residual_J))),max_wall_dense_defect_W=float(max(abs(err))),wall_dense_defect_final_samples_W=err[-10:].tolist(),two=r.coil_Tw_o_C[:,-1].tolist(),q=r.coil_q_W_m[:,-1].tolist(),event=r.event_name)
summary['wall_last600s_integral_error_J']=float(np.trapezoid(r.wall_accumulation_rate_W[-6:],r.t_s[-6:])-(r.wall_stored_energy_J[-1]-r.wall_stored_energy_J[-6]))
(out/'metrics.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print('Metriche salvate in',out/'metrics.json',flush=True)

