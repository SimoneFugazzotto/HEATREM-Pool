"""Geometria, bilanci conservativi e integrazione del transitorio.

Stato: entalpie del circuito, entalpie degli strati e massa piscina, massa ed energia
evaporate, energie convettiva e radiativa, temperature delle due facce della parete.
"""
import math
from functools import lru_cache
import numpy as np
from scipy.integrate import solve_ivp
import config
from correlations import (Table, acqua, temperatura_saturazione, vapore,
                          gnielinski_2013_nusselt, scambio_esterno, evaporazione,
                          zuber_saturated_chf_W_m2, tabella_aria, scambi_atmosfera, soglia_onb)
from piscina import prepara_piscina, geometria, integra_strati


def controlla_input(c, L):
    """Controlli essenziali: nessuno switch per disattivare i limiti fisici."""
    positive = [L, c.durata_ore, c.output_ogni_s, c.max_passo_s, c.rtol,
                c.atol_entalpia_Jkg, c.atol_parete_K, c.passo_tabella_proprieta_C,
                c.portata_kg_s, c.pressione_secondario_bar_abs, c.pressione_atm_Pa,
                c.lunghezza_mandata_m, c.lunghezza_ritorno_m, c.lunghezza_riscaldata_m,
                c.piscina_lato_m, c.piscina_lungo_m, c.piscina_altezza_m,
                c.densita_parete_kg_m3, c.cp_parete_J_kgK, c.k_parete_W_mK,
                c.lunghezza_superficie_vento_m]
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
    if c.modello_convezione_mista not in ('combinata', 'massimo'):
        raise ValueError('Convezione mista: scegliere combinata oppure massimo')
    if not 0 <= c.emissivita_acqua <= 1:
        raise ValueError('Emissivita acqua fuori intervallo [0, 1]')
    if not math.isfinite(c.temperatura_radiativa_C) or c.temperatura_radiativa_C <= -273.15:
        raise ValueError('Temperatura radiativa non ammissibile')
    if not 0.01 <= c.aria_t_C <= 200 or not math.isfinite(c.vento_a_03m_m_s):
        raise ValueError('Aria fuori campo proprieta o vento non finito')
    if getattr(c, 'modello_piscina', 'uniforme') not in ('uniforme', 'stratificata'):
        raise ValueError('Piscina: scegliere uniforme oppure stratificata')
    if getattr(c, 'modello_piscina', 'uniforme') == 'stratificata':
        for n in (c.n_strati_sotto_serpentina, c.n_strati_sopra_serpentina):
            if not isinstance(n, int) or isinstance(n, bool) or n < 1:
                raise ValueError('Servono almeno uno strato sotto e uno sopra la serpentina')
        if c.luce_fondo_m <= 0 or not math.isfinite(c.passo_stratificazione_s) or c.passo_stratificazione_s <= 0:
            raise ValueError('Stratificazione: luce fondo e passo devono essere positivi')


def simula(L, c=config):
    """Simula una serpentina lunga L [m], usando i parametri del modulo c.

    Il vettore stato contiene, nell'ordine:
    - n_circuito entalpie specifiche del fluido nel circuito [J/kg];
    - n_strati entalpie piscina [J/kg], massa totale piscina [kg];
    - massa evaporata cumulata [kg], energia del vapore uscente [J];
    - energia convettiva e radiativa uscenti cumulate [J];
    - n_serpentina temperature della parete interna e n_serpentina della parete esterna [°C].

    I vettori del circuito seguono mandata -> serpentina -> ritorno.
    Le potenze di cella sono in W; i flussi alla parete sono in W/m².
    """
    controlla_input(c, L)

    # 1. Proprieta e geometria. Stessa tabulazione IAPWS del modello precedente.

    # Converto la pressione interna da bar assoluti a Pa.
    pressione_secondario = c.pressione_secondario_bar_abs*1e5

    # Tabulo le proprieta del secondario nel campo liquido ammesso.
    tabella_secondario = Table.construct(
        pressione_secondario, 0.05,
        min(350, temperatura_saturazione(pressione_secondario)-0.36),
        c.passo_tabella_proprieta_C,
    )

    # Tabulo separatamente le proprieta della piscina atmosferica.
    tabella_piscina = Table.construct(
        c.pressione_atm_Pa, 0.05,
        temperatura_saturazione(c.pressione_atm_Pa)-0.1,
        c.passo_tabella_proprieta_C,
    )
    piscina = prepara_piscina(c, L, tabella_piscina)
    n_strati = piscina['n']

    # Definisco il numero di celle nei tre tratti del circuito.
    n_mandata, n_serpentina, n_ritorno = c.n_celle_mandata, c.n_celle_serpentina, c.n_celle_ritorno
    n_circuito = n_mandata+n_serpentina+n_ritorno

    # Entalpie degli strati, massa totale e quattro accumuli dopo il circuito.
    indici_entalpie_piscina = slice(n_circuito, n_circuito+n_strati)
    indice_massa_piscina = n_circuito+n_strati
    indice_massa_evaporata = indice_massa_piscina+1
    indice_energia_vapore = indice_massa_piscina+2
    indice_energia_convezione = indice_massa_piscina+3
    indice_energia_irraggiamento = indice_massa_piscina+4
    indici_cumulati = slice(indice_massa_evaporata, indice_energia_irraggiamento+1)

    # Seleziono le celle del fluido che si trovano nella serpentina.
    celle_serpentina = slice(n_mandata, n_mandata+n_serpentina)

    # Individuo le temperature dei due nodi di parete nel vettore di stato.
    inizio_parete = indice_energia_irraggiamento+1
    indici_parete_interna = slice(inizio_parete, inizio_parete+n_serpentina)
    indici_parete_esterna = slice(inizio_parete+n_serpentina, inizio_parete+2*n_serpentina)

    # Assegno la lunghezza di ogni cella nei tre tratti [m].
    lunghezze_celle_m = np.concatenate((
        np.full(n_mandata, c.lunghezza_mandata_m/n_mandata),
        np.full(n_serpentina, L/n_serpentina),
        np.full(n_ritorno, c.lunghezza_ritorno_m/n_ritorno),
    ))

    # Calcolo la posizione dei centri delle celle lungo la serpentina [m].
    posizioni_serpentina_m = (np.arange(n_serpentina)+0.5)*L/n_serpentina

    # Uso la densita di riferimento per fissare la massa in ciascuna cella.
    rho_ref = acqua(c.massa_immagazzinata_rho_riferimento_C, pressione_secondario).rho
    masse = np.pi*c.diametro_interno_m**2/4*lunghezze_celle_m*rho_ref

    # Calcolo la superficie libera della piscina [m²].
    area = c.piscina_lato_m*c.piscina_lungo_m

    # Calcolo il volume immerso del tubo, che sottrae spazio all'acqua [m³].
    volume_tubo = math.pi*c.diametro_esterno_m**2/4*L

    # Ricavo la massa iniziale d'acqua dal volume disponibile e dalla densita [kg].
    massa_piscina_iniziale = (
        float(tabella_piscina.at_t(c.piscina_t0_C)['rho'])
        * (area*c.piscina_livello_iniziale_m-volume_tubo)
    )
    if massa_piscina_iniziale <= 0:
        raise ValueError('Volume iniziale acqua non positivo')

    # Ricavo la pressione parziale del vapore nell'aria dall'umidita relativa [Pa].
    p_aria_vapore = c.umidita_relativa*vapore(c.aria_t_C)[1]

    # Verifico che la condizione iniziale rientri nel modello di evaporazione.
    evaporazione(c.piscina_t0_C, c, area, p_aria_vapore)
    proprieta_atmosfera = tabella_aria(c, p_aria_vapore)

    # Calcolo la resistenza radiale della parete per unita di lunghezza [m K/W].
    R_parete = math.log(c.diametro_esterno_m/c.diametro_interno_m)/(2*math.pi*c.k_parete_W_mK)

    # Calcolo la massa metallica di ogni cella della serpentina [kg].
    massa_parete = (
        c.densita_parete_kg_m3*math.pi/4
        * (c.diametro_esterno_m**2-c.diametro_interno_m**2)
        * lunghezze_celle_m[celle_serpentina]
    )

    # Assegno meta della capacita termica a ciascun nodo di parete [J/K].
    capacita_nodo_parete = 0.5*massa_parete*c.cp_parete_J_kgK

    # Individuo i bordi delle celle di mandata per distribuire il riscaldatore.
    fine_celle = np.cumsum(lunghezze_celle_m[:n_mandata])
    inizio_celle = np.concatenate(([0], fine_celle[:-1]))

    # Calcolo quanta lunghezza riscaldata ricade in ogni cella [m].
    pesi = np.maximum(0, np.minimum(fine_celle, c.lunghezza_riscaldata_m)-inizio_celle)

    # Distribuisco la potenza totale sulle sole celle riscaldate [W].
    Q_risc = np.zeros(n_circuito)
    Q_risc[:n_mandata] = c.potenza_riscaldatore_kw*1000*(pesi/pesi.sum())

    def acqua_piscina(stato, provvisorio=False):
        return geometria(stato[indici_entalpie_piscina], stato[indice_massa_piscina],
                         piscina, provvisorio)

    @lru_cache(maxsize=2000)
    def onb_piscina(T, pressione):
        # La soglia non dipende dalla temperatura della parete. Riutilizzo solo
        # risultati agli stessi identici input, senza arrotondare le proprieta.
        return soglia_onb(T, pressione, c.diametro_esterno_m, tabella_piscina)

    # 2. Scambi: Q fluido, conduzione e Q piscina restano distinti nel transitorio.
    def scambi(stato, provvisorio=False, regime_assegnato=None, onb_assegnata=None):
        """Tre potenze per cella: fluido -> parete interna -> esterna -> piscina.

        provvisorio=True ammette solo le valutazioni di prova degli integratori
        necessarie a localizzare gli arresti; gli output usano False.
        """
        # Converto le entalpie del fluido in temperature per tutte le celle [°C].
        T_fluido = tabella_secondario.at_h(stato[:n_circuito], solver_trial=provvisorio)

        # La serpentina scambia con la fascia che contiene tutta la circonferenza.
        acqua_attuale = acqua_piscina(stato, provvisorio)
        T_piscina = float(acqua_attuale['T'][piscina['indice_tubo']])

        # Leggo viscosita, conducibilita e calore specifico dentro la serpentina.
        proprieta_fluido = tabella_secondario.at_t(T_fluido[celle_serpentina])

        # Calcolo Reynolds dalla portata e dalla viscosita del fluido.
        re = 4*c.portata_kg_s / (
            np.pi*c.diametro_interno_m*proprieta_fluido['mu']
        )

        # Calcolo Prandtl dalle proprieta del fluido.
        pr = proprieta_fluido['cp']*proprieta_fluido['mu']/proprieta_fluido['k']

        # Ricavo h interno da Nusselt (Gnielinski e limite laminare) [W/(m² K)].
        h_interno = (
            gnielinski_2013_nusselt(re, pr, 3.66)
            * proprieta_fluido['k'] / c.diametro_interno_m
        )

        # Il battente sopra il cielo tiene conto delle densita dei diversi strati.
        pressione_esterna = acqua_attuale['pressione_tubo']

        # Calcolo flusso esterno [W/m²], incremento boiling e soglia ONB.
        flusso_esterno, extra, regime, onb, ra, sat = scambio_esterno(
            stato[indici_parete_esterna], T_piscina,
            pressione_esterna, c, tabella_piscina,
            onset=(onb_piscina(T_piscina, pressione_esterna)
                   if onb_assegnata is None else onb_assegnata),
            regime_assegnato=regime_assegnato,
        )

        # Calcolo la potenza dal fluido alla parete interna, per ogni cella [W].
        Q_fluido_parete = (
            h_interno*math.pi*c.diametro_interno_m
            * (T_fluido[celle_serpentina] - stato[indici_parete_interna])
            * lunghezze_celle_m[celle_serpentina]
        )

        # Calcolo la potenza condotta dal nodo interno al nodo esterno [W].
        Q_condotta = (
            (stato[indici_parete_interna] - stato[indici_parete_esterna])
            / R_parete * lunghezze_celle_m[celle_serpentina]
        )

        # Moltiplico il flusso esterno per la superficie: potenza alla piscina [W].
        Q_parete_piscina = (
            flusso_esterno*math.pi*c.diametro_esterno_m
            * lunghezze_celle_m[celle_serpentina]
        )
        return dict(
            T_pool=T_piscina,
            T_superficie=float(acqua_attuale['T'][-1]), acqua=acqua_attuale,
            Q_fluido=Q_fluido_parete,
            Q_conduzione=Q_condotta,
            Q_piscina=Q_parete_piscina,
            extra=extra, regime=regime, T_ONB=onb, Ra=ra, sat=sat, Re=re,
        )

    # 3. Bilanci di energia e massa.
    def sorgenti(stato, regime_assegnato=None, onb_assegnata=None):
        """Potenze condivise dai due integratori, senza duplicare le correlazioni."""
        # Valuto gli scambi alle temperature dello stato corrente.
        scambi_attuali = scambi(stato, provvisorio=True, regime_assegnato=regime_assegnato,
                               onb_assegnata=onb_assegnata)

        # Il fluido cede calore solo nelle celle della serpentina.
        Q_fluido = np.zeros(n_circuito)
        Q_fluido[celle_serpentina] = scambi_attuali['Q_fluido']

        # Bilancio fluido: trasporto dalla cella a monte + riscaldatore - calore ceduto.
        # np.roll collega anche l'ultima cella del ritorno alla prima di mandata.
        potenza_circuito = (
            c.portata_kg_s*(np.roll(stato[:n_circuito], 1)-stato[:n_circuito])
            + Q_risc - Q_fluido
        )

        # Shah fornisce massa uscente [kg/s], potenza entalpica [W] ed entalpia vapore [J/kg].
        portata_evaporata, potenza_vapore_uscente, entalpia_vapore = evaporazione(
            scambi_attuali['T_superficie'], c, area, p_aria_vapore, solver_trial=True
        )
        atmosfera = scambi_atmosfera(scambi_attuali['T_superficie'], c, area, p_aria_vapore,
                                    portata_evaporata, proprieta_atmosfera, solver_trial=True)
        # d(M*h)/dt = Q_piscina - Q_conv - Q_rad - portata_evaporata*entalpia_vapore.
        # dM/dt = -portata_evaporata: il termine h*dM/dt va separato da M*dh/dt.

        # Bilanci di M*h: tubo nella sua fascia, perdite e vapore nella superficie.
        potenza_piscina = np.zeros(n_strati)
        potenza_piscina[piscina['indice_tubo']] += float(sum(scambi_attuali['Q_piscina']))
        potenza_piscina[-1] -= (atmosfera['Q_convezione']+atmosfera['Q_irraggiamento']
                               + potenza_vapore_uscente)

        # Il nodo interno accumula la differenza tra potenza ricevuta e condotta.
        potenza_parete_interna = (
            scambi_attuali['Q_fluido'] - scambi_attuali['Q_conduzione']
        )

        # Il nodo esterno accumula la differenza tra potenza condotta e ceduta.
        potenza_parete_esterna = (
            scambi_attuali['Q_conduzione'] - scambi_attuali['Q_piscina']
        )
        return dict(circuito=potenza_circuito, piscina=potenza_piscina,
                    pareti=np.concatenate((potenza_parete_interna, potenza_parete_esterna)),
                    portata_evaporata=portata_evaporata,
                    cumulati=np.array([portata_evaporata, potenza_vapore_uscente,
                                       atmosfera['Q_convezione'], atmosfera['Q_irraggiamento']]))

    def sorgenti_del_passo(precedente):
        # Solo il selettore discontinuo ONB e esplicito. Temperature, flussi,
        # geometria e mixing vengono risolti al nuovo stato, nello stesso passo.
        # Evito un'equazione implicita senza radice nel salto fra i due rami.
        precedente_scambi = scambi(precedente, provvisorio=True)
        return lambda stato: sorgenti(stato, regime_assegnato=precedente_scambi['regime'],
                                      onb_assegnata=precedente_scambi['T_ONB'])

    sorgenti.prepara_passo = sorgenti_del_passo

    def bilanci(t, stato):
        """Modello uniforme precedente, integrato con LSODA."""
        q = sorgenti(stato)
        dh = (q['piscina'][0]+q['portata_evaporata']*stato[indici_entalpie_piscina][0])/stato[indice_massa_piscina]
        return np.concatenate((
            q['circuito']/masse, [dh, -q['portata_evaporata']], q['cumulati'],
            q['pareti']/np.tile(capacita_nodo_parete, 2),
        ))

    # 4. Arresti ai limiti del modello: sempre attivi, senza opzioni nascoste.

    # Arresto quando uno strato della piscina si avvicina a saturazione.
    def limite_saturazione(t, stato):
        return (
            temperatura_saturazione(c.pressione_atm_Pa) - c.margine_pool_sat_K
            - float(np.max(acqua_piscina(stato, True)['T']))
        )


    # Arresto quando una cella interna raggiunge il limite della tabella liquida.
    def limite_interno(t, stato):
        return float(tabella_secondario.h[-1])-max(stato[:n_circuito])


    # Arresto a 94,2 °C: oltre questo valore Shah non viene estrapolato.
    def limite_shah(t, stato):
        return tabella_piscina.h_from_t(94.2)-stato[indici_entalpie_piscina][-1]


    # Con vento o aria fredda la piscina puo raffreddarsi fino al limite inferiore.
    def limite_shah_inferiore(t, stato):
        return float(np.min(stato[indici_entalpie_piscina]))-tabella_piscina.h_from_t(7.1)


    # Arresto prima di richiedere un modello di condensazione superficiale.
    def limite_condensa(t, stato):
        T = float(acqua_piscina(stato, True)['T'][-1])
        return vapore(T)[1]-p_aria_vapore


    # Arresto se il livello raggiunge il bordo: lo sfioro non e modellato.
    def bordo(t, stato):
        return c.piscina_altezza_m-acqua_piscina(stato, True)['livello']


    # Arresto quando la superficie libera raggiunge il cielo del tubo.
    def scopertura(t, stato):
        return acqua_piscina(stato, True)['livello']-(c.luce_fondo_m+c.diametro_esterno_m)

    eventi = [limite_saturazione, limite_interno, limite_shah, bordo, scopertura,
              limite_shah_inferiore, limite_condensa]
    nomi = ['PISCINA_VERSO_BOILING_SATURO: NON_IMPLEMENTATO',
            'FLUIDO_INTERNO_PROSSIMO_SATURAZIONE', 'SHAH_94_2_C: LIMITE VALIDITA',
            'BORDO_PISCINA: SFIORO NON_MODELLATO', 'SCOPERTURA_TUBO',
            'SHAH_7_1_C: LIMITE VALIDITA', 'CONDENSA_SUPERFICIALE: NON_MODELLATA']

    # Ogni evento ferma il calcolo quando il margine scende attraverso zero.
    for evento in eventi:
        evento.terminal = True
        evento.direction = -1

    # 5. Stato iniziale e integrazione: LSODA uniforme, Eulero implicito a strati.

    # Converto le temperature iniziali in entalpie e inizializzo gli accumuli a zero.
    h_pool0 = tabella_piscina.h_from_t(c.piscina_t0_C)
    stato_iniziale = np.concatenate((np.full(n_circuito, tabella_secondario.h_from_t(c.temperatura_iniziale_secondario_C)),
                          np.full(n_strati, h_pool0),
                          [massa_piscina_iniziale, 0.0, 0.0, 0.0, 0.0], np.full(2*n_serpentina, c.piscina_t0_C)))

    # Assegno tolleranze assolute distinte a entalpie, masse, energia e temperature.
    atol = np.concatenate((np.full(n_circuito+n_strati, c.atol_entalpia_Jkg), [1e-4, 1e-7, 1e-1, 1e-1, 1e-1],
                            np.full(2*n_serpentina, c.atol_parete_K)))

    # Converto la durata richiesta da ore a secondi.
    fine = c.durata_ore*3600

    # Integro i medesimi scambi con il metodo scelto e localizzo gli arresti.
    if piscina['modello'] == 'uniforme':
        soluzione = solve_ivp(bilanci, (0, fine), stato_iniziale, method='LSODA', dense_output=True,
                        events=eventi, rtol=c.rtol, atol=atol, max_step=c.max_passo_s)
        if not soluzione.success:
            raise RuntimeError('Integrazione fallita: '+soluzione.message)
        tempi = np.append(np.arange(0, fine, c.output_ogni_s), fine)
        tempi = np.append(tempi[tempi < soluzione.t[-1]-1e-8], soluzione.t[-1])
        stato = soluzione.sol(tempi)
    else:
        indici = dict(strati=indici_entalpie_piscina, massa=indice_massa_piscina,
                      pareti=slice(inizio_parete, inizio_parete+2*n_serpentina), cumulati=indici_cumulati)
        soluzione = integra_strati(sorgenti, stato_iniziale, piscina, indici, masse,
                                  np.tile(capacita_nodo_parete, 2), eventi, c)
        tempi, stato = soluzione.t, soluzione.y
    T_fluido = tabella_secondario.at_h(stato[:n_circuito])
    geometrie = [acqua_piscina(stato[:, j]) for j in range(len(tempi))]
    T_piscina = np.array([g['T_media'] for g in geometrie])
    T_strati = np.array([g['T'] for g in geometrie]).T
    masse_strati = np.array([g['masse'] for g in geometrie]).T
    T_superficie = T_strati[-1]
    Mp = stato[indice_massa_piscina]

    # Calcolo la variazione di energia immagazzinata nel fluido del circuito [J].
    E_circuito = np.dot(masse, stato[:n_circuito]-stato[:n_circuito, [0]])

    # Calcolo la variazione di M*h della piscina, con massa variabile [J].
    E_pool = np.sum(masse_strati*stato[indici_entalpie_piscina], axis=0)-massa_piscina_iniziale*h_pool0

    # Sommo l'accumulo nei due nodi metallici rispetto all'istante iniziale [J].
    E_parete = capacita_nodo_parete @ (
        (stato[indici_parete_interna]-stato[indici_parete_interna, 0][:, None])
        + (stato[indici_parete_esterna]-stato[indici_parete_esterna, 0][:, None])
    )

    # Controllo: accumuli - energia riscaldatore + tutte le energie uscenti = 0.
    residuo = (E_circuito+E_parete+E_pool-c.potenza_riscaldatore_kw*1000*tempi
               + stato[indice_energia_vapore]+stato[indice_energia_convezione]
               + stato[indice_energia_irraggiamento])
    evento = next((nome for nome, ts in zip(nomi, soluzione.t_events) if len(ts)), 'DURATA_COMPLETATA')

    # 6. Risultati, bilanci di controllo e diagnostiche.

    # Ricalcolo gli scambi sugli stati salvati, senza estensioni provvisorie.
    dati = [scambi(stato[:, j]) for j in range(len(tempi))]
    evaporazioni = [evaporazione(float(T), c, area, p_aria_vapore) for T in T_superficie]
    atmosfera = [scambi_atmosfera(float(T), c, area, p_aria_vapore, e[0], proprieta_atmosfera)
                 for T, e in zip(T_superficie, evaporazioni)]
    Q_pool = np.array([float(sum(scambi_attuali['Q_piscina'])) for scambi_attuali in dati])
    Q_fluido = np.array([float(np.sum(scambi_attuali['Q_fluido'])) for scambi_attuali in dati])

    # La differenza tra potenza lato fluido e lato piscina resta nella parete [W].
    Q_accumulo = np.array([float(np.sum(scambi_attuali['Q_fluido']-scambi_attuali['Q_piscina'])) for scambi_attuali in dati])

    # Converto l'incremento di flusso boiling in potenza per metro [W/m].
    extra = np.array([scambi_attuali['extra']*math.pi*c.diametro_esterno_m for scambi_attuali in dati]).T

    # Memorizzo quali celle superano la soglia ONB a ciascun istante.
    regimi = np.array([scambi_attuali['regime'] for scambi_attuali in dati]).T
    avvisi = []
    if any(a['naturale_fuori_campo'] for a in atmosfera):
        avvisi.append('Superficie libera: convezione naturale fuori campo Rayleigh; valori estrapolati')
    if any(a['forzata_fuori_campo'] for a in atmosfera):
        avvisi.append('Superficie libera: convezione forzata fuori campo Reynolds/Prandtl')
    if c.vento_a_03m_m_s > 8.5:
        avvisi.append('Vento oltre 8.5 m/s: fuori intervallo dei dati Shah riportati da ASHRAE')
    if any(np.any((scambi_attuali['Re'] > 2300) & (scambi_attuali['Re'] < 4000)) for scambi_attuali in dati):
        avvisi.append('Transizione Reynolds: interpolazione Gnielinski 2013')
    # A t=0, parete e piscina alla stessa temperatura danno Ra=0 e scambio nullo.
    inizio_controllo_ra = 1 if tempi[0] == 0 and np.all(stato_iniziale[indici_parete_esterna] == c.piscina_t0_C) else 0
    if any(np.any((scambi_attuali['Ra'] < 1e-5) | (scambi_attuali['Ra'] > 1e12)) for scambi_attuali in dati[inizio_controllo_ra:]):
        avvisi.append('Churchill-Chu fuori intervallo Rayleigh')

    # Confronto il massimo flusso locale con Zuber: solo indicatore diagnostico.
    chf = np.array([float(np.max(scambi_attuali['Q_piscina']/lunghezze_celle_m[celle_serpentina]/(math.pi*c.diametro_esterno_m))/
                          zuber_saturated_chf_W_m2(scambi_attuali['sat'])) for scambi_attuali in dati])
    if np.any(chf >= 1):
        avvisi.append('Superato CHF Zuber: sola diagnostica, non limite validato')
    if piscina['modello'] == 'stratificata' and np.any(regimi):
        avvisi.append('ONB presente: scambio PRHR conservato; trasporto e mescolamento delle bolle non modellati')
    # Mantengo i nomi delle chiavi usati da main.py e dai confronti precedenti.
    return dict(
        L=L, tempo_s=tempi,
        T_circuito_C=T_fluido, T_piscina_C=T_piscina, massa_piscina_kg=Mp,
        livello_m=np.array([g['livello'] for g in geometrie]),
        modello_piscina=piscina['modello'], T_strati_C=T_strati,
        T_superficie_C=T_superficie, T_fascia_tubi_C=T_strati[piscina['indice_tubo']],
        massa_strati_kg=masse_strati, entalpia_strati_Jkg=stato[indici_entalpie_piscina],
        quote_strati_m=np.array([g['quote'] for g in geometrie]).T,
        indice_strato_tubi=piscina['indice_tubo'], E_piscina_J=E_pool,
        residuo_massa_kg=Mp+stato[indice_massa_evaporata]-massa_piscina_iniziale,
        Q_miscelamento_W=(np.array([d['mixing'] for d in soluzione.diagnostiche]).T
                          if piscina['modello'] == 'stratificata' else np.zeros((0, len(tempi)))),
        Q_conduzione_strati_W=(np.array([d['conduzione'] for d in soluzione.diagnostiche]).T
                               if piscina['modello'] == 'stratificata' else np.zeros((0, len(tempi)))),
        portate_interne_kg_s=(np.array([d['portate'] for d in soluzione.diagnostiche]).T
                             if piscina['modello'] == 'stratificata' else np.zeros((0, len(tempi)))),
        n_valutazioni=soluzione.nfev,
        evaporata_kg=stato[indice_massa_evaporata],
        E_evaporazione_J=stato[indice_energia_vapore],
        E_convezione_J=stato[indice_energia_convezione],
        E_irraggiamento_J=stato[indice_energia_irraggiamento],
        Q_evaporazione_W=np.array([e[1] for e in evaporazioni]),
        portata_evaporata_kg_s=np.array([e[0] for e in evaporazioni]),
        Q_convezione_W=np.array([a['Q_convezione'] for a in atmosfera]),
        Q_irraggiamento_W=np.array([a['Q_irraggiamento'] for a in atmosfera]),
        h_naturale_W_m2K=np.array([a['h_naturale'] for a in atmosfera]),
        h_forzata_W_m2K=np.array([a['h_forzata'] for a in atmosfera]),
        h0_superficie_W_m2K=np.array([a['h0'] for a in atmosfera]),
        h_superficie_W_m2K=np.array([a['h'] for a in atmosfera]),
        phi_ackermann=np.array([a['phi'] for a in atmosfera]),
        fattore_ackermann=np.array([a['fattore_ackermann'] for a in atmosfera]),
        Ra_superficie=np.array([a['Ra'] for a in atmosfera]),
        Re_superficie=np.array([a['Re'] for a in atmosfera]),
        modello_convezione_mista=c.modello_convezione_mista,
        vento_a_03m_m_s=c.vento_a_03m_m_s,
        Q_piscina_W=Q_pool, Q_fluido_W=Q_fluido,
        Q_accumulo_W=Q_accumulo, E_parete_J=E_parete,
        residuo_J=residuo, x_m=posizioni_serpentina_m,
        T_serpentina_C=T_fluido[celle_serpentina],
        T_parete_interna_C=stato[indici_parete_interna],
        T_parete_esterna_C=stato[indici_parete_esterna],
        q_lineare_W_m=np.array([
            scambi_attuali['Q_piscina']/lunghezze_celle_m[celle_serpentina]
            for scambi_attuali in dati
        ]).T,
        extra_W_m=extra, regime=regimi,
        lunghezza_ONB_m=lunghezze_celle_m[celle_serpentina]@regimi,
        T_ONB_C=np.array([scambi_attuali['T_ONB'] for scambi_attuali in dati]),
        rapporto_CHF=chf,
        ingresso_C=T_fluido[n_mandata-1],
        uscita_C=T_fluido[n_mandata+n_serpentina-1],
        evento=evento, avvisi=avvisi,
    )
