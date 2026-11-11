"""Correlazioni *monofase* selezionate per studio termico preliminare.

Fonti: Churchill-Chu (1975), Gnielinski (1976), trattazioni Incropera e VDI Heat Atlas.
Applicazione a serpentina confinata/curva e transizione Re richiede validazione.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from properties import WaterState


@dataclass(frozen=True)
class InternalHT:
    hi: float
    re: float
    pr: float
    nu: float
    friction_factor: float
    regime: str
    valid_gnielinski: bool


@dataclass(frozen=True)
class ExternalHT:
    ho: float
    ra: float
    pr: float
    nu: float
    film_T_C_used: float
    film_clipped: bool
    valid_churchill_chu: bool


def friction_darcy(re: float, roughness_m: float, diameter_m: float) -> float:
    """Fattore Darcy solo per Re laminare o turbolento.

    Il regime di transizione idraulica NON viene ricostruito artificialmente:
    lo studio della portata naturale e' escluso da questa versione. La
    transizione del Nusselt termico e' un problema diverso.
    """
    if re <= 0 or diameter_m <= 0 or roughness_m < 0:
        raise ValueError('Input idraulici non ammissibili')
    if re <= 2300:
        return 64.0/re
    if re < 4000:
        raise ValueError('Nessuna correlazione di attrito di transizione approvata')
    return (-1.8*math.log10(((roughness_m/diameter_m)/3.7)**1.11 + 6.9/re))**-2


def gnielinski_turbulent_nu(re,pr):
    """Gnielinski turbolento su tubo liscio, 4000<=Re<=5e6; 0.5<=Pr<=2000."""
    import numpy as np
    re=np.asarray(re,dtype=float);pr=np.asarray(pr,dtype=float)
    if np.any(re<4000) or np.any(pr<=0):
        raise ValueError('Gnielinski turbolento utilizzato fuori dall ingresso Re>=4000')
    f=(0.79*np.log(re)-1.64)**-2
    return (f/8)*(re-1000)*pr/(1+12.7*np.sqrt(f/8)*(np.power(pr,2/3)-1))


def gnielinski_2013_nusselt(re,pr,nu_laminar=3.66):
    """Gnielinski 2013 IJHMT 63, 134-140, interpolation Re=2300..4000.

    Nu_laminar=3.66: fully developed, isothermal wall approximation;
    heat-flux boundary / entrance-region effects NOT represented.
    """
    import numpy as np
    R,P=np.broadcast_arrays(np.asarray(re,dtype=float),np.asarray(pr,dtype=float))
    if np.any(R<=0) or np.any(P<=0) or nu_laminar<=0:
        raise ValueError('Re/Pr/Nu laminare non ammissibili')
    endpoint=gnielinski_turbulent_nu(np.full(R.shape,4000.0),P)
    current=gnielinski_turbulent_nu(np.maximum(R,4000.0),P)
    gamma=np.clip((R-2300)/1700,0,1)
    return np.where(R<=2300,nu_laminar,
                    np.where(R>=4000,current,(1-gamma)*nu_laminar+gamma*endpoint))


def internal_ht(state: WaterState, m_dot: float, di_m: float,
                roughness_m: float = 0, laminar_nu: float = 3.66) -> InternalHT:
    re=4.0*m_dot/(math.pi*di_m*state.mu)
    pr=state.pr
    if re<=2300:
        f=friction_darcy(re,roughness_m,di_m)
        regime='laminar'
    elif re<4000:
        f=math.nan  # nessun fattore d'attrito inventato in transizione
        regime='transition_gnielinski_2013'
    else:
        f=friction_darcy(re,roughness_m,di_m)
        regime='turbulent'
    nu=float(gnielinski_2013_nusselt(re,pr,laminar_nu))
    valid=(4000<=re<=5e6 and 0.5<=pr<=2000 and roughness_m==0)
    return InternalHT(nu*state.k/di_m,re,pr,nu,f,regime,valid)


def external_churchill_chu(t_wall_C: float, t_pool_C: float,
                            diameter_m: float, p_pool_Pa: float, water,
                            max_film_C: float | None = None) -> ExternalHT:
    if t_wall_C < t_pool_C - 1e-9:
        raise ValueError('Parete piu fredda della piscina: non previsto nel modello')
    film_C = (t_wall_C + t_pool_C)/2.0
    # Non usare clipping silenzioso di proprietà oltre saturazione.
    max_c = water.saturation_temperature_C(p_pool_Pa)-0.01
    if max_film_C is not None:
        max_c = min(max_c, max_film_C)
    if film_C>max_c:
        raise ValueError('Proprieta film esterno fuori dominio liquido')
    clipped = False
    film_used_C = film_C
    props = water.state(film_used_C, p_pool_Pa)
    delta_T = max(t_wall_C - t_pool_C, 0.0)
    ra = 9.80665 * max(props.beta, 0.0) * delta_T * diameter_m**3 / (props.nu * props.alpha)
    nu = (0.60 + 0.387 * ra**(1/6) /
          (1 + (0.559/props.pr)**(9/16))**(8/27))**2
    h_o = nu * props.k / diameter_m
    valid = 1e-5 <= ra <= 1e12 and not clipped
    return ExternalHT(h_o, ra, props.pr, nu, film_used_C, clipped, valid)
