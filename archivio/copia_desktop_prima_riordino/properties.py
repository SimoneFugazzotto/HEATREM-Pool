"""Interfaccia acqua liquida: IAPWS-IF97 obbligatoria per analisi HEATREM."""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import math


@dataclass(frozen=True)
class WaterState:
    T_C: float
    p_Pa: float
    rho: float        # kg/m3
    cp: float         # J/(kg K)
    h: float          # J/kg
    mu: float         # Pa s
    k: float          # W/(m K)
    beta: float       # 1/K, coefficiente espansione volumetrica

    @property
    def pr(self) -> float:
        return self.cp * self.mu / self.k

    @property
    def nu(self) -> float:
        return self.mu / self.rho

    @property
    def alpha(self) -> float:
        return self.k / (self.rho * self.cp)


class IAPWSWater:
    """Proprieta valutate sull'isobara; non prosegue nello stato bifase.

    IAPWS97(P,T), IAPWS97(P,h) e IAPWS97(P,x) usano MPa, K e kJ/kg.
    """

    def __init__(self) -> None:
        try:
            from iapws import IAPWS97
        except ImportError as exc:
            raise RuntimeError(
                'Manca iapws. Installare sul proprio PC: python -m pip install iapws. '
                'Non sostituire le proprieta fisiche con approssimazioni per lo studio HEATREM.'
            ) from exc
        self._iapws = IAPWS97

    @lru_cache(maxsize=5000)
    def saturation_temperature_C(self, p_Pa: float) -> float:
        return float(self._iapws(P=float(p_Pa)/1e6, x=0).T - 273.15)

    @lru_cache(maxsize=10000)
    def state(self, t_C: float, p_Pa: float) -> WaterState:
        if t_C >= self.saturation_temperature_C(p_Pa) - 0.01:
            raise ValueError('Proprieta acqua liquida richieste in saturazione/bifase')
        if t_C < 0.01:
            raise ValueError('Temperatura sotto il campo liquido previsto dal modello')
        w = self._iapws(T=float(t_C) + 273.15, P=float(p_Pa)/1e6)
        d = WaterState(float(t_C), float(p_Pa), float(w.rho),
                       float(w.cp)*1000.0, float(w.h)*1000.0,
                       float(w.mu), float(w.k), float(w.alfav))
        if any(not math.isfinite(v) or v <= 0 for v in (d.rho,d.cp,d.mu,d.k)):
            raise ValueError('Proprieta termofisiche non ammissibili')
        return d

    @lru_cache(maxsize=1500)
    def saturation_properties(self,p_Pa):
        from boiling import SaturationState, surface_tension_iapws
        p=float(p_Pa)/1e6
        sat_l=self._iapws(P=p,x=0)
        sat_v=self._iapws(P=p,x=1)
        ts=float(sat_l.T)-273.15
        return SaturationState(ts,float(p_Pa),float(sat_l.rho),float(sat_v.rho),
                               float(sat_l.cp)*1e3,float(sat_l.mu),float(sat_l.k),
                               (float(sat_v.h)-float(sat_l.h))*1e3,
                               surface_tension_iapws(ts))

    @lru_cache(maxsize=25000)
    def temperature_from_h(self, h_Jkg: float, p_Pa: float) -> float:
        w = self._iapws(P=float(p_Pa)/1e6, h=float(h_Jkg)/1000.0)
        t = float(w.T - 273.15)
        if t >= self.saturation_temperature_C(p_Pa) - 0.01:
            raise ValueError('Stato interno a saturazione/bifase nel risolutore monofase')
        return t
