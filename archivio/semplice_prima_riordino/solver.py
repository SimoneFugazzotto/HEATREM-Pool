"""Geometria, bilanci conservativi e integrazione del transitorio.

Stato: entalpie del circuito, entalpia e massa piscina, massa ed energia
evaporate, temperature delle due facce della parete della serpentina.
"""
import math
import numpy as np
from scipy.integrate import solve_ivp
import config
from correlations import (Table, acqua, temperatura_saturazione, vapore,
                          gnielinski_2013_nusselt, scambio_esterno, evaporazione,
                          zuber_saturated_chf_W_m2)


def controlla_input(c, L):
    """Controlli essenziali: nessuno switch per disattivare i limiti fisici."""
    positive = [L, c.durata_ore, c.output_ogni_s, c.max_passo_s, c.rtol,
                c.atol_entalpia_Jkg, c.atol_parete_K, c.passo_tabella_proprieta_C,
                c.portata_kg_s, c.pressione_secondario_bar_abs, c.pressione_atm_Pa,
                c.lunghezza_mandata_m, c.lunghezza_ritorno_m, c.lunghezza_riscaldata_m,
                c.piscina_lato_m, c.piscina_lungo_m, c.piscina_altezza_m,
                c.densita_parete_kg_m3, c.cp_parete_J_kgK, c.k_parete_W_mK]
    if not all(math.isfinite(v) and v > 0 for v in positive):
        raise ValueError('Geometria, proprieta e passi devono essere finiti e positivi')
    if not 0 < c.diametro_interno_m < c.diametro_esterno_m:
        raise ValueError('Diametri non validi')
    if not c.luce_fondo_m+c.diametro_esterno_m < c.piscina_livello_iniziale_m <= c.piscina_altezza_m:
        raise ValueError('Serpentina scoperta o livello oltre il bordo')
    if c.lunghezza_riscaldata_m > c.lunghezza_mandata_m:
        raise ValueError('Zona riscaldata oltre la mandata')
    cells = [c.n_celle_mandata, c.n_celle_serpentina, c.n_celle_ritorno]
    if any(not isinstance(n, int) or n < 2 for n in cells):
        raise ValueError('Servono almeno due celle intere per tratto')
    if not 7.1 <= c.piscina_t0_C < 94.2 or not 0 < c.umidita_relativa < 1:
        raise ValueError('Temperatura piscina o umidita fuori campo')
    if c.potenza_riscaldatore_kw < 0 or c.vento_a_03m_m_s < 0 or c.luce_fondo_m < 0:
        raise ValueError('Potenza, vento e luce fondo non possono essere negativi')
    if not 0.001 <= c.csf_rohsenow <= 0.1 or not 0.7 <= c.rohsenow_n <= 2:
        raise ValueError('Parametri Rohsenow non plausibili')
    if c.margine_pool_sat_K < 0.6:
        raise ValueError('Margine saturazione piscina minimo: 0.6 K')


def simula(L, c=config):
    controlla_input(c, L)

    # 1. Proprieta e geometria. Stessa tabulazione IAPWS del modello precedente.
    p_sec = c.pressione_secondario_bar_abs*1e5
    sec = Table.construct(p_sec, 0.05, min(350, temperatura_saturazione(p_sec)-0.36),
                          c.passo_tabella_proprieta_C)
    pool = Table.construct(c.pressione_atm_Pa, 0.05,
                           temperatura_saturazione(c.pressione_atm_Pa)-0.1,
                           c.passo_tabella_proprieta_C)
    nh, nc, nr = c.n_celle_mandata, c.n_celle_serpentina, c.n_celle_ritorno
    N = nh+nc+nr
    coil = slice(nh, nh+nc)
    wi = slice(N+4, N+4+nc)
    wo = slice(N+4+nc, N+4+2*nc)
    dx = np.concatenate((np.full(nh, c.lunghezza_mandata_m/nh),
                         np.full(nc, L/nc), np.full(nr, c.lunghezza_ritorno_m/nr)))
    x = (np.arange(nc)+0.5)*L/nc
    rho_ref = acqua(c.massa_immagazzinata_rho_riferimento_C, p_sec).rho
    masse = np.pi*c.diametro_interno_m**2/4*dx*rho_ref
    area = c.piscina_lato_m*c.piscina_lungo_m
    volume_tubo = math.pi*c.diametro_esterno_m**2/4*L
    M0 = float(pool.at_t(c.piscina_t0_C)['rho'])*(area*c.piscina_livello_iniziale_m-volume_tubo)
    if M0 <= 0:
        raise ValueError('Volume iniziale acqua non positivo')
    p_aria_vapore = c.umidita_relativa*vapore(c.aria_t_C)[1]
    evaporazione(c.piscina_t0_C, c, area, p_aria_vapore)
    R_parete = math.log(c.diametro_esterno_m/c.diametro_interno_m)/(2*math.pi*c.k_parete_W_mK)
    massa_parete = c.densita_parete_kg_m3*math.pi/4*(c.diametro_esterno_m**2-c.diametro_interno_m**2)*dx[coil]
    C_meta = 0.5*massa_parete*c.cp_parete_J_kgK
    fine_celle = np.cumsum(dx[:nh])
    inizio_celle = np.concatenate(([0], fine_celle[:-1]))
    pesi = np.maximum(0, np.minimum(fine_celle, c.lunghezza_riscaldata_m)-inizio_celle)
    Q_risc = np.zeros(N)
    Q_risc[:nh] = c.potenza_riscaldatore_kw*1000*(pesi/pesi.sum())

    def livello(M, T):
        return (M/float(pool.at_t(T)['rho'])+volume_tubo)/area

    # 2. Scambi: Q fluido, conduzione e Q piscina restano distinti nel transitorio.
    def scambi(y, provvisorio=False):
        T = sec.at_h(y[:N], solver_trial=provvisorio)
        Tp = float(pool.at_h(y[N], solver_trial=provvisorio))
        props = sec.at_t(T[coil])
        re = 4*c.portata_kg_s/(np.pi*c.diametro_interno_m*props['mu'])
        pr = props['cp']*props['mu']/props['k']
        hi = gnielinski_2013_nusselt(re, pr, 3.66)*props['k']/c.diametro_interno_m
        profondita = max(livello(y[N+1], Tp)-c.luce_fondo_m-c.diametro_esterno_m, 0.0)
        p_ext = c.pressione_atm_Pa+float(pool.at_t(Tp)['rho'])*9.80665*profondita
        q, extra, regime, onb, ra, sat = scambio_esterno(y[wo], Tp, p_ext, c, pool)
        qi = hi*math.pi*c.diametro_interno_m*(T[coil]-y[wi])*dx[coil]
        qcond = (y[wi]-y[wo])/R_parete*dx[coil]
        qo = q*math.pi*c.diametro_esterno_m*dx[coil]
        return dict(T_pool=Tp, Q_fluido=qi, Q_conduzione=qcond, Q_piscina=qo,
                    extra=extra, regime=regime, T_ONB=onb, Ra=ra, sat=sat, Re=re)

    # 3. Bilanci di energia e massa.
    def bilanci(t, y):
        s = scambi(y, provvisorio=True)
        Q_fluido = np.zeros(N)
        Q_fluido[coil] = s['Q_fluido']
        dh = (c.portata_kg_s*(np.roll(y[:N], 1)-y[:N])+Q_risc-Q_fluido)/masse
        me, me_hv, hv = evaporazione(s['T_pool'], c, area, p_aria_vapore, solver_trial=True)
        # d(M*h)/dt = Q_piscina - me*hv, dM/dt = -me.
        dh_pool = (float(sum(s['Q_piscina']))-me*(hv-y[N]))/max(float(y[N+1]), 1e-3)
        dTwi = (s['Q_fluido']-s['Q_conduzione'])/C_meta
        dTwo = (s['Q_conduzione']-s['Q_piscina'])/C_meta
        return np.concatenate((dh, [dh_pool, -me, me, me_hv], dTwi, dTwo))

    # 4. Arresti ai limiti del modello: sempre attivi, senza opzioni nascoste.
    def limite_saturazione(t, y):
        return temperatura_saturazione(c.pressione_atm_Pa)-c.margine_pool_sat_K-float(pool.at_h(y[N], solver_trial=True))

    def limite_interno(t, y):
        return float(sec.h[-1])-max(y[:N])

    def limite_shah(t, y):
        return pool.h_from_t(94.2)-y[N]

    def bordo(t, y):
        return c.piscina_altezza_m-livello(y[N+1], pool.at_h(y[N]))

    def scopertura(t, y):
        return livello(y[N+1], pool.at_h(y[N]))-(c.luce_fondo_m+c.diametro_esterno_m)

    eventi = [limite_saturazione, limite_interno, limite_shah, bordo, scopertura]
    nomi = ['PISCINA_VERSO_BOILING_SATURO: NON_IMPLEMENTATO',
            'FLUIDO_INTERNO_PROSSIMO_SATURAZIONE', 'SHAH_94_2_C: LIMITE VALIDITA',
            'BORDO_PISCINA: SFIORO NON_MODELLATO', 'SCOPERTURA_TUBO']
    for evento, direzione in zip(eventi, [-1, -1, -1, -1, -1]):
        evento.terminal = True
        evento.direction = direzione

    # 5. Stato iniziale e integrazione LSODA.
    h_pool0 = pool.h_from_t(c.piscina_t0_C)
    y0 = np.concatenate((np.full(N, sec.h_from_t(c.temperatura_iniziale_secondario_C)),
                          [h_pool0, M0, 0.0, 0.0], np.full(2*nc, c.piscina_t0_C)))
    atol = np.concatenate((np.full(N, c.atol_entalpia_Jkg), [c.atol_entalpia_Jkg, 1e-4, 1e-7, 1e-1],
                            np.full(2*nc, c.atol_parete_K)))
    fine = c.durata_ore*3600
    sol = solve_ivp(bilanci, (0, fine), y0, method='LSODA', dense_output=True,
                    events=eventi, rtol=c.rtol, atol=atol, max_step=c.max_passo_s)
    if not sol.success:
        raise RuntimeError('Integrazione fallita: '+sol.message)
    tempi = np.append(np.arange(0, fine, c.output_ogni_s), fine)
    tempi = np.append(tempi[tempi < sol.t[-1]-1e-8], sol.t[-1])
    y = sol.sol(tempi)
    T = sec.at_h(y[:N])
    Tp = pool.at_h(y[N])
    Mp = y[N+1]
    E_circuito = np.dot(masse, y[:N]-y[:N, [0]])
    E_pool = Mp*y[N]-M0*h_pool0
    E_parete = C_meta@((y[wi]-y[wi, 0][:, None])+(y[wo]-y[wo, 0][:, None]))
    residuo = E_circuito+E_parete+E_pool-c.potenza_riscaldatore_kw*1000*tempi+y[N+3]
    evento = next((nome for nome, ts in zip(nomi, sol.t_events) if len(ts)), 'DURATA_COMPLETATA')

    # 6. Grandezze utili, senza classi di risultato o decine di flag ripetuti.
    dati = [scambi(y[:, j]) for j in range(len(tempi))]
    Q_pool = np.array([float(sum(s['Q_piscina'])) for s in dati])
    Q_fluido = np.array([float(np.sum(s['Q_fluido'])) for s in dati])
    Q_accumulo = np.array([float(np.sum(s['Q_fluido']-s['Q_piscina'])) for s in dati])
    extra = np.array([s['extra']*math.pi*c.diametro_esterno_m for s in dati]).T
    regimi = np.array([s['regime'] for s in dati]).T
    avvisi = []
    if any(np.any((s['Re'] > 2300) & (s['Re'] < 4000)) for s in dati):
        avvisi.append('Transizione Reynolds: interpolazione Gnielinski 2013')
    # A t=0, parete e piscina alla stessa temperatura danno Ra=0 e scambio nullo.
    inizio_controllo_ra = 1 if tempi[0] == 0 and np.all(y0[wo] == c.piscina_t0_C) else 0
    if any(np.any((s['Ra'] < 1e-5) | (s['Ra'] > 1e12)) for s in dati[inizio_controllo_ra:]):
        avvisi.append('Churchill-Chu fuori intervallo Rayleigh')
    chf = np.array([float(np.max(s['Q_piscina']/dx[coil]/(math.pi*c.diametro_esterno_m))/
                          zuber_saturated_chf_W_m2(s['sat'])) for s in dati])
    if np.any(chf >= 1):
        avvisi.append('Superato CHF Zuber: sola diagnostica, non limite validato')
    return dict(L=L, tempo_s=tempi, T_circuito_C=T, T_piscina_C=Tp, massa_piscina_kg=Mp,
                livello_m=np.array([livello(m, t) for m, t in zip(Mp, Tp)]),
                evaporata_kg=y[N+2], E_evaporazione_J=y[N+3], Q_piscina_W=Q_pool,
                Q_fluido_W=Q_fluido, Q_accumulo_W=Q_accumulo, E_parete_J=E_parete,
                residuo_J=residuo, x_m=x, T_serpentina_C=T[coil],
                T_parete_interna_C=y[wi], T_parete_esterna_C=y[wo],
                q_lineare_W_m=np.array([s['Q_piscina']/dx[coil] for s in dati]).T,
                extra_W_m=extra, regime=regimi, lunghezza_ONB_m=dx[coil]@regimi,
                T_ONB_C=np.array([s['T_ONB'] for s in dati]), rapporto_CHF=chf,
                ingresso_C=T[nh-1], uscita_C=T[nh+nc-1], evento=evento, avvisi=avvisi)
