"""Tabelle di interpolazione in temperatura di proprietà IAPWS (senza fallback fisico).
L'interpolazione a passo configurabile è verificabile con test su punti intermedi.
"""
from dataclasses import dataclass
import numpy as np

@dataclass
class Table:
    t: np.ndarray
    h: np.ndarray
    rho: np.ndarray
    cp: np.ndarray
    mu: np.ndarray
    k: np.ndarray
    beta: np.ndarray
    tsat: float
    p_Pa: float

    @classmethod
    def construct(cls, water, p, tmin, tmax, dt):
        ts = water.saturation_temperature_C(p)
        upper = min(tmax,ts-0.35)
        if upper <= tmin:
            raise ValueError('Intervallo tabella impossibile')
        x=np.linspace(tmin, upper, max(2,int(np.ceil((upper-tmin)/dt))+1))
        states=[water.state(float(v),float(p)) for v in x]
        return cls(x,*[np.array([getattr(s,k) for s in states]) for k in ('h','rho','cp','mu','k','beta')],ts,p)

    def _require_range(self,v,low,high,kind):
        a=np.asarray(v,dtype=float)
        if np.any(~np.isfinite(a)) or np.any(a<low-1e-9) or np.any(a>high+1e-9):
            raise ValueError(f'{kind} fuori tabella fisica: intervallo [{low:g}, {high:g}]')
        return a

    def at_t(self,t):
        val=self._require_range(t,self.t[0],self.t[-1],'Temperatura')
        return {k:np.interp(val,self.t,getattr(self,k)) for k in ('h','rho','cp','mu','k','beta')}

    def at_h(self,h,solver_trial=False):
        # Solo gli stadi intermedi BDF possono tentare h oltre un evento.
        # NON usare questa estensione per output, soluzioni o fisica valida.
        if solver_trial:
            val=np.clip(np.asarray(h,dtype=float),self.h[0],self.h[-1])
        else:
            val=self._require_range(h,self.h[0],self.h[-1],'Entalpia')
        return np.interp(val,self.h,self.t)

    def h_from_t(self,t):
        val=self._require_range(t,self.t[0],self.t[-1],'Temperatura')
        return np.interp(val,self.t,self.h)

    def h_near_saturation(self):
        return float(self.h[-1])


def vapor_enthalpy_and_pressure(water,t_C):
    """Proprietà di saturazione con IAPWS vera, o provider test esplicito.
    Ottimizzata per essere usata alla sola temperatura piscina (scalare).
    """
    if hasattr(water,'vapor_enthalpy_and_pressure'):
        return water.vapor_enthalpy_and_pressure(t_C)
    from iapws import IAPWS97
    s=IAPWS97(T=float(t_C)+273.15,x=1)
    return float(s.h)*1000.0,float(s.P)*1e6
