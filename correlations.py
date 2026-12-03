"""IAPWS properties and physical correlations for HEATREM.

Gnielinski 2013: internal tube flow; Churchill-Chu: isolated horizontal cylinder.
Bergles-Rohsenow: ONB; Rohsenow + PRHR 2022 Eq. 5: subcooled boiling.
Selectable evaporation correlations for the free surface.
Free surface: natural/forced convection, Ackermann film correction and radiation.
Sources, assumptions and applicability ranges: docs/model/ (Chapters 3, 4, 6 and 8)."""
from dataclasses import dataclass
from functools import lru_cache
from types import SimpleNamespace
from typing import Optional
import math
import warnings
import numpy as np
from iapws import IAPWS97, IAPWS95
from iapws.humidAir import Air


# ASHRAE Fundamentals (2025), Ch. 6, Table 3.
SHAH_SURFACE_T_C = (7.1, 94.2)
EVAPORATION_MODELS = ('sr-q', 'shah', 'rohwer', 'sr', 'ryan-harleman', 'adams')
SHAH_BASED_EVAPORATION = ('shah', 'sr', 'sr-q')
GNIELINSKI_TRANSITION_RE = (2300, 4000)
FORCED_PLATE_TRANSITION_RE = 5e5


@lru_cache(maxsize=5000)
def saturation_temperature(p_Pa):
    return float(IAPWS97(P=float(p_Pa)/1e6, x=0).T - 273.15)


@lru_cache(maxsize=10000)
def liquid_water(t_C, p_Pa):
    if not 0.01 <= t_C < saturation_temperature(p_Pa) - 0.01:
        raise ValueError("Water is outside the model's liquid domain")

    # IAPWS requires kelvin and MPa; model inputs are in degrees Celsius and Pa.
    w = IAPWS97(T=float(t_C)+273.15, P=float(p_Pa)/1e6)

    # Convert enthalpy and specific heat from kJ to J; other properties are in SI.
    values = dict(h=float(w.h)*1000, rho=float(w.rho), cp=float(w.cp)*1000,
                  mu=float(w.mu), k=float(w.k), beta=float(w.alfav))
    if any(not math.isfinite(values[k]) or values[k] <= 0 for k in ('rho','cp','mu','k')):
        raise ValueError('Invalid liquid-water properties')
    return SimpleNamespace(**values)


@lru_cache(maxsize=1500)
def saturation_state(p_Pa):
    p = float(p_Pa)/1e6
    liquid = IAPWS97(P=p, x=0)
    vapor = IAPWS97(P=p, x=1)
    t = float(liquid.T)-273.15
    return SaturationState(t, float(p_Pa), float(liquid.rho), float(vapor.rho),
                           float(liquid.cp)*1e3, float(liquid.mu), float(liquid.k),
                           (float(vapor.h)-float(liquid.h))*1e3, surface_tension_iapws(t))


def vapor(t_C):
    w = IAPWS97(T=float(t_C)+273.15, x=1)
    return float(w.h)*1000, float(w.P)*1e6


AIR_T_MIN_C = -45.0  # lower bound of the WMO over-water saturation formula


def _wmo_over_water_Pa(t_C):
    return 611.2*math.exp(17.62*t_C/(243.12+t_C))


@lru_cache(maxsize=10000)
def ambient_saturation_pressure(t_C):
    """Saturation pressure [Pa] that converts weather relative humidity into vapor pressure.

    Meteorological humidity is relative to liquid water also below 0 C (WMO-No. 8,
    Annex 4.B). Above the triple point this is IAPWS-97; below it the WMO over-water
    formula for supercooled water is scaled to match IAPWS-97 at 0.01 C."""
    t_C = float(t_C)
    if t_C >= 0.01:
        return vapor(t_C)[1]
    if t_C < AIR_T_MIN_C:
        raise ValueError(f'Air temperature below {AIR_T_MIN_C:g} C')
    return vapor(0.01)[1]*_wmo_over_water_Pa(t_C)/_wmo_over_water_Pa(0.01)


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
    def construct(cls, p, tmin, tmax, dt):
        ts = saturation_temperature(p)
        upper = min(tmax,ts-0.35)
        if upper <= tmin:
            raise ValueError('Invalid property-table interval')

        # Build the temperature grid and evaluate IAPWS at each point.
        x=np.linspace(tmin, upper, max(2,int(np.ceil((upper-tmin)/dt))+1))
        states=[liquid_water(float(v),float(p)) for v in x]
        return cls(x,*[np.array([getattr(s,k) for s in states]) for k in ('h','rho','cp','mu','k','beta')],ts,p)

    def _require_range(self,v,low,high,kind):
        a=np.asarray(v,dtype=float)
        if np.any(~np.isfinite(a)) or np.any(a<low-1e-9) or np.any(a>high+1e-9):
            raise ValueError(f'{kind} outside physical table: interval [{low:g}, {high:g}]')
        return a

    def at_t(self,t):
        val=self._require_range(t,self.t[0],self.t[-1],'Temperature')
        return {k:np.interp(val,self.t,getattr(self,k)) for k in ('h','rho','cp','mu','k','beta')}

    def at_h(self,h,solver_trial=False):
        # Only intermediate LSODA stages may try enthalpies beyond an event.
        # Do not use this extension for output, accepted solutions or valid physics.
        if solver_trial:
            val=np.clip(np.asarray(h,dtype=float),self.h[0],self.h[-1])
        else:
            val=self._require_range(h,self.h[0],self.h[-1],'Enthalpy')

        # Interpolate temperature from specific enthalpy.
        return np.interp(val,self.h,self.t)

    def h_from_t(self,t):
        val=self._require_range(t,self.t[0],self.t[-1],'Temperature')
        return np.interp(val,self.t,self.h)



def gnielinski_turbulent_nu(re,pr):
    """Turbulent Gnielinski for a smooth tube, 4000<=Re<=5e6; 0.5<=Pr<=2000."""
    import numpy as np
    re = np.asarray(re, dtype=float)
    pr = np.asarray(pr, dtype=float)
    if np.any(re<GNIELINSKI_TRANSITION_RE[1]) or np.any(pr<=0):
        raise ValueError('Turbulent Gnielinski requires Re>=4000')

    # Evaluate the Darcy friction factor used by the Gnielinski correlation.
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
        raise ValueError('Invalid laminar Re/Pr/Nu')

    # Evaluate the turbulent endpoint at Re=4000 for the transition interpolation.
    laminar_end, turbulent_start = GNIELINSKI_TRANSITION_RE
    endpoint=gnielinski_turbulent_nu(np.full(R.shape,turbulent_start),P)
    current=gnielinski_turbulent_nu(np.maximum(R,turbulent_start),P)

    # The weight increases linearly from zero to one over Re=2300..4000.
    gamma=np.clip((R-laminar_end)/(turbulent_start-laminar_end),0,1)

    # Select laminar, interpolated or turbulent Nusselt according to Reynolds.
    return np.where(R<=laminar_end,nu_laminar,
                    np.where(R>=turbulent_start,current,(1-gamma)*nu_laminar+gamma*endpoint))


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
        raise ValueError('Temperature at or above critical for IAPWS surface tension')
    return 0.2358 * tau**1.256 * (1 - 0.625*tau)


def rohsenow_saturated_heatflux(wall_T_C, saturation: SaturationState,
                               Csf:float=0.013, exponent_n:float=1.0):
    """W/m2, saturated nucleate pool boiling, base saturated-liquid properties."""

    # Wall superheat relative to saturation [K].
    dt = np.maximum(np.asarray(wall_T_C, dtype=float) - saturation.temperature_C, 0.0)

    # Prandtl number from saturated-liquid properties.
    pr = saturation.cp_liquid*saturation.mu_liquid/saturation.k_liquid

    # Rohsenow prefactor from viscosity, latent enthalpy and surface tension.
    scale = (saturation.mu_liquid*saturation.h_fg *
             math.sqrt(9.80665 * (saturation.rho_liquid-saturation.rho_vapor)/saturation.sigma))

    # Evaluate the dimensionless Rohsenow term, then cube it.
    b = saturation.cp_liquid * dt / (Csf * saturation.h_fg * pr**exponent_n)
    return scale*b**3


def bergles_rohsenow_superheat_K(q_onb_W_m2, p_Pa):
    """PRHR 2022 Eq. 4. q[W/m2], p[Pa] -> delta T [K].

    0.556*(556.3*q/p**1.156)**(0.3538*p**0.0234)
    The pressure exponent is empirical and dimensioned; do not convert p to bar."""
    p=float(p_Pa)
    if p <= 0:
        raise ValueError('ONB pressure must be positive')
    q=np.maximum(np.asarray(q_onb_W_m2,dtype=float),0.0)
    return 0.556*np.power(556.3*q/p**1.156,0.3538*p**0.0234)


def zuber_saturated_chf_W_m2(saturation:SaturationState):
    """Large saturated-pool CHF: reference estimate retained only as a diagnostic."""
    return (0.131*saturation.h_fg*math.sqrt(saturation.rho_vapor)*
            (saturation.sigma*9.80665*(saturation.rho_liquid-saturation.rho_vapor))**0.25)


def natural_convection_flux(wall_T_C, pool_T_C, outer_D_m, pool_table):
    """Churchill-Chu for an isolated horizontal cylinder, liquid water at the film.

    Film properties must remain inside the tabulated liquid range.
    No clipping is used to invent valid properties; wall-temperature
    exploration must stay within the permitted domain."""
    tw=np.asarray(wall_T_C,dtype=float)

    # Evaluate properties at the mean wall/bulk film temperature.
    tfilm=(tw+float(pool_T_C))/2
    props=pool_table.at_t(tfilm)  # strict range check

    # Kinematic viscosity [m2/s].
    nu=props['mu']/props['rho']

    # Thermal diffusivity [m2/s].
    alpha=props['k']/(props['rho']*props['cp'])

    # Prandtl number at the film state.
    pr=props['cp']*props['mu']/props['k']
    if np.any(props['beta']<=0):
        raise ValueError('WATER_DENSITY_ANOMALY: base Churchill-Chu model is not applicable')

    # Rayleigh: buoyancy relative to viscous and thermal diffusion.
    ra=(9.80665*props['beta']*np.abs(tw-pool_T_C)*outer_D_m**3/
        (nu*alpha))

    # Churchill-Chu Nusselt for an isolated horizontal cylinder.
    Nu=(0.60+0.387*np.maximum(ra,0)**(1/6)/
        (1+(0.559/pr)**(9/16))**(8/27))**2

    # Convert Nusselt to the external HTC [W/(m2 K)].
    h_o=Nu*props['k']/outer_D_m

    # Multiply HTC by temperature difference to obtain convective heat flux [W/m2].
    return h_o*(tw-pool_T_C),h_o,ra,False



def onb_threshold(T_b, p_Pa, D_o_m, table):
    """Original bisection, without alternative thresholds or artificial smoothing."""
    tsat = saturation_state(p_Pa).temperature_C

    # Find the wall temperature satisfying the Bergles-Rohsenow superheat relation.
    def f(tw):
        q, _, _, _ = natural_convection_flux(tw, T_b, D_o_m, table)
        return tw-tsat-float(bergles_rohsenow_superheat_K(q, p_Pa))

    # Bracket between saturation and the maximum allowed by film properties.
    lo = tsat
    hi = min(lo+100, 2*table.t[-1]-T_b-1e-7)
    if hi <= lo or f(hi) < 0:
        raise ValueError('Cannot bracket ONB threshold: check inputs')

    # Halve the interval 35 times to locate the ONB threshold.
    for _ in range(35):
        mid = (lo+hi)/2
        if f(mid) >= 0:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def external_heat_transfer(T_w_o, T_b, p_Pa, c, table, onset=None, assigned_onb_branch=None):
    """Heat flux [W/m2]: natural convection, then PRHR above the ONB threshold."""
    sat = saturation_state(p_Pa)
    if T_b >= sat.temperature_C:
        raise ValueError('Saturated pool boiling is not modeled')

    # First evaluate the natural-convection heat flux [W/m2].
    q_NC, h_o, ra, _ = natural_convection_flux(T_w_o, T_b, c.D_o_m, table)

    # Determine the wall temperature at onset of boiling [C].
    if onset is None:
        onset = onb_threshold(T_b, p_Pa, c.D_o_m, table)

    # Identify cells whose wall has reached the ONB threshold.
    active = np.asarray(T_w_o) >= onset
    if assigned_onb_branch is not None:
        # Explicit selector for the stratified step; both heat-flux laws are unchanged.
        # At saturation PRHR equals q_NC; below saturation use natural convection.
        active = np.asarray(assigned_onb_branch) & (np.asarray(T_w_o) >= sat.temperature_C)

    # Evaluate the saturated nucleate-boiling Rohsenow reference [W/m2].
    q_NB = rohsenow_saturated_heatflux(T_w_o, sat, c.C_sf, c.n_R)

    # Convective term subtracted in the PRHR formula.
    q_sat_NC = h_o*np.maximum(np.asarray(T_w_o)-sat.temperature_C, 0)

    # Above ONB use PRHR quadrature; below ONB retain natural convection.
    q = np.where(active, np.hypot(q_NC, q_NB-q_sat_NC), q_NC)

    # The increment above convection is not a vapor mass source.
    return q, np.maximum(q-q_NC, 0), active, onset, ra, sat


def evaporation_model(c):
    """Read the selection, using Shah for configurations predating the selector."""
    model = getattr(c, 'evaporation_model', 'shah')
    if model not in EVAPORATION_MODELS:
        raise ValueError(f'evaporation_model: choose {", ".join(EVAPORATION_MODELS)}')
    return model


def evaporation(T, c, area, p_v_a, solver_trial=False):
    """Return outgoing vapor mass [kg/s] and enthalpy power [W]; no mass from bubbles."""
    # Vapor enthalpy [J/kg] and surface saturation pressure [Pa].
    T = float(T)
    hv, pv = vapor(T)
    p = c.p_a_Pa
    if pv >= p or p_v_a >= p:
        raise ValueError('Invalid vapor pressure')
    # Net condensation (pv < p_v_a) is not modeled: every law returns zero flux.

    model = evaporation_model(c)
    flux = _evaporation_flux(T, c.T_a_C, p, pv, p_v_a, c.u_m_s, model, area)
    me = area*flux/3600.0
    return me, me*hv, hv


# Ryan, Harleman and Stolzenbach (1974) Eq. 16; Adams, Cosler and Helfrich (1990)
# Eq. 4, 7-10, 24 and 29. Constants as in Data/HEATREM_Evaporazione_Campagne.xlsx.
_WIND_EXPONENT, _WIND_H_GIVEN, _WIND_H_RH = 1/7, 0.3, 2.0  # Shah (2023) Eq. 8: u_m_s is at 0.3 m
_RH_LAMBDA, _RH_B0 = 2.7, 3.2                # W/(m2 mbar K^1/3), W s/(m3 mbar)
_ADAMS_A, _ADAMS_B, _ADAMS_AREA_EXP = 2.7, 5.1, -0.05  # Eq. 29; Harbeck area term, area in ha
_VIRTUAL_K = 0.378                           # T_v = T/(1-0.378 e/p)
_ADAMS_SKIN = ((37.5, 0.8), (67.0, 1.8))     # p. 427-428: (T_s degC, skin cooling K)
_ADAMS_C, _AIR_PR, _AIR_P_PROPERTIES, _R_DRY_AIR = 265.9, 0.71, 101325.0, 287.042
_SUTHERLAND = (1.716e-5, 273.15, 110.4)      # air viscosity: mu_0 [Pa s], T_0 [K], S [K]


def _latent_heat_adams(T_C):
    """Adams (1990) Eq. 4, (597.2-0.571 T) kcal/kg, in J/kg."""
    return (597.2-0.571*T_C)*4186.8


def _adams_free_coefficient(T_w, T_a, p_v_a, p):
    """Adams (1990) Eq. 7-10: free-convection coefficient C~ [W/(m2 mbar K^1/3)]."""
    (T1, dT1), (T2, dT2) = _ADAMS_SKIN
    T_s = T_w-max(0.0, dT1+(T_w-T1)*(dT2-dT1)/(T2-T1))
    p_s, p_w = vapor(T_s)[1], vapor(T_w)[1]
    T_av = (T_a+273.15)/(1-_VIRTUAL_K*p_v_a/p)
    T_f = (T_s+T_a)/2+273.15
    mu0, T0, S = _SUTHERLAND
    nu = mu0*(T_f/T0)**1.5*(T0+S)/(T_f+S)/(_AIR_P_PROPERTIES/(_R_DRY_AIR*T_f))
    C = _ADAMS_C*(597.2-0.571*T_s)/(T_s+273.15)*(nu/(_AIR_PR**2*T_av))**(1/3)
    G = (p_s-p_v_a)/(p_w-p_v_a) if p_w > p_v_a else 1.0
    J = 1-((T_s+273.15)/(T_a+273.15)-1)/(p_s/p_v_a-1) if p_v_a > 0 else 1.0
    return C*G*J


@lru_cache(maxsize=1)
def _adams_reference_coefficient():
    """C~ at T_w = T_a = 25 degC, RH 50 %, 101325 Pa (Adams Fig. 2, case 1), rounded as in the workbook."""
    return round(_adams_free_coefficient(25.0, 25.0, 0.5*vapor(25.0)[1], 101325.0), 4)


def _free_convection_factor(T_w, T_a, p_v_a, p):
    """f_T: Adams (1990) p. 428 reduction of the 2.7 free term above about 25 degC, in [0, 1]."""
    if T_w <= T_a:
        return 1.0
    return min(1.0, max(0.0, _adams_free_coefficient(T_w, T_a, p_v_a, p)/_adams_reference_coefficient()))


def _evaporation_flux(T, T_a, p, pv, p_v_a, u, model, area):
    """Evaluate the selected law in kg/(m2 h) at the supplied vapor pressures."""
    delta_p = max(pv-p_v_a, 0.0)
    if model in ('ryan-harleman', 'adams'):
        # Heat flux in W/m2 with pressure difference in mbar; wind brought to 2 m.
        virtual_s = (T+273.15)/(1-_VIRTUAL_K*pv/p)
        virtual_a = (T_a+273.15)/(1-_VIRTUAL_K*p_v_a/p)
        u2 = u*(_WIND_H_RH/_WIND_H_GIVEN)**_WIND_EXPONENT
        free = _free_convection_factor(T, T_a, p_v_a, p)*max(virtual_s-virtual_a, 0.0)**(1/3)
        if model == 'ryan-harleman':
            coefficient = _RH_LAMBDA*free+_RH_B0*u2
        else:
            coefficient = math.hypot(_ADAMS_A*free, _ADAMS_B*(area/1e4)**_ADAMS_AREA_EXP*u2)
        return coefficient*(delta_p/100)*3600/_latent_heat_adams(T)

    rohwer = (1.37511e-4+8.24938e-5*u)*delta_p
    if model == 'rohwer':
        return rohwer

    # Vapor/dry-air mass ratios at the surface and in the surroundings.
    w0 = 0.621945*pv/(p-pv)
    wa = 0.621945*p_v_a/(p-p_v_a)

    # Dry-air-component densities at the surface and in ambient air [kg/m3].
    rho_s = (p-pv)/(287.05*(T+273.15))
    rho_a = (p-p_v_a)/(287.05*(T_a+273.15))

    # Shah natural-convection evaporation [kg/(m2 h)].
    e_nat = 35*rho_s*max(rho_a-rho_s, 0.0)**(1/3)*max(w0-wa, 0.0)

    if model == 'sr' or (model == 'sr-q' and u > 0):
        return max(e_nat, rohwer)
    # SR-q at zero imposed wind uses the full Shah still-air estimate.
    e_forced = 5e-5*delta_p*(max(u, 0.12)/0.12)**0.8
    return max(e_nat, e_forced)


def moist_air_density(T_C, p, pv):
    """Ideal dry-air/vapor mixture: total density [kg/m3], distinct from Shah's rho_d."""
    return ((p-pv)/287.05+pv/461.526)/(T_C+273.15)


def moist_air_properties(T_C, p, pv):
    """Gas-film properties: ideal gases, Wilke (mu), Wassiljewa-Mason-Saxena (k).

    Pure air uses the Lemmon formulation in iapws; IAPWS95 vapor is evaluated
    in the dilute limit (rho=1e-6 kg/m3). Mixture cp is per kg of moist gas.
    Film composition is prescribed; fog formation is not solved."""
    if not 0 <= pv < p or not AIR_T_MIN_C <= T_C <= 200:
        raise ValueError(f'Moist-air properties outside domain: {AIR_T_MIN_C:g}..200 C, 0<=pv<p')
    air = Air(T=T_C+273.15, P=p/1e6)
    with warnings.catch_warnings():
        # Below 0.01 C the dilute-vapor state is an IAPWS-95 extrapolation (gas-film only).
        warnings.filterwarnings('ignore', 'Using extrapolated values')
        steam = IAPWS95(T=T_C+273.15, rho=1e-6)
    x = np.array([1-pv/p, pv/p])
    W_l = np.array([28.96546, 18.01528])
    mu = np.array([air.mu, steam.mu])
    k = np.array([air.k, steam.k])

    # The same Phi_lk interaction factor is used for viscosity and conductivity.
    phi = (1+np.sqrt(mu[:, None]/mu[None, :])
           *(W_l[None, :]/W_l[:, None])**0.25)**2 \
          /np.sqrt(8*(1+W_l[:, None]/W_l[None, :]))
    denominators = phi @ x
    Y_l = x*W_l/(x @ W_l)
    return dict(mu=float(np.sum(x*mu/denominators)),
                k=float(np.sum(x*k/denominators)),
                cp=float(Y_l @ np.array([air.cp, steam.cp]))*1000,
                cp_v=float(steam.cp)*1000,
                rho=moist_air_density(T_C, p, pv))


def air_property_table(c, p_v_a, surface_bounds=None):
    """Tabulate gas-film properties, preserving the grid within Shah's range."""
    low, high = SHAH_SURFACE_T_C
    step = c.property_table_step_C
    t = np.linspace(low, high, int(np.ceil((high-low)/step))+1)
    if surface_bounds is not None:
        bottom, top = surface_bounds
        if bottom < low:
            t = np.concatenate((np.linspace(bottom, low, int(np.ceil((low-bottom)/step))+1)[:-1], t))
        if top > high:
            t = np.concatenate((t, np.linspace(high, top, int(np.ceil((top-high)/step))+1)[1:]))
        t = np.unique(np.clip(t, bottom, top))
    else:
        t = t[t < saturation_temperature(c.p_a_Pa)]
    states = [moist_air_properties((T+c.T_a_C)/2, c.p_a_Pa,
                                (vapor(float(T))[1]+p_v_a)/2) for T in t]
    return dict(t=t, **{k: np.array([s[k] for s in states])
                       for k in ('mu', 'k', 'cp', 'cp_v', 'rho')})


def combine_convection(h_n, h_f, model):
    """Combine dimensional HTCs, each evaluated with its own characteristic length."""
    if model == 'combined':
        return (h_n**3.5+h_f**3.5)**(1/3.5)
    if model == 'maximum':
        return max(h_n, h_f)
    raise ValueError('Mixed convection: choose combined or maximum')


def F_A(phi):
    """Positive evaporation: phi/expm1(phi), with unit limit at zero flux."""
    if math.isnan(phi) or phi < 0:
        raise ValueError('Ackermann requires nonnegative evaporation')
    if math.isinf(phi):
        return 0.0
    if phi < 1e-6:
        return 1-phi/2+phi**2/12
    # Equivalent expression avoiding overflow at high outgoing flux.
    return phi*math.exp(-phi)/(-math.expm1(-phi))


def atmospheric_heat_transfer(T, c, area, p_v_a, m_dot_ev, table, solver_trial=False):
    """Sensible and radiative powers [W], positive out of the free surface."""
    T = float(T)
    p_v_s = vapor(T)[1]
    if table['t'].size and table['t'][0] <= T <= table['t'][-1]:
        props = {k: float(np.interp(T, table['t'], table[k]))
                 for k in ('mu', 'k', 'cp', 'cp_v', 'rho')}
    else:
        props = moist_air_properties((T+c.T_a_C)/2, c.p_a_Pa, (p_v_s+p_v_a)/2)
    nu = props['mu']/props['rho']
    alpha = props['k']/(props['rho']*props['cp'])
    pr = nu/alpha

    # Buoyancy includes both temperature and air-composition effects.
    rho_s = moist_air_density(T, c.p_a_Pa, p_v_s)
    rho_a = moist_air_density(c.T_a_C, c.p_a_Pa, p_v_a)
    L_n = area/(2*(c.b_m+c.l_m))
    ra = 9.80665*L_n**3*abs(rho_a-rho_s)/(props['rho']*nu*alpha)
    unstable = rho_s < rho_a
    if unstable:
        Nu_n = 0.54*ra**0.25 if ra < 1e7 else 0.15*ra**(1/3)
        ra_min, ra_max = 1e4, 1e11
    else:
        Nu_n = 0.27*ra**0.25
        ra_min, ra_max = 1e5, 1e10
    h_n = props['k']*Nu_n/L_n

    # Isothermal plate: wind-path length, distinct from A_p/perimeter.
    L_f = c.L_f_m
    re = c.u_m_s*L_f/nu
    Nu_f = (0.664*math.sqrt(re) if re <= FORCED_PLATE_TRANSITION_RE
            else 0.037*re**0.8-871)*pr**(1/3)
    h_f = props['k']*Nu_f/L_f
    h0 = combine_convection(h_n, h_f, c.mixed_convection_model)

    # The evaporation model supplies the mass flux; Ackermann corrects sensible heat only.
    phi = (m_dot_ev/area*props['cp_v']/h0 if h0 > 0
           else (math.inf if m_dot_ev > 0 else 0.0))
    factor = F_A(phi)
    h = h0*factor
    Q_conv = area*h*(T-c.T_a_C)
    Q_rad = c.epsilon*5.670374419e-8*area*(
        (T+273.15)**4-(c.T_r_C+273.15)**4)
    return dict(Q_conv=Q_conv, Q_rad=Q_rad,
                h_n=h_n, h_f=h_f, h0=h0, h=h,
                phi=phi, F_A=factor, Ra=ra, Re=re, Pr=pr,
                natural_Ra_range=(ra_min, ra_max),
                natural_out_of_range=ra > 0 and not ra_min <= ra <= ra_max,
                forced_out_of_range=any(check.margin < 0 for check in forced_plate_checks(re, pr)))


@dataclass(frozen=True)
class ValidityCheck:
    quantity: str
    value: float
    lower: Optional[float]
    upper: Optional[float]
    action: str = 'extrapolating'  # what warn mode does beyond the bound

    @property
    def margin(self):
        """Signed distance scaled by the corresponding bound."""
        lower = math.inf if self.lower is None else (self.value-self.lower)/max(abs(self.lower), 1e-12)
        upper = math.inf if self.upper is None else (self.upper-self.value)/max(abs(self.upper), 1e-12)
        return min(lower, upper)

    def describe(self):
        if self.lower is None:
            limit = f'maximum {self.upper:g}'
        elif self.upper is None:
            limit = f'minimum {self.lower:g}'
        else:
            limit = f'range {self.lower:g} to {self.upper:g}'
        return f'{self.quantity} = {self.value:.6g} ({limit})'


def forced_plate_checks(re, pr):
    if re > 0:
        yield ValidityCheck('Forced surface convection Re', re, None, 1e8)
        yield ValidityCheck('Forced surface convection Pr', pr, 0.6,
                            60 if re > FORCED_PLATE_TRANSITION_RE else None)


def correlation_checks(T_s, re, pr, ra, atmosphere, model='shah'):
    """Published empirical ranges for the branches used in the current state."""
    # Incropera et al., Eqs. (8.62) and (8.21); transition uses this same Pr range.
    turbulent_pr = pr[re > GNIELINSKI_TRANSITION_RE[0]]
    yield ValidityCheck('Gnielinski Re (maximum cell)', float(np.max(re)), None, 5e6)
    if turbulent_pr.size:
        yield ValidityCheck('Gnielinski Pr (minimum cell)', float(np.min(turbulent_pr)), 0.5, None)
        yield ValidityCheck('Gnielinski Pr (maximum cell)', float(np.max(turbulent_pr)), None, 2000)

    # Churchill and Chu, Eq. (10) and conclusion 3; Incropera et al., Eq. (9.34).
    # A zero wall-to-water difference gives zero heat flux by definition.
    active_ra = ra[ra > 0]
    if active_ra.size:
        yield ValidityCheck('Churchill–Chu Ra (minimum cell)', float(np.min(active_ra)), 1e-6, None)
        yield ValidityCheck('Churchill–Chu Ra (maximum cell)', float(np.max(active_ra)), None, 1e12)

    # Incropera et al., Eqs. (9.30)–(9.32) and (7.30)/(7.38).
    if atmosphere['Ra'] > 0:
        yield ValidityCheck('Natural surface convection Ra', atmosphere['Ra'], *atmosphere['natural_Ra_range'])
    yield from forced_plate_checks(atmosphere['Re'], atmosphere['Pr'])

    # ASHRAE Fundamentals (2025), Ch. 6, Table 3: envelope of the data.
    if model in SHAH_BASED_EVAPORATION:
        yield ValidityCheck('Shah surface water temperature [C]', T_s, *SHAH_SURFACE_T_C)


def film_check(T_s, T_a):
    """Below the triple point the gas-film vapor properties extrapolate IAPWS-95."""
    yield ValidityCheck('Gas-film temperature [C]', (T_s+T_a)/2, 0.01, None,
                        action='IAPWS-95 dilute-vapor properties extrapolated')


def condensation_check(T_s, p_v_a):
    """Net condensation starts when surface vapor pressure falls below the ambient one."""
    if p_v_a > 0:
        yield ValidityCheck('Surface condensation p_v,s/p_v,a', vapor(T_s)[1]/p_v_a, 1, None,
                            action='condensation not modeled, zero mass and latent flux')


def shah_input_checks(c, area):
    """Time-independent parts of the ASHRAE Table 3 envelope."""
    yield ValidityCheck('Shah air temperature [C]', c.T_a_C, 6.3, 269)
    yield ValidityCheck('Shah relative humidity [%]', 100*c.relative_humidity, 0, 98)
    yield ValidityCheck('Shah wind speed [m/s]', c.u_m_s, 0, 8.5)
    yield ValidityCheck('Shah free-surface area [m^2]', area, 0.022, 525)
