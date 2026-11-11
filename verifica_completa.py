"""Audit 8/12 m: nessuna modifica della fisica; cache ONB esatta diagnostica."""
from dataclasses import replace, asdict
from functools import lru_cache
from pathlib import Path
import json, sys, time
import numpy as np
import solver
from config import CFG
from properties import IAPWSWater
from boiling import ExternalBoiling
from analysis import export_run

ExternalBoiling.onset_T = lru_cache(maxsize=2048)(ExternalBoiling.onset_T)
length=float(sys.argv[1]); variant=sys.argv[2]
opts={'base':{},'step':dict(max_passo_s=15.),
      'tol':dict(max_passo_s=15.,rtol=1e-5,atol_entalpia_Jkg=.05,atol_parete_K=3e-5),
      'space':dict(n_celle_serpentina=80,max_passo_s=15.,rtol=1e-5,atol_entalpia_Jkg=.05,atol_parete_K=3e-5)}
c=replace(CFG,**opts[variant]); s=solver.LoopSimulator(c,length,IAPWSWater())
out=Path('verification_results')/f'L{length:g}_{variant}';out.mkdir(parents=True,exist_ok=True)
if (out/'metrics.json').exists():
    raise SystemExit('Audit gia completato: '+str(out))
capture={}; original=solver.solve_ivp
def wrap(*args,**kwargs):
    sol=original(*args,**kwargs);capture['sol']=sol
    np.savez_compressed(out/'states.npz',t=sol.t,y=sol.y)
    print('SOLVED',sol.success,sol.t[-1],flush=True)
    return sol
solver.solve_ivp=wrap
start=time.time();r=s.run();sol=capture['sol'];export_run(r,out)
summary=dict(length_m=length,variant=variant,config=asdict(c),event=r.event_name,
 t_final_s=r.t_final_s,nfev=int(sol.nfev),steps=len(sol.t),flags=r.flags,
 pool_final_C=float(r.pool_T[-1]),qpool_final_W=float(r.q_pool_W[-1]),
 max_global_residual_J=float(max(abs(r.energy_residual_J))),
 wall_energy_J=float(r.wall_stored_energy_J[-1]),wallrate_final_W=float(r.wall_accumulation_rate_W[-1]),
 pool_level_final_m=float(r.pool_level_m[-1]),inner_max_C=float(r.t_pipe.max()),
 wall_outer_max_C=float(r.coil_Tw_o_C.max()),two=r.coil_Tw_o_C[:,-1].tolist(),
 q=r.coil_q_W_m[:,-1].tolist(),x=r.x_coil_m.tolist())
(out/'run.json').write_text(json.dumps(summary,indent=2))
# All states: finite differences versus RHS; report powers for fluid and each wall node.
times=np.unique(np.r_[r.t_s[1:-1],np.arange(60,r.t_final_s,300)])
defects=[]
for t in times:
    eps=.001;y=sol.sol(t); dy=(sol.sol(t+eps)-sol.sol(t-eps))/(2*eps);rhs=s.rhs(t,y)
    di=(dy[s.wall_i_slice]-rhs[s.wall_i_slice])*s.wall_capacity_half
    do=(dy[s.wall_o_slice]-rhs[s.wall_o_slice])*s.wall_capacity_half
    fluid=(dy[:s.N]-rhs[:s.N])*s.m_cell_ref
    defects.append([t,max(abs(di)),max(abs(do)),abs(sum(di+do)),max(abs(fluid))])
np.savetxt(out/'derivative_defects.csv',defects,delimiter=';',header='t_s;inner_node_W;outer_node_W;wall_total_W;fluid_cell_W')
summary['max_derivative_defects_W']=np.max(np.asarray(defects)[:,1:],axis=0).tolist()
# Fixed 1 s quadrature, local nodes + total; coarsening to 2 s assesses quadrature error.
tq=np.arange(0,r.t_final_s+.01,1.);powers=[];regimes=[];gaps=[]
for t in tq:
    y=sol.sol(t);d=s.evaluate(y)[-1]
    powers.append(np.r_[d['Q_in_W']-d['Q_cond_W'],d['Q_cond_W']-d['Q_out_W']])
    regimes.append(d['regime']);gaps.append(y[s.wall_o_slice]-d['t_onb'])
powers=np.array(powers);regimes=np.array(regimes);gaps=np.array(gaps)
delta=s.wall_capacity_half*np.r_[sol.y[s.wall_i_slice,-1]-sol.y[s.wall_i_slice,0],sol.y[s.wall_o_slice,-1]-sol.y[s.wall_o_slice,0]].reshape(2,-1)
delta=delta.ravel()
for stride in (1,2):
    err=np.trapezoid(powers[::stride],tq[::stride],axis=0)-delta
    summary[f'quadrature_{stride}s']=dict(total_error_J=float(sum(err)),max_local_node_error_J=float(max(abs(err))),sum_abs_local_errors_J=float(sum(abs(err))))
summary['switches_1s_per_cell']=np.count_nonzero(np.diff(regimes,axis=0),axis=0).tolist()
np.savez_compressed(out/'audit_1s.npz',t=tq,net_node_powers=powers,regime=regimes,onb_gap=gaps)
# Accepted steps reveal chatter which regular sampling can alias. No RHS trial is counted.
regs=[]
for t,y in zip(sol.t,sol.y.T):
    regs.append(s.evaluate(y)[-1]['regime'])
regs=np.array(regs);switches=np.diff(regs,axis=0)!=0
summary['switches_accepted_per_cell']=switches.sum(axis=0).tolist()
intervals=[]
for j in range(s.coil_n):
    ts=sol.t[1:][switches[:,j]]
    if len(ts)>1:intervals.extend(np.diff(ts))
summary['min_switch_interval_s']=float(min(intervals)) if intervals else None
summary['seconds']=time.time()-start
(out/'metrics.json').write_text(json.dumps(summary,indent=2))
print('AUDITED',out,summary['seconds'],flush=True)
