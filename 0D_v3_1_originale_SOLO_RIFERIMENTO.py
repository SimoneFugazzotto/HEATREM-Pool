# -*- coding: utf-8 -*-
"""HEATREM | Piscina 0D v3.1 - confronto di piu' potenze.

USO:
  pip install numpy scipy matplotlib iapws
  Modifica POTENZE_KW = [10, 20, 30, 40, 50] (anche una sola potenza).
  Esegui: python heatrem_pool_0d_v3_senza_sfioro.py
  Output: CSV per ogni caso + grafici con curve sovrapposte e colori distinti.

FENOMENI CONSIDERATI
  1. Riscaldamento: potenza termica costante IMPOSTA alla piscina, ben
     miscelata (un'unica temperatura). Non si calcola la potenza realmente
     trasferibile dalla serpentina e dal circuito in circolazione naturale.
  2. Evaporazione: acqua persa dalla superficie libera non agitata, anche
     sotto 100 C; modello di Shah (2023), valido sperimentalmente per acqua
     7.1-94.2 C, superficie 0.022-525 m2; attenzione alle condizioni
     aria/vento e all'incertezza della correlazione. Il caso si interrompe
     oltre il campo ammesso. Fonte: Shah, STBE 29 (2023), 75-85,
     DOI: 10.1080/23744731.2022.2133854.
  3. Trasporto evaporativo naturale/forzato: Shah valuta entrambi e sceglie
     il contributo dominante, NON li somma. Vento a 0.3 m dalla superficie.
  4. Raffreddamento evaporativo: massa evaporata e relativa perdita di energia
     calcolate nel bilancio termico della piscina.
  5. Dilatazione: massa, densita' e livello evolvono nel tempo, senza sfioro
     (non e' prevista alcuna uscita d'acqua per tracimazione).
  6. Proprieta' dell'acqua variabili: densita', cp, entalpia e saturazione
     mediante IAPWS-IF97 (https://iapws.readthedocs.io/).
  7. Diagnostica del tubo: stima MONOFASE della temperatura media di parete
     con h esterno imposto a 500 W/(m2 K), usato preliminarmente per HEATREM.
     Confronto con T di saturazione locale: segnala solo un possibile rischio,
     NON simula l'innesco dell'ebollizione o le bolle.
     Fonte: Testoni et al., HEATREM, par. 3.2 (RobertoBonifetto_revised.pdf).

IMPLEMENTATI MA DISATTIVATI DI DEFAULT
  Convezione sensibile acqua-aria, irraggiamento, sole, scambi con fondo e
  pareti; reintegro, pioggia e scarico impostati a zero. Coefficienti h/U
  eventualmente attivati sono INPUT, non correlazioni predittive.

NON MODELLATI
  Ebollizione nucleata/condensazione delle bolle, stratificazione e moti
  convettivi interni, idraulica della circolazione naturale, scambio assiale
  nel tubo, variazione della potenza trasferita con le condizioni operative.
  Il modello termina al limite di applicabilita' Shah o alla prima scopertura
  della sommita' del tubo, non prosegue in piscina bifase.

GEOMETRIA: piscina 2 x 4 m, alta 0.30 m, livello iniziale assunto 0.30 m;
  tubo circa 2 pollici, 10 m (intervallo da studiare 8-12 m), luce sotto 5 cm.
  Potenza di sorgente massima nominale 50 kW (Allegato tecnico HEATREM, tab. 3).
  Studio preliminare: non sostituisce una verifica termo-idraulica d'impianto.
"""

from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path

try:
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')  # Crea PNG anche in ambienti senza schermo.
    import matplotlib.pyplot as plt
    from scipy.integrate import solve_ivp
    from iapws import IAPWS97
except ImportError as exc:
    raise SystemExit(
        f"Manca una libreria: {exc}. Installare con:\n"
        "    python -m pip install numpy scipy matplotlib iapws"
    ) from exc


# ======================================================================
# 1. INPUT MODIFICABILI
# ======================================================================

POTENZE_KW = [10, 20, 30, 40, 50]  # [kW] Casi indipendenti da confrontare

# Dimensioni e livello; nuovo colloquio Bonifetto, 5 novembre 2026.
L_PISCINA = 2.0                 # [m]
W_PISCINA = 4.0                 # [m]
H_VASCA = 0.30                 # [m] altezza nominale, NON vincolo di tracimazione
H0_INIZIALE = 0.30             # [m] livello iniziale di riferimento ASSUNTO
V_ALTRI_SOLIDI = 0.0           # [m3] solidi extra sempre immersi, ipotesi
LUNGHEZZA_SERP = 10.0          # [m] valore nominale; intervallo 8-12 m
DIAMETRO_ESTERNO_TUBO = 0.0603 # [m] 2 pollici SCH40, DA CONFERMARE
LUCE_SOTTO_TUBO = 0.05         # [m] luce libera fondo/parte inferiore tubo

T0 = 20.0                      # [C] T iniziale ASSUNTA, non misurata
P_ATM = 101_325.0              # [Pa] pressione ambientale assunta
DURATA_TURNO_H = 8.0           # [ore] grafici principali e confronto
DURATA_RICERCA_H = 72.0        # [ore] ricerca livello critico; >= turno
PASSO_OUTPUT_S = 120.0         # [s] campionamento CSV e grafici
PASSO_MAX_INTEGRAZIONE_S = 180.0
T_LIMITE_UTENTE = None         # [C] opzionale, esempio 85.0

# Evaporazione superficiale: Shah 2023 SOLO entro campo validato.
USA_EVAPORAZIONE = True
MODO_EVAPORAZIONE = 'shah'       # 'shah' oppure 'imposto'
UMIDITA_RELATIVA = 0.50        # [-] condizioni aria IPOTIZZATE
T_ARIA = 20.0                  # [C] condizioni aria IPOTIZZATE
VENTO_A_03M = 0.0              # [m/s] velocita' a 0.3 m sopra acqua
FLUSSO_EVAP_IMPOSTO = 0.0      # [kg/(m2 h)] solo modo 'imposto'
T_MIN_SHAH = 7.1               # [C] min esperimenti pubblicati
T_MAX_SHAH = 94.2              # [C] max esperimenti pubblicati

# Nessuna correlazione aggiuntiva e' assunta per convezione aria/fondo.
USA_CONVEZIONE_ARIA = False
H_ARIA_IMPOSTO = 10.0           # [W/(m2 K)]: se attivo, input da giustificare
USA_IRRAGGIAMENTO = False
EMISSIVITA_ACQUA = 0.95        # [-], ipotesi superficie acqua
T_RADIATIVA = 20.0             # [C], ipotesi temperatura radiativa media
USA_SOLE = False
IRRAGGIAMENTO_SOLARE = 0.0      # [W/m2] ipotesi, costante nel tempo
ASSORBIVITA_SOLARE = 0.9       # [-], ipotesi
USA_FONDO = False
U_FONDO_IMPOSTO = 0.0           # [W/(m2 K)] NON calcolato
T_SOTTO_FONDO = 20.0           # [C]
USA_PARETI = False
U_PARETI_IMPOSTO = 0.0          # [W/(m2 K)] NON calcolato
T_FUORI_PARETI = 20.0          # [C]

# Bilancio acqua: zero reintegro nello scenario desiderato.
REINTEGRO_KG_S = 0.0
T_REINTEGRO = 20.0
PIOGGIA_KG_S = 0.0
T_PIOGGIA = 20.0
SCARICO_KG_S = 0.0

# Stima di parete solo esplorativa: h esterno PRELIMINARE HEATREM.
USA_DIAGNOSTICA_PARETE = True
H_ESTERNO_ASSUNTO = 500.0      # [W/(m2 K)]; no ONB/bifase

CARTELLA_OUTPUT = 'risultati_0d_v3'


# ======================================================================
# 2. GEOMETRIA E PROPRIETA' TERMODINAMICHE
# ======================================================================

R_ARIA_SECCA = 287.05      # [J/(kg K)] gas ideale
RAPPORTO_MASSE_MOLECOLARI = 0.621945  # M_vapore / M_aria secca
SIGMA = 5.670374419e-8     # [W/(m2 K4)] Stefan-Boltzmann
G = 9.80665                # [m/s2]


def area():
    return L_PISCINA * W_PISCINA


def volume_tubo():
    # Volume escluso dall'acqua, finche' il tubo e' completamente immerso.
    return math.pi * DIAMETRO_ESTERNO_TUBO ** 2 * LUNGHEZZA_SERP / 4.0


def volume_occupato():
    return volume_tubo() + V_ALTRI_SOLIDI


def h_scopertura():
    # Prima esposizione della generatrice superiore del tubo.
    return LUCE_SOTTO_TUBO + DIAMETRO_ESTERNO_TUBO


@lru_cache(maxsize=50_000)
def _acqua(T_c, p_pa):
    """rho [kg/m3], cp [J/(kg K)], h [J/kg] liquido a T e P fissata.

    IAPWS97 regione 1; p in MPa, T in kelvin. Il punto bifase NON e'
    integrato; l'algoritmo si arresta molto prima alla soglia Shah.
    """
    s = IAPWS97(T=float(T_c) + 273.15, P=float(p_pa) / 1e6)
    return float(s.rho), float(s.cp) * 1e3, float(s.h) * 1e3


def acqua(T_c):
    return _acqua(float(T_c), float(P_ATM))


@lru_cache(maxsize=50_000)
def _saturazione(T_c):
    """p_sat[Pa], h_vap[J/kg] a T: IAPWS-IF97 ramo saturato."""
    stato = IAPWS97(T=float(T_c) + 273.15, x=1)
    return float(stato.P) * 1e6, float(stato.h) * 1e3


def p_sat(T_c):
    return _saturazione(float(T_c))[0]


@lru_cache(maxsize=100)
def t_sat(p_pa):
    return float(IAPWS97(P=float(p_pa) / 1e6, x=0).T) - 273.15


def livello(massa, T_c):
    # Valido soltanto con tubo INTERAMENTE immerso, sino all'evento critico.
    return (massa / acqua(T_c)[0] + volume_occupato()) / area()


# ======================================================================
# 3. MASSA EVAPORATA: SOLO SUPERFICIE LIBERA TRANQUILLA (SHAH 2023)
# ======================================================================


def flussi_evaporazione(T_c):
    """(totale, naturale, forzato), [kg/(m2 h)].

    E' applicato Shah eq. 1-3 SOLTANTO entro dominio T 7.1..94.2 C.
    La formula descrive trasporto di vapore nell'ARIA sopra una superficie
    NON agitata, non ebollizione su superfici scaldanti sommerse.
    """
    if not USA_EVAPORAZIONE:
        return 0.0, 0.0, 0.0
    if MODO_EVAPORAZIONE == 'imposto':
        return FLUSSO_EVAP_IMPOSTO, 0.0, 0.0
    if not T_MIN_SHAH - 1e-6 <= T_c <= T_MAX_SHAH + 1e-6:
        raise ValueError(f"Shah fuori verifica sperimentale: T_acqua={T_c:.3f} C")
    pv_superficie = p_sat(T_c)
    pv_aria = UMIDITA_RELATIVA * p_sat(T_ARIA)
    if pv_aria >= P_ATM or pv_superficie >= P_ATM:
        raise ValueError('Pressione parziale del vapore >= pressione totale')
    delta_p = pv_superficie - pv_aria
    if delta_p < -1e-6:
        raise ValueError('Condensazione: Shah per evaporazione non applicabile')
    delta_p = max(delta_p, 0.0)  # tolleranza al punto di rugiada

    # Legge di Dalton e gas ideali (aria + vapore), rho_da = kg_aria_secca/m3.
    w_superficie = RAPPORTO_MASSE_MOLECOLARI * pv_superficie / (P_ATM - pv_superficie)
    w_aria = RAPPORTO_MASSE_MOLECOLARI * pv_aria / (P_ATM - pv_aria)
    rho_da_superficie = (P_ATM - pv_superficie) / (R_ARIA_SECCA * (T_c + 273.15))
    rho_da_aria = (P_ATM - pv_aria) / (R_ARIA_SECCA * (T_ARIA + 273.15))
    spinta = max(rho_da_aria - rho_da_superficie, 0.0)
    e_nat = 35 * rho_da_superficie * spinta ** (1 / 3) * max(w_superficie - w_aria, 0.0)
    u_corr = max(VENTO_A_03M, 0.12)  # velocita' minima NEL MODELLO Shah
    e_forz = 0.00005 * delta_p * (u_corr / 0.12) ** 0.8
    return max(e_nat, e_forz), e_nat, e_forz


def evaporazione(T_c):
    """(kg/s, W) evaporazione netta e potenza latente-equivalente.

    Bilancio derivato da d(M*h_liq)/dt e uscita del vapore a h_vap(T).
    Nel bilancio per dT/dt appare mev*(h_vap-h_liq); la portata di liquido
    uscente per scarico NON produce lo stesso termine latente.
    """
    e, _, _ = flussi_evaporazione(T_c)
    m_evap = area() * e / 3600.0
    h_liq = acqua(T_c)[2]
    return m_evap, m_evap * (_saturazione(float(T_c))[1] - h_liq)


# ======================================================================
# 4. BILANCIO ENERGETICO E DI MASSA
# ======================================================================


def scambi_ambientali(T_c, M):
    """Potenza [W] positiva quando ESCE dalla piscina; solare entra."""
    a = area()
    z = max(livello(M, T_c), 0.0)  # niente limite artificiale al livello
    qconv = H_ARIA_IMPOSTO * a * (T_c - T_ARIA) if USA_CONVEZIONE_ARIA else 0.0
    qrad = (EMISSIVITA_ACQUA * SIGMA * a *
            ((T_c + 273.15) ** 4 - (T_RADIATIVA + 273.15) ** 4)
            if USA_IRRAGGIAMENTO else 0.0)
    qsole = ASSORBIVITA_SOLARE * IRRAGGIAMENTO_SOLARE * a if USA_SOLE else 0.0
    qfondo = U_FONDO_IMPOSTO * a * (T_c - T_SOTTO_FONDO) if USA_FONDO else 0.0
    qpareti = (U_PARETI_IMPOSTO * 2 * (L_PISCINA + W_PISCINA) * z *
               (T_c - T_FUORI_PARETI) if USA_PARETI else 0.0)
    return qconv, qrad, qsole, qfondo, qpareti


def calcoli_istantanei(T_c, M, Q_W):
    """Derivate e tassi, derivati conservativi senza correlazioni spurie."""
    rho, cp, hliq = acqua(T_c)
    qconv, qrad, qsole, qfondo, qpareti = scambi_ambientali(T_c, M)
    me, qev = evaporazione(T_c)
    h_in_reint = acqua(T_REINTEGRO)[2] if REINTEGRO_KG_S else 0.0
    h_in_pioggia = acqua(T_PIOGGIA)[2] if PIOGGIA_KG_S else 0.0
    # Q_net differenziale di T: ricavo da d(M h_liq)/dt.
    qnet = (Q_W + qsole - qconv - qrad - qfondo - qpareti - qev
            + REINTEGRO_KG_S * (h_in_reint - hliq)
            + PIOGGIA_KG_S * (h_in_pioggia - hliq))
    dTdt = qnet / (M * cp)
    dMdt_base = REINTEGRO_KG_S + PIOGGIA_KG_S - SCARICO_KG_S - me

    # Nessuna uscita per tracimazione: il livello e' determinato da M/rho(T).
    dMdt = dMdt_base

    # Bilancio COMPLETO entalpico: energia dell'acqua liquida M*h_liq.
    # Per evaporazione il trasporto all'esterno e' m_evap*h_vap(T_c).
    # Per scarico esce invece m_liquido*h_liq(T_c).
    h_vap = _saturazione(float(T_c))[1] if me else 0.0
    potenza_entalpica = (
        Q_W + qsole - qconv - qrad - qfondo - qpareti
        + REINTEGRO_KG_S * h_in_reint + PIOGGIA_KG_S * h_in_pioggia
        - SCARICO_KG_S * hliq - me * h_vap
    )
    return {
        'dTdt': dTdt, 'dMdt': dMdt, 'me': me,
        'qev': qev, 'qconv': qconv, 'qrad': qrad, 'qsole': qsole,
        'qfondo': qfondo, 'qpareti': qpareti,
        'qnet': qnet, 'potenza_entalpica': potenza_entalpica,
    }


def parete_diagnostica(T_c, M, Q_W):
    """Tw monofase e Tsat locale [C]; NON modello di nucleazione."""
    if not USA_DIAGNOSTICA_PARETE:
        return math.nan, math.nan, math.nan
    superficie = math.pi * DIAMETRO_ESTERNO_TUBO * LUNGHEZZA_SERP
    tw = T_c + Q_W / (H_ESTERNO_ASSUNTO * superficie)
    z_centro = LUCE_SOTTO_TUBO + DIAMETRO_ESTERNO_TUBO / 2.0
    profondita = max(livello(M, T_c) - z_centro, 0.0)
    p_loc = P_ATM + acqua(T_c)[0] * G * profondita
    ts_loc = t_sat(p_loc)
    return tw, ts_loc, ts_loc - tw


# ======================================================================
# 5. CONTROLLI DI VALIDITA' E SIMULAZIONE
# ======================================================================


def valida_input():
    if isinstance(POTENZE_KW, (float, int)) or not POTENZE_KW:
        raise ValueError('POTENZE_KW deve essere una lista non vuota, es. [10,20,50]')
    if any(not math.isfinite(float(q)) or float(q) < 0 for q in POTENZE_KW):
        raise ValueError('Tutte le potenze devono essere finite e >= 0 kW')
    if len(set(float(q) for q in POTENZE_KW)) != len(POTENZE_KW):
        raise ValueError('Potenze ripetute: indicare valori distinti nella lista')
    for key, val in {'L_PISCINA': L_PISCINA, 'W_PISCINA': W_PISCINA,
                     'H_VASCA': H_VASCA, 'H0_INIZIALE': H0_INIZIALE,
                     'LUNGHEZZA_SERP': LUNGHEZZA_SERP,
                     'DIAMETRO_ESTERNO_TUBO': DIAMETRO_ESTERNO_TUBO,
                     'DURATA_TURNO_H': DURATA_TURNO_H,
                     'DURATA_RICERCA_H': DURATA_RICERCA_H,
                     'PASSO_OUTPUT_S': PASSO_OUTPUT_S,
                     'PASSO_MAX_INTEGRAZIONE_S': PASSO_MAX_INTEGRAZIONE_S,
                     'P_ATM': P_ATM}.items():
        if not math.isfinite(val) or val <= 0:
            raise ValueError(f'{key} deve essere > 0 e finito')
    if H0_INIZIALE > H_VASCA + 1e-12:
        raise ValueError('Livello iniziale superiore al bordo vasca')
    if H0_INIZIALE <= h_scopertura():
        raise ValueError('Il tubo e\' gia\' scoperto al tempo iniziale')
    if LUCE_SOTTO_TUBO < 0 or V_ALTRI_SOLIDI < 0:
        raise ValueError('Luce sotto tubo e volume altri solidi devono essere >= 0')
    if volume_occupato() >= area() * h_scopertura():
        raise ValueError('Il volume dei solidi e\' incompatibile con l\'immersione del tubo')
    if DURATA_RICERCA_H < DURATA_TURNO_H:
        raise ValueError('DURATA_RICERCA_H deve essere >= DURATA_TURNO_H')
    if not 70_000 < P_ATM < 115_000:
        raise ValueError('Modello piscina aperta: P_ATM fuori intervallo ammesso')
    if not math.isfinite(T0) or not 0.01 < T0 < t_sat(P_ATM):
        raise ValueError('T0 fuori dominio liquido IAPWS')
    if MODO_EVAPORAZIONE not in ('shah', 'imposto'):
        raise ValueError('MODO_EVAPORAZIONE: scegliere shah o imposto')
    if not 0 <= UMIDITA_RELATIVA <= 0.98 or not 0 <= VENTO_A_03M <= 8.5:
        raise ValueError('UR fuori 0..0.98 o vento fuori 0..8.5 m/s: Shah non verificata')
    if not 6.3 <= T_ARIA <= 120:
        raise ValueError('T_ARIA fuori intervallo ammesso 6.3..120 C')
    if USA_EVAPORAZIONE and MODO_EVAPORAZIONE == 'shah':
        if not T_MIN_SHAH <= T0 < T_MAX_SHAH:
            raise ValueError('T0 fuori intervallo verificato Shah (7.1..94.2 C)')
        if p_sat(T0) < UMIDITA_RELATIVA * p_sat(T_ARIA):
            raise ValueError('Acqua sotto punto di rugiada: Shah non tratta condensazione')
    if T_LIMITE_UTENTE is not None and not T0 < T_LIMITE_UTENTE < t_sat(P_ATM):
        raise ValueError('T_LIMITE_UTENTE deve essere fra T0 e Tsat globale')
    if FLUSSO_EVAP_IMPOSTO < 0:
        raise ValueError('FLUSSO_EVAP_IMPOSTO non puo\' essere negativo')
    for value in (REINTEGRO_KG_S, PIOGGIA_KG_S, SCARICO_KG_S,
                  H_ARIA_IMPOSTO, U_FONDO_IMPOSTO, U_PARETI_IMPOSTO,
                  IRRAGGIAMENTO_SOLARE):
        if not math.isfinite(value) or value < 0:
            raise ValueError('Portate, HTC, U e G devono essere >= 0 e finiti')
    for value in (EMISSIVITA_ACQUA, ASSORBIVITA_SOLARE):
        if not 0 <= value <= 1:
            raise ValueError('Emissivita\'/assorbivita\' fuori 0..1')
    if USA_DIAGNOSTICA_PARETE and H_ESTERNO_ASSUNTO <= 0:
        raise ValueError('H_ESTERNO_ASSUNTO deve essere positivo')
    if USA_EVAPORAZIONE and MODO_EVAPORAZIONE == 'imposto' and T0 >= t_sat(P_ATM):
        raise ValueError('Piscina a saturazione: modello 0D liquido non applicabile')


def simula_potenza(q_kw):
    q_w = 1_000.0 * float(q_kw)
    M0 = acqua(T0)[0] * (area() * H0_INIZIALE - volume_occupato())
    if M0 <= 0:
        raise ValueError('Massa iniziale negativa/non valida')
    h_liq0 = acqua(T0)[2]
    fine_s = DURATA_RICERCA_H * 3600.0
    turno_s = DURATA_TURNO_H * 3600.0
    eventi = []
    nomi = []

    def aggiungi_evento(nome, func, direction):
        func.terminal = True
        func.direction = direction
        eventi.append(func)
        nomi.append(nome)

    def e_tubo(t, y):
        return livello(y[1], max(0.1, min(y[0], t_sat(P_ATM) - 0.001))) - h_scopertura()
    aggiungi_evento('SCOPERTURA_TUBO', e_tubo, -1)

    def e_saturazione(t, y):
        return t_sat(P_ATM) - y[0]
    aggiungi_evento('SATURAZIONE_GLOBALE_NON_MODELLATA', e_saturazione, -1)

    def e_congelamento(t, y):
        return y[0] - 0.02
    aggiungi_evento('CONGELAMENTO_NON_MODELLATO', e_congelamento, -1)

    if USA_EVAPORAZIONE and MODO_EVAPORAZIONE == 'shah':
        def e_shah_alto(t, y):
            return T_MAX_SHAH - y[0]
        aggiungi_evento('LIMITE_SHAH_94_2_C', e_shah_alto, -1)

        def e_shah_basso(t, y):
            return y[0] - T_MIN_SHAH
        aggiungi_evento('LIMITE_SHAH_7_1_C', e_shah_basso, -1)

        def e_rugiada(t, y):
            return p_sat(max(0.01, min(y[0], t_sat(P_ATM) - 0.001))) - UMIDITA_RELATIVA * p_sat(T_ARIA)
        aggiungi_evento('CONDENSA_NON_MODELLATA', e_rugiada, -1)

    if T_LIMITE_UTENTE is not None:
        def e_limite(t, y):
            return T_LIMITE_UTENTE - y[0]
        aggiungi_evento('LIMITE_TEMPERATURA_UTENTE', e_limite, -1)

    def derivata(t, y):
        T, M = float(y[0]), float(y[1])
        # Gli integratori possono richiedere stadi oltre un evento terminale.
        # Si valuta in tali stadi la derivata nello stato limite, ma lo stato
        # restituito si arresta al primo attraversamento della frontiera.
        T_eval = max(0.02, min(T, t_sat(P_ATM) - 1e-3))
        if USA_EVAPORAZIONE and MODO_EVAPORAZIONE == 'shah':
            T_eval = max(T_MIN_SHAH, min(T_eval, T_MAX_SHAH))
        M_eval = max(M, 1e-6)
        x = calcoli_istantanei(T_eval, M_eval, q_w)
        return [x['dTdt'], x['dMdt'], x['me'], x['potenza_entalpica']]

    # Stato: T, massa acqua, massa evap. cumulata,
    # integrale della potenza nel bilancio ENTRANTE di entalpia.
    y0 = [T0, M0, 0.0, 0.0]
    sol = solve_ivp(
        derivata, (0, fine_s), y0, events=eventi,
        dense_output=True, rtol=1e-8,
        atol=[1e-8, 1e-6, 1e-8, 1e-3],
        max_step=PASSO_MAX_INTEGRAZIONE_S
    )
    if not sol.success:
        raise RuntimeError(f'Integrazione Q={q_kw} kW fallita: {sol.message}')
    fine_reale = float(sol.t[-1])
    istanti = np.arange(0.0, fine_reale, PASSO_OUTPUT_S)
    if not len(istanti) or fine_reale - istanti[-1] > 1e-8:
        istanti = np.append(istanti, fine_reale)
    else:
        istanti[-1] = fine_reale
    y = sol.sol(istanti)
    T, M, m_evap_int, Q_int = y
    h = np.array([livello(float(m), float(temp)) for m, temp in zip(M, T)])
    bil = [calcoli_istantanei(float(temp), float(mass), q_w)
           for temp, mass in zip(T, M)]
    me = np.array([b['me'] for b in bil])
    qev = np.array([b['qev'] for b in bil])
    qconv = np.array([b['qconv'] for b in bil])
    qrad = np.array([b['qrad'] for b in bil])
    qfondo = np.array([b['qfondo'] for b in bil])
    qpareti = np.array([b['qpareti'] for b in bil])
    qsole = np.array([b['qsole'] for b in bil])
    fl = np.asarray([flussi_evaporazione(float(temp)) for temp in T])
    if USA_DIAGNOSTICA_PARETE:
        diagn = np.asarray([parete_diagnostica(float(temp), float(mass), q_w)
                           for temp, mass in zip(T, M)])
        tw, ts_loc, margine = diagn.T
    else:
        tw = ts_loc = margine = np.full_like(T, np.nan)
    rischio = np.isfinite(margine) & (margine <= 0)

    h_liq = np.array([acqua(float(temp))[2] for temp in T])
    residuo_energia = M * h_liq - (M0 * h_liq0 + Q_int)
    residuo_massa = (M - (M0 + (REINTEGRO_KG_S + PIOGGIA_KG_S - SCARICO_KG_S)
                          * istanti - m_evap_int))
    arresto = 'DURATA_RICERCA_COMPLETATA'
    for nome, tempi in zip(nomi, sol.t_events):
        if len(tempi) and abs(float(tempi[0]) - fine_reale) < 1e-5:
            arresto = nome
            break

    # L'informazione alla fine del turno e' disponibile SOLO se il modello
    # rimane valido fino a quell'istante. Non estrapola un arresto anticipato.
    al_turno = None
    if fine_reale >= turno_s - 1e-5:
        ys = sol.sol(min(turno_s, fine_reale))
        al_turno = {'T_C': float(ys[0]), 'M_kg': float(ys[1]),
                    'h_cm': 100 * livello(float(ys[1]), float(ys[0])),
                    'evap_kg': float(ys[2])}

    return {
        'Q_kW': q_kw, 't_s': istanti, 't_h': istanti / 3600,
        'T_C': T, 'M_kg': M, 'h_cm': 100 * h, 'evap_kg': m_evap_int,
        'm_evap_kg_s': me,
        'flux_kg_m2_h': fl[:, 0], 'flux_naturale_kg_m2_h': fl[:, 1],
        'flux_forzato_kg_m2_h': fl[:, 2], 'Q_evap_kW': qev / 1000,
        'Q_conv_kW': qconv / 1000, 'Q_rad_kW': qrad / 1000,
        'Q_fondo_kW': qfondo / 1000, 'Q_pareti_kW': qpareti / 1000,
        'Q_sole_kW': qsole / 1000, 'T_w_mono_C': tw,
        'T_sat_locale_C': ts_loc, 'margine_Tsat_Tw_K': margine,
        'soglia_mono_superata': rischio.astype(int),
        'flusso_medio_tubo_kW_m2': np.full_like(T, q_w /
            (math.pi * DIAMETRO_ESTERNO_TUBO * LUNGHEZZA_SERP) / 1000),
        'residuo_energia_J': residuo_energia,
        'residuo_massa_kg': residuo_massa,
        'arresto': arresto, 't_finale_h': fine_reale / 3600,
        't_scopertura_h': (fine_reale / 3600 if arresto == 'SCOPERTURA_TUBO'
                            else None), 'al_turno': al_turno,
    }


# ======================================================================
# 6. CSV E GRAFICI: TUTTE LE POTENZE SULLO STESSO GRAFICO
# ======================================================================

COLONNE_CSV = [
    't_s', 't_h', 'T_C', 'M_kg', 'h_cm', 'evap_kg',
    'm_evap_kg_s', 'flux_kg_m2_h',
    'flux_naturale_kg_m2_h', 'flux_forzato_kg_m2_h',
    'Q_evap_kW', 'Q_conv_kW', 'Q_rad_kW', 'Q_fondo_kW',
    'Q_pareti_kW', 'Q_sole_kW', 'T_w_mono_C', 'T_sat_locale_C',
    'margine_Tsat_Tw_K', 'soglia_mono_superata',
    'flusso_medio_tubo_kW_m2', 'residuo_energia_J', 'residuo_massa_kg',
]


def nome_potenza(q):
    testo = f'{float(q):g}'.replace('.', 'p').replace('-', 'm')
    return f'{testo}kW'


def scrivi_csv(output, risultati):
    riepilogo = []
    with (output / 'simulazioni_tutte.csv').open('w', newline='', encoding='utf-8-sig') as f_all:
        all_writer = csv.writer(f_all, delimiter=';')
        all_writer.writerow(['potenza_kW', 'evento_finale'] + COLONNE_CSV)
        for r in risultati:
            nome = f'simulazione_{nome_potenza(r["Q_kW"])}.csv'
            with (output / nome).open('w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(COLONNE_CSV)
                for j in range(len(r['t_s'])):
                    valori = [float(r[k][j]) for k in COLONNE_CSV]
                    writer.writerow(valori)
                    all_writer.writerow([r['Q_kW'], r['arresto']] + valori)
            al = r['al_turno']
            riepilogo.append({
                'potenza_kW': r['Q_kW'], 'stato': r['arresto'],
                'fine_simulazione_h': r['t_finale_h'],
                'scopertura_tubo_h': r['t_scopertura_h'],
                'risultato_turno_valido': int(al is not None),
                'T_8h_C': al['T_C'] if al else None,
                'livello_8h_cm': al['h_cm'] if al else None,
                'evap_8h_kg': al['evap_kg'] if al else None,
                'T_finale_C': r['T_C'][-1],
                'livello_finale_cm': r['h_cm'][-1],
                'evap_finale_kg': r['evap_kg'][-1],
                'soglia_mono_superata': int(np.any(r['soglia_mono_superata'])),
                'residuo_energia_massimo_J': max(abs(r['residuo_energia_J'])),
                'residuo_massa_massimo_kg': max(abs(r['residuo_massa_kg'])),
            })
    with (output / 'riepilogo.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(riepilogo[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(riepilogo)


def colori_potenze(n):
    if n <= 10:
        cmap = plt.get_cmap('tab10')
        return [cmap(i) for i in range(n)]
    cmap = plt.get_cmap('turbo')
    return [cmap(v) for v in np.linspace(0.03, 0.97, n)]


def grafico_comparativo(output, risultati, colori, colonna, ylabel, nome,
                        durata_h=None, riferimento=None):
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for r, c in zip(risultati, colori):
        x = r['t_h']
        y = r[colonna]
        if durata_h is not None:
            maschera = x <= durata_h + 1e-7
            x = x[maschera]
            y = y[maschera]
        ax.plot(x, y, color=c, linewidth=2.0, label=f'{r["Q_kW"]:g} kW')
        if r['arresto'] != 'DURATA_RICERCA_COMPLETATA' and len(x) and np.isclose(x[-1], r['t_finale_h']):
            ax.plot(x[-1], y[-1], marker='x', markersize=6, color=c)
    if riferimento is not None:
        ax.axhline(riferimento, color='black', linestyle=':', linewidth=1.2,
                   label='Sommità tubo' if colonna == 'h_cm' else 'Riferimento')
    if durata_h is not None:
        ax.set_xlim(0, durata_h)
    else:
        ax.set_xlim(left=0)
    ax.set_xlabel('Tempo [h]')
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.25)
    ax.legend(loc='best', ncol=2 if len(risultati) > 8 else 1,
              fontsize=8 if len(risultati) > 12 else 9)
    fig.tight_layout()
    fig.savefig(output / nome, dpi=180)
    plt.close(fig)


def grafico_potenze(output, risultati, colori, durata_h):
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for r, c in zip(risultati, colori):
        ix = r['t_h'] <= durata_h + 1e-7
        x = r['t_h'][ix]
        ax.plot(x, np.full(len(x), float(r['Q_kW'])), color=c, linewidth=1.8,
                label=f'{r["Q_kW"]:g} kW imposta')
        ax.plot(x, r['Q_evap_kW'][ix], color=c, linewidth=2.0,
                linestyle='--', label=f'{r["Q_kW"]:g} kW: evaporazione')
    ax.set(xlim=(0, durata_h), xlabel='Tempo [h]', ylabel='Potenza [kW]')
    ax.grid(True, alpha=0.25)
    ax.legend(ncol=2 if len(risultati) >= 4 else 1, fontsize=8)
    fig.tight_layout()
    fig.savefig(output / 'potenze_8h.png', dpi=180)
    plt.close(fig)


def grafico_parete(output, risultati, colori, durata_h):
    if not USA_DIAGNOSTICA_PARETE:
        return
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for r, c in zip(risultati, colori):
        ix = r['t_h'] <= durata_h + 1e-7
        x, tw = r['t_h'][ix], r['T_w_mono_C'][ix]
        margine = r['margine_Tsat_Tw_K'][ix]
        ok = margine > 0
        ax.plot(x, np.where(ok, tw, np.nan), color=c, linewidth=2,
                label=f'{r["Q_kW"]:g} kW: stima monofase')
        if np.any(~ok):
            ax.plot(x, np.where(~ok, tw, np.nan), color=c, linestyle=':',
                    linewidth=2.2)  # estensione priva di validita' bifase
    ax.axhline(t_sat(P_ATM), linestyle='--', color='black', alpha=0.65,
               label='T_sat atmosferica (riferimento)')
    ax.set(xlim=(0, durata_h), xlabel='Tempo [h]', ylabel='Temperatura stimata [C]')
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8)
    ax.text(0.015, 0.015, 'Tratti puntinati: solo extrapolazione monofase, NON boiling/ONB',
            transform=ax.transAxes, va='bottom', fontsize=8,
            bbox=dict(facecolor='white', alpha=0.85, edgecolor='none'))
    fig.tight_layout()
    fig.savefig(output / 'parete_diagnostica_8h.png', dpi=180)
    plt.close(fig)


def crea_grafici(output, risultati):
    colori = colori_potenze(len(risultati))
    grafici = [
        ('T_C', 'Temperatura media piscina [C]', 'temperatura'),
        ('h_cm', 'Livello acqua [cm]', 'livello'),
        ('evap_kg', 'Massa evaporata cumulata [kg]', 'evaporazione_cumulata'),
        ('m_evap_kg_s', 'Portata evaporata [kg/s]', 'portata_evaporazione'),
        ('Q_evap_kW', 'Potenza associata a evaporazione [kW]', 'potenza_evaporativa'),
        ('margine_Tsat_Tw_K', 'T_sat locale - T_parete stimata [K]', 'margine_parete'),
    ]
    for k, etichetta, basename in grafici:
        if k == 'margine_Tsat_Tw_K' and not USA_DIAGNOSTICA_PARETE:
            continue
        rif = h_scopertura() * 100 if k == 'h_cm' else None
        grafico_comparativo(output, risultati, colori, k, etichetta,
                            basename + '_8h.png', DURATA_TURNO_H, rif)
        if DURATA_RICERCA_H > DURATA_TURNO_H:
            grafico_comparativo(output, risultati, colori, k, etichetta,
                                basename + '_ricerca.png', None, rif)
    grafico_potenze(output, risultati, colori, DURATA_TURNO_H)
    grafico_parete(output, risultati, colori, DURATA_TURNO_H)


def stampa_risultati(risultati, output):
    print('\nHEATREM | piscina aperta 0D v3, confronto potenze')
    print(f'Geometria: {L_PISCINA} x {W_PISCINA} x {H_VASCA} m; '
          f'livello iniziale {H0_INIZIALE:.3f} m')
    print(f'Serpentina: L={LUNGHEZZA_SERP:g} m, D_est={DIAMETRO_ESTERNO_TUBO*1000:g} mm, '
          f'quota superiore={h_scopertura()*100:.2f} cm')
    print(f'Area libera {area():.2f} m2; '
          f'acqua iniziale {(area()*H0_INIZIALE-volume_occupato()):.3f} m3; '
          f'V occupato tubo {volume_tubo():.4f} m3')
    print('Shah 2023: solo superficie libera tranquilla e T 7.1..94.2 C.')
    print('Q e\' IMPOSTA, non verificata come potenza realmente trasferibile.')
    if any(float(x['Q_kW']) > 50 for x in risultati):
        print('ATTENZIONE: ci sono potenze oltre il massimo di sorgente (50 kW) del datasheet.')
    print('\nPOTENZA | T(8h)   | LIVELLO(8h) | EVAP(8h) | SCOPERTURA | FINE')
    for r in risultati:
        a = r['al_turno']
        if a is not None:
            turno = (f'{a["T_C"]:6.2f} C | {a["h_cm"]:9.2f} cm | '
                     f'{a["evap_kg"]:7.2f} kg')
        else:
            turno = 'NON DISP. (modello interrotto prima di 8 h)'
        scop = f'{r["t_scopertura_h"]:.2f} h' if r['t_scopertura_h'] is not None else 'non raggiunta'
        print(f'{r["Q_kW"]:7g} | {turno} | {scop} | {r["arresto"]}')
        if np.any(r['soglia_mono_superata']):
            print('  * Diagnostica: Tw monofase >= Tsat locale; NON e\' un calcolo di ONB.')
        if r['arresto'] == 'LIMITE_SHAH_94_2_C':
            print('  * STOP Shah: oltre 94.2 C nessuna previsione validata nel modello.')
        err_e = max(abs(r['residuo_energia_J']))
        err_m = max(abs(r['residuo_massa_kg']))
        print(f'  * Bilanci: errore massimo energia {err_e:.3g} J, massa {err_m:.3g} kg')
    print(f'\nCSV e PNG: {output.resolve()}')


def main():
    valida_input()
    output = Path(__file__).resolve().parent / CARTELLA_OUTPUT
    output.mkdir(parents=True, exist_ok=True)
    risultati = [simula_potenza(q) for q in POTENZE_KW]
    scrivi_csv(output, risultati)
    crea_grafici(output, risultati)
    stampa_risultati(risultati, output)


if __name__ == '__main__':
    main()
