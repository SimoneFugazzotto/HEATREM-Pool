"""Proprieta IAPWS e correlazioni fisiche del modello HEATREM.

Gnielinski 2013: interno tubo; Churchill-Chu: cilindro orizzontale isolato.
Bergles-Rohsenow: innesco ONB; Rohsenow + PRHR 2022 Eq.5: subcooled boiling.
Shah 2023: evaporazione dalla sola superficie libera, 7.1..94.2 C.
Superficie libera: convezione naturale/forzata, film di Ackermann e irraggiamento.
Fonti, ipotesi e campi di applicazione in SCAMBI_ATMOSFERICI.md.
"""
from dataclasses import dataclass
from functools import lru_cache
from types import SimpleNamespace
import math
import numpy as np
from iapws import IAPWS97, IAPWS95
from iapws.humidAir import Air


@lru_cache(maxsize=5000)
def temperatura_saturazione(p_Pa):
    return float(IAPWS97(P=float(p_Pa)/1e6, x=0).T - 273.15)


@lru_cache(maxsize=10000)
def acqua(t_C, p_Pa):
    if not 0.01 <= t_C < temperatura_saturazione(p_Pa) - 0.01:
        raise ValueError('Acqua fuori dal campo liquido del modello')

    # IAPWS richiede kelvin e MPa; gli input del modello sono °C e Pa.
    w = IAPWS97(T=float(t_C)+273.15, P=float(p_Pa)/1e6)

    # Converto entalpia e calore specifico da kJ a J; le altre proprieta sono in SI.
    values = dict(h=float(w.h)*1000, rho=float(w.rho), cp=float(w.cp)*1000,
                  mu=float(w.mu), k=float(w.k), beta=float(w.alfav))
    if any(not math.isfinite(values[k]) or values[k] <= 0 for k in ('rho','cp','mu','k')):
        raise ValueError('Proprieta acqua non ammissibili')
    return SimpleNamespace(**values)


@lru_cache(maxsize=1500)
def saturazione(p_Pa):
    p = float(p_Pa)/1e6
    liquid = IAPWS97(P=p, x=0)
    vapor = IAPWS97(P=p, x=1)
    t = float(liquid.T)-273.15
    return SaturationState(t, float(p_Pa), float(liquid.rho), float(vapor.rho),
                           float(liquid.cp)*1e3, float(liquid.mu), float(liquid.k),
                           (float(vapor.h)-float(liquid.h))*1e3, surface_tension_iapws(t))


def vapore(t_C):
    w = IAPWS97(T=float(t_C)+273.15, x=1)
    return float(w.h)*1000, float(w.P)*1e6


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
        ts = temperatura_saturazione(p)
        upper = min(tmax,ts-0.35)
        if upper <= tmin:
            raise ValueError('Intervallo tabella impossibile')

        # Costruisco la griglia di temperatura e valuto IAPWS su ogni punto.
        x=np.linspace(tmin, upper, max(2,int(np.ceil((upper-tmin)/dt))+1))
        states=[acqua(float(v),float(p)) for v in x]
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
        # Solo gli stadi intermedi LSODA possono tentare h oltre un evento.
        # NON usare questa estensione per output, soluzioni o fisica valida.
        if solver_trial:
            val=np.clip(np.asarray(h,dtype=float),self.h[0],self.h[-1])
        else:
            val=self._require_range(h,self.h[0],self.h[-1],'Entalpia')

        # Interpolo la temperatura a partire dall'entalpia specifica.
        return np.interp(val,self.h,self.t)

    def h_from_t(self,t):
        val=self._require_range(t,self.t[0],self.t[-1],'Temperatura')
        return np.interp(val,self.t,self.h)



def gnielinski_turbulent_nu(re,pr):
    """Gnielinski turbolento su tubo liscio, 4000<=Re<=5e6; 0.5<=Pr<=2000."""
    import numpy as np
    re = np.asarray(re, dtype=float)
    pr = np.asarray(pr, dtype=float)
    if np.any(re<4000) or np.any(pr<=0):
        raise ValueError('Gnielinski turbolento utilizzato fuori dall ingresso Re>=4000')

    # Calcolo il fattore di attrito Darcy usato dalla correlazione Gnielinski.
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

    # Valuto il limite turbolento a Re=4000 per raccordare la transizione.
    endpoint=gnielinski_turbulent_nu(np.full(R.shape,4000.0),P)
    current=gnielinski_turbulent_nu(np.maximum(R,4000.0),P)

    # Il peso passa linearmente da 0 a 1 tra Re=2300 e Re=4000.
    gamma=np.clip((R-2300)/1700,0,1)

    # Scelgo Nusselt laminare, interpolato o turbolento secondo Reynolds.
    return np.where(R<=2300,nu_laminar,
                    np.where(R>=4000,current,(1-gamma)*nu_laminar+gamma*endpoint))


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

    # Calcolo il surriscaldamento della parete rispetto alla saturazione [K].
    dt = np.maximum(np.asarray(wall_T_C, dtype=float) - saturation.temperature_C, 0.0)

    # Calcolo Prandtl con le proprieta del liquido saturo.
    pr = saturation.cp_liquid*saturation.mu_liquid/saturation.k_liquid

    # Costruisco il prefattore di Rohsenow usando viscosita, calore latente e tensione superficiale.
    scale = (saturation.mu_liquid*saturation.h_fg *
             math.sqrt(9.80665 * (saturation.rho_liquid-saturation.rho_vapor)/saturation.sigma))

    # Calcolo il termine adimensionale di Rohsenow, poi lo elevo al cubo.
    b = saturation.cp_liquid * dt / (Csf * saturation.h_fg * pr**exponent_n)
    return scale*b**3


def bergles_rohsenow_superheat_K(q_onb_W_m2, p_Pa):
    """Correlazione PRHR 2022 Eq.4. q[W/m2], p[Pa] -> delta T [K].

    0.556*(556.3*q/p**1.156)**(0.3538*p**0.0234)
    Pressure exponent is empirical and dimensioned; DON'T convert p to bar.
    """
    p=float(p_Pa)
    if p <= 0:
        raise ValueError('Pressione ONB non positiva')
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

    # Valuto le proprieta alla temperatura di film, media tra parete e piscina.
    tfilm=(tw+float(pool_T_C))/2
    props=pool_table.at_t(tfilm)  # strict range check

    # Calcolo la viscosita cinematica [m²/s].
    nu=props['mu']/props['rho']

    # Calcolo la diffusivita termica [m²/s].
    alpha=props['k']/(props['rho']*props['cp'])

    # Calcolo Prandtl alle condizioni di film.
    pr=props['cp']*props['mu']/props['k']
    if np.any(props['beta']<=0):
        raise ValueError('ANOMALIA_DENSITA_ACQUA: Churchill-Chu base non applicabile')

    # Calcolo Rayleigh: galleggiamento rispetto alla diffusione viscosa e termica.
    ra=(9.80665*props['beta']*np.abs(tw-pool_T_C)*outer_D_m**3/
        (nu*alpha))

    # Ricavo Nusselt con Churchill-Chu per un cilindro orizzontale isolato.
    Nu=(0.60+0.387*np.maximum(ra,0)**(1/6)/
        (1+(0.559/pr)**(9/16))**(8/27))**2

    # Converto Nusselt nel coefficiente esterno h [W/(m² K)].
    ho=Nu*props['k']/outer_D_m

    # Moltiplico h per il salto termico: flusso convettivo [W/m²].
    return ho*(tw-pool_T_C),ho,ra,False



def soglia_onb(T_pool, p_Pa, diametro, table):
    """Bisezione originale, senza soglia alternativa o raccordi artificiali."""
    tsat = saturazione(p_Pa).temperature_C

    # Cerco la temperatura per cui il surriscaldamento soddisfa Bergles-Rohsenow.
    def f(tw):
        q, _, _, _ = natural_convection_flux(tw, T_pool, diametro, table)
        return tw-tsat-float(bergles_rohsenow_superheat_K(q, p_Pa))

    # Delimito la ricerca tra saturazione e massimo consentito dalle proprieta di film.
    lo = tsat
    hi = min(lo+100, 2*table.t[-1]-T_pool-1e-7)
    if hi <= lo or f(hi) < 0:
        raise ValueError('Soglia ONB non delimitabile: controllare input')

    # Dimezzo l'intervallo 35 volte per localizzare la soglia ONB.
    for _ in range(35):
        mid = (lo+hi)/2
        if f(mid) >= 0:
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2


def scambio_esterno(Twall, Tpool, p_Pa, c, table, onset=None, regime_assegnato=None):
    """Flusso W/m2: convezione, poi PRHR al superamento della soglia ONB."""
    sat = saturazione(p_Pa)
    if Tpool >= sat.temperature_C:
        raise ValueError('Boiling saturo non modellato')

    # Calcolo prima il solo flusso di convezione naturale [W/m²].
    qnc, ho, ra, _ = natural_convection_flux(Twall, Tpool, c.diametro_esterno_m, table)

    # Ricavo la temperatura di parete alla quale si innesca il boiling [°C].
    if onset is None:
        onset = soglia_onb(Tpool, p_Pa, c.diametro_esterno_m, table)

    # Segno le celle la cui parete ha raggiunto la soglia ONB.
    active = np.asarray(Twall) >= onset
    if regime_assegnato is not None:
        # Selettore esplicito del passo stratificato; le due leggi restano uguali.
        # A saturazione il ramo PRHR coincide con qnc: sotto resta convezione.
        active = np.asarray(regime_assegnato) & (np.asarray(Twall) >= sat.temperature_C)

    # Calcolo il riferimento Rohsenow per boiling nucleato saturo [W/m²].
    qnb = rohsenow_saturated_heatflux(Twall, sat, c.csf_rohsenow, c.rohsenow_n)

    # Calcolo il termine convettivo da sottrarre nella formula PRHR.
    qsat_nc = ho*np.maximum(np.asarray(Twall)-sat.temperature_C, 0)

    # Sopra ONB uso la quadratura PRHR; sotto ONB resta la convezione naturale.
    q = np.where(active, np.hypot(qnc, qnb-qsat_nc), qnc)

    # L'incremento rispetto alla convezione NON e una produzione di massa di vapore.
    return q, np.maximum(q-qnc, 0), active, onset, ra, sat


def evaporazione(T, c, area, p_aria_vapore, solver_trial=False):
    """Restituisce kg/s e W uscenti con il vapore; nessuna massa dalle bolle."""
    if not solver_trial and not 7.1-1e-8 <= float(T) <= 94.2+1e-8:
        raise ValueError('Shah fuori dominio: 7.1..94.2 C')
    # Solo le valutazioni provvisorie del solver possono oltrepassare un evento.
    T_safe = min(max(float(T), 7.1), 94.2) if solver_trial else float(T)

    # Ricavo entalpia del vapore [J/kg] e pressione di saturazione superficiale [Pa].
    hv, pv = vapore(T_safe)
    p = c.pressione_atm_Pa
    if pv >= p or p_aria_vapore >= p or (not solver_trial and pv < p_aria_vapore-1e-7):
        raise ValueError('Pressione vapore non valida o condensa non modellata')

    # Calcolo la differenza di pressione di vapore fra superficie e ambiente [Pa].
    delta_p = pv-p_aria_vapore

    # Calcolo il rapporto massa vapore / massa aria secca alla superficie e nell'ambiente.
    w0 = 0.621945*pv/(p-pv)
    wa = 0.621945*p_aria_vapore/(p-p_aria_vapore)

    # Calcolo la densita della componente aria secca alla superficie e nell'ambiente [kg/m³].
    rho_s = (p-pv)/(287.05*(T_safe+273.15))
    rho_a = (p-p_aria_vapore)/(287.05*(c.aria_t_C+273.15))

    # Shah: evaporazione per convezione naturale [kg/(m² h)].
    e_nat = 35*rho_s*max(rho_a-rho_s, 0.0)**(1/3)*max(w0-wa, 0.0)

    # Shah: evaporazione associata alla velocita dell'aria [kg/(m² h)].
    e_forz = 0.00005*max(delta_p, 0.0)*(max(c.vento_a_03m_m_s, 0.12)/0.12)**0.8

    # Scelgo il maggiore dei due contributi, moltiplico per l'area e converto in kg/s.
    me = area*max(e_nat, e_forz)/3600.0

    # La potenza uscente e portata per entalpia del vapore, non soltanto calore latente.
    return me, me*hv, hv


def densita_aria_umida(T_C, p, pv):
    """Miscela ideale aria secca/vapore: densita totale [kg/m3], non rho di Shah."""
    return ((p-pv)/287.05+pv/461.526)/(T_C+273.15)


def proprieta_aria_umida(T_C, p, pv):
    """Proprieta al film: gas ideali, Wilke (mu), Wassiljewa-Mason-Saxena (k).

    Aria pura dalla formulazione di Lemmon in iapws; vapore IAPWS95 nel limite
    diluito (rho=1e-6 kg/m3). cp della miscela e per kg di miscela umida.
    La composizione del film e assegnata: non risolvo formazione di nebbia.
    """
    if not 0 <= pv < p or not 273.16 <= T_C+273.15 <= 473.15:
        raise ValueError('Proprieta aria umida fuori campo: 0.01..200 C, 0<=pv<p')
    air = Air(T=T_C+273.15, P=p/1e6)
    steam = IAPWS95(T=T_C+273.15, rho=1e-6)
    x = np.array([1-pv/p, pv/p])
    moli = np.array([28.96546, 18.01528])
    mu = np.array([air.mu, steam.mu])
    k = np.array([air.k, steam.k])

    # Phi_ij e la stessa funzione di miscelamento per viscosita e conducibilita.
    phi = (1+np.sqrt(mu[:, None]/mu[None, :])
           *(moli[None, :]/moli[:, None])**0.25)**2 \
          /np.sqrt(8*(1+moli[:, None]/moli[None, :]))
    denominatori = phi @ x
    frazioni_massiche = x*moli/(x @ moli)
    return dict(mu=float(np.sum(x*mu/denominatori)),
                k=float(np.sum(x*k/denominatori)),
                cp=float(frazioni_massiche @ np.array([air.cp, steam.cp]))*1000,
                cp_vapore=float(steam.cp)*1000,
                rho=densita_aria_umida(T_C, p, pv))


def tabella_aria(c, p_aria_vapore):
    """Tabulo le proprieta al film in funzione di Ts, nel dominio di Shah."""
    t = np.linspace(7.1, 94.2, max(2, int(np.ceil(87.1/c.passo_tabella_proprieta_C))+1))
    stati = [proprieta_aria_umida((T+c.aria_t_C)/2, c.pressione_atm_Pa,
                                (vapore(float(T))[1]+p_aria_vapore)/2) for T in t]
    return dict(t=t, **{k: np.array([s[k] for s in stati])
                       for k in ('mu', 'k', 'cp', 'cp_vapore', 'rho')})


def combina_convezione(h_naturale, h_forzata, modello):
    """Combino coefficienti dimensionali, ciascuno con la propria lunghezza."""
    if modello == 'combinata':
        return (h_naturale**3.5+h_forzata**3.5)**(1/3.5)
    if modello == 'massimo':
        return max(h_naturale, h_forzata)
    raise ValueError('Convezione mista: scegliere combinata oppure massimo')


def fattore_ackermann(phi):
    """Evaporazione positiva: phi/expm1(phi), limite unitario senza flusso."""
    if math.isnan(phi) or phi < 0:
        raise ValueError('Ackermann richiede evaporazione non negativa')
    if math.isinf(phi):
        return 0.0
    if phi < 1e-6:
        return 1-phi/2+phi**2/12
    # Forma equivalente che evita overflow per forte flusso uscente.
    return phi*math.exp(-phi)/(-math.expm1(-phi))


def scambi_atmosfera(T, c, area, p_aria_vapore, portata_evaporata, table, solver_trial=False):
    """Potenze sensibile e radiativa [W], positive uscenti dalla superficie libera."""
    if not solver_trial and not 7.1-1e-8 <= T <= 94.2+1e-8:
        raise ValueError('Superficie fuori tabella aria: 7.1..94.2 C')
    T = float(np.clip(T, 7.1, 94.2)) if solver_trial else float(T)
    props = {k: float(np.interp(T, table['t'], table[k]))
             for k in ('mu', 'k', 'cp', 'cp_vapore', 'rho')}
    nu = props['mu']/props['rho']
    alpha = props['k']/(props['rho']*props['cp'])
    pr = nu/alpha

    # Il galleggiamento include sia la temperatura sia la composizione dell'aria.
    rho_s = densita_aria_umida(T, c.pressione_atm_Pa, vapore(T)[1])
    rho_a = densita_aria_umida(c.aria_t_C, c.pressione_atm_Pa, p_aria_vapore)
    L_n = area/(2*(c.piscina_lato_m+c.piscina_lungo_m))
    ra = 9.80665*L_n**3*abs(rho_a-rho_s)/(props['rho']*nu*alpha)
    instabile = rho_s < rho_a
    if instabile:
        Nu_n = 0.54*ra**0.25 if ra < 1e7 else 0.15*ra**(1/3)
        ra_min, ra_max = 1e4, 1e11
    else:
        Nu_n = 0.27*ra**0.25
        ra_min, ra_max = 1e5, 1e10
    h_n = props['k']*Nu_n/L_n

    # Piastra isoterma: lunghezza percorsa dal vento, non A/perimetro.
    L_f = c.lunghezza_superficie_vento_m
    re = c.vento_a_03m_m_s*L_f/nu
    Nu_f = (0.664*math.sqrt(re) if re <= 5e5 else 0.037*re**0.8-871)*pr**(1/3)
    h_f = props['k']*Nu_f/L_f
    h0 = combina_convezione(h_n, h_f, c.modello_convezione_mista)

    # Shah e gia il flusso di massa finale; Ackermann corregge solo il sensibile.
    phi = (portata_evaporata/area*props['cp_vapore']/h0 if h0 > 0
           else (math.inf if portata_evaporata > 0 else 0.0))
    fattore = fattore_ackermann(phi)
    h = h0*fattore
    Q_conv = area*h*(T-c.aria_t_C)
    Q_rad = c.emissivita_acqua*5.670374419e-8*area*(
        (T+273.15)**4-(c.temperatura_radiativa_C+273.15)**4)
    return dict(Q_convezione=Q_conv, Q_irraggiamento=Q_rad,
                h_naturale=h_n, h_forzata=h_f, h0=h0, h=h,
                phi=phi, fattore_ackermann=fattore, Ra=ra, Re=re, Pr=pr,
                naturale_fuori_campo=ra > 0 and not ra_min <= ra <= ra_max,
                forzata_fuori_campo=re > 0 and (re > 1e8 or not 0.6 <= pr <= 60))
