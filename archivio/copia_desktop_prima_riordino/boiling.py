"""Boiling esterno HEATREM v1 - modello RIDOTTO, senza vapour transport.

Riferimenti:
- Bergles-Rohsenow ONB come riportata in Transient analysis and optimization
  of passive residual-heat removal heat exchanger in advanced nuclear power plant
  (2022), Eq.4, con q in W/m2 e p in Pa (unità DA NON cambiare).
- Rohsenow pool boiling: MIT Heat Transfer Lab report (1951), cfr Eq. 8-9 (2022).
- Pool boiling sottoraffreddato PRHR Eq.5 (2022):
  sqrt(q_NC^2+(q_NB-q_sat,NC)^2), senza raccordi artificiali.
  Discontinuita' eventuali sono diagnosticate, non corrette di nascosto.
- Zuber CHF in acqua SATURA NON confinata: diagnostica di ordine grandezza,
  NON limite ingegneristico e NON correlazione valida per tubo confinato.

NESSUNA massa di vapore sulla superficie libera viene dedotta da q_NB.
Il coefficiente Csf e lo stato di superficie sono incerti. Variarlo in sensitivity.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from functools import lru_cache
import numpy as np


@dataclass(frozen=True)
class SaturationState:
    temperature_C: float
    pressure_Pa: float
    rho_liquid: float
    rho_vapor: float
    cp_liquid: float
    mu_liquid: float
    k_liquid: float
    h_fg: float
    sigma: float


def surface_tension_iapws(T_C: float) -> float:
    """IAPWS R1-76 (2014), pure-water surface tension, SI N/m."""
    tau = 1 - (float(T_C) + 273.15) / 647.096
    if tau <= 0:
        raise ValueError('Temperatura a/sopra critica per sigma IAPWS')
    return 0.2358 * tau**1.256 * (1 - 0.625*tau)


def rohsenow_saturated_heatflux(wall_T_C, saturation: SaturationState,
                               Csf:float=0.013, exponent_n:float=1.0):
    """W/m2, saturated nucleate pool boiling, base saturated-liquid properties."""
    dt = np.maximum(np.asarray(wall_T_C, dtype=float) - saturation.temperature_C, 0.0)
    pr = saturation.cp_liquid*saturation.mu_liquid/saturation.k_liquid
    scale = (saturation.mu_liquid*saturation.h_fg *
             math.sqrt(9.80665 * (saturation.rho_liquid-saturation.rho_vapor)/saturation.sigma))
    b = saturation.cp_liquid * dt / (Csf * saturation.h_fg * pr**exponent_n)
    return scale*b**3


def bergles_rohsenow_superheat_K(q_onb_W_m2, p_Pa):
    """Correlazione PRHR 2022 Eq.4. q[W/m2], p[Pa] -> delta T [K].

    0.556*(556.3*q/p**1.156)**(0.3538*p**0.0234)
    Pressure exponent is empirical and dimensioned; DON'T convert p to bar.
    """
    p=float(p_Pa)
    if p<=0:raise ValueError('Pressione ONB non positiva')
    q=np.maximum(np.asarray(q_onb_W_m2,dtype=float),0.0)
    return 0.556*np.power(556.3*q/p**1.156,0.3538*p**0.0234)


def zuber_saturated_chf_W_m2(saturation:SaturationState):
    """CHF saturo grande piscina: stima proxy conservata soltanto per diagnostica."""
    return (0.131*saturation.h_fg*math.sqrt(saturation.rho_vapor)*
            (saturation.sigma*9.80665*(saturation.rho_liquid-saturation.rho_vapor))**0.25)


def natural_convection_flux(wall_T_C, pool_T_C, outer_D_m, pool_table):
    """Churchill-Chu cilindro orizzontale isolato, acqua liquida al film.

    IMPORTANTE: se il film richiede proprietà fuori dall'intervallo liquido
    tabulato, questo modello NON inventa un valore con clipping.
    L'esplorazione di Tw deve restare in un dominio consentito.
    """
    tw=np.asarray(wall_T_C,dtype=float)
    tfilm=(tw+float(pool_T_C))/2
    props=pool_table.at_t(tfilm)  # strict range check
    nu=props['mu']/props['rho']
    alpha=props['k']/(props['rho']*props['cp'])
    pr=props['cp']*props['mu']/props['k']
    if np.any(props['beta']<=0):
        raise ValueError('ANOMALIA_DENSITA_ACQUA: Churchill-Chu base non applicabile')
    ra=(9.80665*props['beta']*np.abs(tw-pool_T_C)*outer_D_m**3/
        (nu*alpha))
    Nu=(0.60+0.387*np.maximum(ra,0)**(1/6)/
        (1+(0.559/pr)**(9/16))**(8/27))**2
    ho=Nu*props['k']/outer_D_m
    return ho*(tw-pool_T_C),ho,ra,False


class ExternalBoiling:
    """Evaluates q''(Tw, Tpool). Local Tsat at tube TOP (conservative)."""
    def __init__(self,config,pool_table,water):
        self.cfg=config
        self.table=pool_table
        self.water=water
        self._sat_cache={}

    def sat(self,p_Pa):
        # Chiave pressione ESATTA; nessun arrotondamento numerico nascosto.
        pkey=float(p_Pa)
        if pkey not in self._sat_cache:
            self._sat_cache[pkey]=self.water.saturation_properties(pkey)
            if len(self._sat_cache)>1000:
                self._sat_cache.pop(next(iter(self._sat_cache)))
        return self._sat_cache[pkey]

    def onset_T(self,T_pool,p_Pa,sat):
        c=self.cfg
        if c.modello_onb=='surriscaldamento_fisso':
            return sat.temperature_C+c.onb_surriscaldamento_fisso_K
        # Trova Tw tale che q_NC(Tw,Tpool)=q_ONB(Tw,p) in Eq 4.
        def f(tw):
            q,_,_,_=natural_convection_flux(tw,T_pool,c.diametro_esterno_m,self.table)
            return tw-sat.temperature_C-float(bergles_rohsenow_superheat_K(q,p_Pa))
        lo=sat.temperature_C
        hi=min(lo+100, 2*self.table.t[-1]-T_pool-1e-7)
        if hi<=lo or f(hi)<0:
            raise ValueError('Soglia ONB non delimitabile: controllare input')
        for _ in range(35):
            mid=(lo+hi)/2
            if f(mid)>=0:hi=mid
            else:lo=mid
        return (lo+hi)/2

    def flux(self,Twall_C,Tpool_C,p_Pa, diagnostic:bool=False, onset_override=None):
        c=self.cfg
        tw=np.asarray(Twall_C,dtype=float)
        Tpool=float(Tpool_C)
        sat=self.sat(p_Pa)
        if Tpool >= sat.temperature_C:
            raise ValueError('BOILING_SATURO_NON_IMPLEMENTATO: arrestare modello piscina')
        qnc,ho,ra,film_clamp=natural_convection_flux(tw,Tpool,c.diametro_esterno_m,self.table)
        qtotal=qnc.copy()
        if not c.usa_boiling_esterno:
            onset=np.inf
            regime=np.zeros(tw.shape,dtype=np.int8)
        else:
            onset=float(onset_override) if onset_override is not None else self.onset_T(Tpool,p_Pa,sat)
            regime=np.zeros(tw.shape,dtype=np.int8)
            mask=tw>=onset
            # SOLTANTO subcooled pool boiling, modello PRHR 2022 Eq. 5.
            qnb=rohsenow_saturated_heatflux(tw,sat,c.csf_rohsenow,c.rohsenow_n)
            qsat_nc=ho*np.maximum(tw-sat.temperature_C,0)
            qcandidate=np.hypot(qnc,qnb-qsat_nc)
            regime[mask]=1
            # Nessun smoothstep 1 K, e nessun max(qnb,qnc) saturo.
            qtotal=np.where(mask,qcandidate,qnc)
        detail={}
        if diagnostic:
            qextra=np.maximum(qtotal-qnc,0.0)
            detail=dict(q_natural_W_m2=qnc,q_extra_W_m2=qextra,
                        t_onb_C=float(onset), t_sat_C=float(sat.temperature_C),
                        regime=regime, nu_convection_h_W_m2K=ho,
                        Ra=ra,film_clipped=film_clamp,
                        chf_saturated_proxy_W_m2=zuber_saturated_chf_W_m2(sat),
                        qratio_to_chf=np.max(np.maximum(qtotal,0))/zuber_saturated_chf_W_m2(sat))
        return qtotal,detail
