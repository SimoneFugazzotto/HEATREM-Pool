import numpy as np,json
from config import CFG
from solver import LoopSimulator
from properties import IAPWSWater
from scipy.integrate import BDF
s=LoopSimulator(CFG,10,IAPWSWater()); c=CFG
h0=s.sec_table.h_from_t(c.temperatura_iniziale_secondario_C)
y0=np.r_[np.full(s.N,h0),s.pool_table.h_from_t(s.pool.T0),s.pool.M0,0,0,0,np.full(2*s.coil_n,s.Twall0)]
atol=np.r_[np.full(s.N,c.atol_entalpia_Jkg),c.atol_entalpia_Jkg,1e-4,1e-7,.1,.1,np.full(2*s.coil_n,c.atol_parete_K)]
b=BDF(s.rhs,0,y0,28800,rtol=c.rtol,atol=atol,max_step=c.max_passo_s)
records=[]
while b.status=='running':
    b.step()
    if b.t>27000:
        k=s.wall_o_slice.start+16
        records.append(dict(t=b.t,T=b.y[k],J=float(b.J[k,k]),maxJ=float(np.max(np.abs(b.J))),factor=float(b.jac_factor[k]),rhs=float(s.rhs(b.t,b.y)[k]),njev=b.njev))
open('jacobian_trace.json','w').write(json.dumps(records,indent=2)); print(records[-5:])
