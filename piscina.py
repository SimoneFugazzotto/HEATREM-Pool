"""Piscina a strati: geometria mobile e mescolamento conservativo.

Cadafalch et al. (2015), sez. 2.4: risolvo nuovamente il passo imponendo
temperatura comune ai nodi invertiti. Non uso una conducibilita infinita
numerica: sommo i loro bilanci, che ne e il limite algebrico esatto.
Massa variabile, entalpia IAPWS e movimento delle facce sono estensioni HEATREM.
"""
from types import SimpleNamespace
import math
import numpy as np
from scipy.optimize import root


def prepara_piscina(c, L, tabella):
    """Strati dal fondo alla superficie; un solo strato contiene tutto il tubo."""
    area = c.piscina_lato_m*c.piscina_lungo_m
    volume_tubo = math.pi*c.diametro_esterno_m**2/4*L
    modello = getattr(c, 'modello_piscina', 'uniforme')
    sotto = c.n_strati_sotto_serpentina if modello == 'stratificata' else 0
    sopra = c.n_strati_sopra_serpentina if modello == 'stratificata' else 0
    cielo = c.luce_fondo_m+c.diametro_esterno_m
    quote_fisse = np.append(np.linspace(0, c.luce_fondo_m, sotto+1), cielo)
    volumi_fissi = area*np.diff(quote_fisse)
    volumi_fissi[-1] -= volume_tubo
    if modello == 'stratificata' and np.any(volumi_fissi <= 0):
        raise ValueError('Volume acqua non positivo nella fascia dei tubi')
    return dict(c=c, tabella=tabella, area=area, volume_tubo=volume_tubo,
                modello=modello, n=sotto+1+sopra, indice_tubo=sotto,
                sotto=sotto, sopra=sopra, cielo=cielo, quote_fisse=quote_fisse,
                volumi_fissi=volumi_fissi)


def geometria(entalpie, massa, p, provvisorio=False):
    """Dalle masse e densita ricavo i volumi, le quote e il battente sui tubi."""
    h = np.atleast_1d(entalpie)
    T = np.asarray(p['tabella'].at_h(h, solver_trial=provvisorio))
    rho = np.asarray(p['tabella'].at_t(T)['rho'])
    if p['modello'] == 'uniforme':
        masse = np.array([massa])
        quote = np.array([0., (massa/rho[0]+p['volume_tubo'])/p['area']])
        battente = rho[0]*max(quote[-1]-p['cielo'], 0)
    else:
        # Sotto il cielo del tubo le facce sono fisse; sopra si muovono con H.
        nf = p['sotto']+1
        masse_fisse = rho[:nf]*p['volumi_fissi']
        altezza_superiore = (massa-masse_fisse.sum())/(p['area']*rho[nf:].mean())
        quote = np.concatenate((p['quote_fisse'],
                                p['cielo']+altezza_superiore*np.arange(1, p['sopra']+1)/p['sopra']))
        masse = np.concatenate((masse_fisse,
                                rho[nf:]*p['area']*altezza_superiore/p['sopra']))
        battente = masse[nf:].sum()/p['area']
    if not provvisorio and (np.any(masse <= 0) or np.any(np.diff(quote) <= 0)):
        raise ValueError('Strati senza acqua o serpentina scoperta')
    return dict(T=T, rho=rho, masse=masse, quote=quote,
                centri=(quote[:-1]+quote[1:])/2, livello=quote[-1],
                pressione_tubo=p['c'].pressione_atm_Pa+9.80665*battente,
                T_media=float(p['tabella'].at_h(np.dot(masse, h)/massa,
                                               solver_trial=provvisorio)))


def trasporto(entalpie, nuova, precedente, dt, p):
    """Conduzione molecolare e spostamento di massa richiesto dalla continuita.

    La portata e relativa alle facce mobili: non e un ricircolo da quantita
    di moto. Serve per conservare massa ed entalpia quando rho e H cambiano.
    """
    T = nuova['T']
    distanze = np.maximum(np.diff(nuova['quote']), 1e-10)/2
    k = p['tabella'].at_t(T)['k']
    condotta = p['area']*(T[:-1]-T[1:])/(distanze[:-1]/k[:-1]+distanze[1:]/k[1:])
    portate = -np.cumsum(nuova['masse']-precedente['masse'])[:-1]/dt
    h_donatore = np.where(portate >= 0, entalpie[:-1], entalpie[1:])
    advettiva = portate*h_donatore
    netta = np.zeros(len(T))
    netta[:-1] -= condotta+advettiva
    netta[1:] += condotta+advettiva
    return netta, condotta, portate


def gruppi_invertiti(entalpie, masse, gruppi):
    """Trovo gruppi contigui instabili; la media serve solo a scegliere i vincoli.

    La soluzione finale verra ricalcolata dai bilanci originali del passo.
    Sopra 7.1 C la densita dell'acqua diminuisce monotonicamente con h.
    """
    blocchi = []
    for g in range(int(gruppi.max())+1):
        indici = np.flatnonzero(gruppi == g)
        blocchi.append([indici.tolist(), float(masse[indici].sum()),
                        float(np.dot(masse[indici], entalpie[indici]))])
        while len(blocchi) > 1 and blocchi[-2][2]/blocchi[-2][1] > blocchi[-1][2]/blocchi[-1][1]+1e-5:
            b = blocchi.pop()
            a = blocchi.pop()
            blocchi.append([a[0]+b[0], a[1]+b[1], a[2]+b[2]])
    nuovi = np.empty_like(gruppi)
    for g, (indici, _, _) in enumerate(blocchi):
        nuovi[indici] = g
    return nuovi


def passo_implicito(precedente, dt, sorgenti, p, indici, masse_circuito, capacita_parete):
    """Bilanci impliciti; selettore ONB esplicito e mixing nello stesso passo."""
    ih, im, iw = indici['strati'], indici['massa'], indici['pareti']
    if hasattr(sorgenti, 'prepara_passo'):
        sorgenti = sorgenti.prepara_passo(precedente)
    nc = len(masse_circuito)
    vecchia = geometria(precedente[ih], precedente[im], p)
    energia_vecchia = vecchia['masse']*precedente[ih]
    gruppi = np.arange(p['n'])
    tentativo = precedente.copy()
    nfev = 0
    # Scalare le entalpie a temperature equivalenti rende il sistema ben condizionato.
    cp_ref = 4200.
    massa_ref = precedente[im]
    for iterazione in range(p['n']):
        ng = int(gruppi.max())+1
        h_gruppi = np.array([np.average(tentativo[ih][gruppi == g],
                                       weights=vecchia['masse'][gruppi == g]) for g in range(ng)])
        x0 = np.concatenate((tentativo[:nc]/cp_ref, h_gruppi/cp_ref,
                             [tentativo[im]/massa_ref], tentativo[iw]))

        def ricostruisci(x):
            stato = precedente.copy()
            stato[:nc] = x[:nc]*cp_ref
            stato[ih] = x[nc:nc+ng][gruppi]*cp_ref
            stato[im] = x[nc+ng]*massa_ref
            stato[iw] = x[nc+ng+1:]
            return stato

        def residui(x):
            stato = ricostruisci(x)
            nuova = geometria(stato[ih], stato[im], p, provvisorio=True)
            q = sorgenti(stato)
            trasportata, _, _ = trasporto(stato[ih], nuova, vecchia, dt, p)
            errore_nodi = nuova['masse']*stato[ih]-energia_vecchia-dt*(q['piscina']+trasportata)
            errore_gruppi = np.bincount(gruppi, weights=errore_nodi, minlength=ng)
            masse_gruppi = np.bincount(gruppi, weights=vecchia['masse'], minlength=ng)
            return np.concatenate((
                (masse_circuito*(stato[:nc]-precedente[:nc])-dt*q['circuito'])/(masse_circuito*cp_ref),
                errore_gruppi/(masse_gruppi*cp_ref),
                [(stato[im]-precedente[im]+dt*q['portata_evaporata'])/massa_ref],
                (capacita_parete*(stato[iw]-precedente[iw])-dt*q['pareti'])/capacita_parete,
            ))

        def jacobiano(x):
            # Il circuito e le pareti hanno accoppiamenti locali. Perturbo insieme
            # celle indipendenti; solo geometria e gruppi richiedono colonne intere.
            J = np.zeros((len(x), len(x)))
            righe = np.arange(nc)
            coeff = dt*getattr(p['c'], 'portata_kg_s', 0.)/masse_circuito
            J[righe, righe] = 1+coeff
            J[righe, (righe-1) % nc] -= coeff
            stato = ricostruisci(x)
            base = sorgenti(stato)
            eps = 1e-5
            prova = stato.copy()
            prova[:nc] += cp_ref*eps
            q = sorgenti(prova)
            J[righe, righe] -= dt*(q['circuito']-base['circuito'])/(masse_circuito*cp_ref*eps)
            nw = len(capacita_parete)//2
            if nw:
                celle = np.arange(p['c'].n_celle_mandata, p['c'].n_celle_mandata+nw)
                interne = nc+ng+1+np.arange(nw)
                esterne = interne+nw
                J[interne, celle] = -dt*(q['pareti'][:nw]-base['pareti'][:nw])/(capacita_parete[:nw]*eps)
                for faccia, colonne in [(0, interne), (nw, esterne)]:
                    prova = stato.copy()
                    prova[iw.start+faccia:iw.start+faccia+nw] += eps
                    q = sorgenti(prova)
                    delta = q['pareti']-base['pareti']
                    J[interne, colonne] = -dt*delta[:nw]/(capacita_parete[:nw]*eps)
                    J[esterne, colonne] = -dt*delta[nw:]/(capacita_parete[nw:]*eps)
                    J[colonne, colonne] += 1
                    J[celle, colonne] = -dt*(q['circuito'][celle]-base['circuito'][celle])/(masse_circuito[celle]*cp_ref*eps)
                    if faccia == nw:
                        g = gruppi[p['indice_tubo']]
                        mg = vecchia['masse'][gruppi == g].sum()
                        J[nc+g, colonne] = dt*(delta[:nw]+delta[nw:])/(mg*cp_ref*eps)
            r0 = residui(x)
            for colonna in range(nc, nc+ng+1):
                prova = x.copy()
                prova[colonna] += eps
                J[:, colonna] = (residui(prova)-r0)/eps
            return J

        soluzione = root(residui, x0, jac=jacobiano, method='hybr', options={'xtol': 1e-9})
        nfev += soluzione.nfev
        errore = residui(soluzione.x)
        if not np.all(np.isfinite(errore)) or np.max(abs(errore)) > 1e-7:
            # Se il Jacobiano locale non converge, riparto dall'ultimo tentativo
            # con differenze finite complete. Le soglie sui residui non cambiano.
            alternativa = root(residui, soluzione.x, method='hybr', options={'xtol': 1e-9})
            nfev += alternativa.nfev
            altro_errore = residui(alternativa.x)
            if np.all(np.isfinite(altro_errore)) and (not np.all(np.isfinite(errore))
                                                     or np.max(abs(altro_errore)) < np.max(abs(errore))):
                soluzione, errore = alternativa, altro_errore
        # Anche uno stop per scarso progresso e accettabile solo se i bilanci convergono.
        if not np.all(np.isfinite(errore)) or np.max(abs(errore)) > 1e-7:
            raise RuntimeError(f'Passo stratificato non convergente: residuo {np.max(abs(errore)):g}')
        tentativo = ricostruisci(soluzione.x)
        nuova = geometria(tentativo[ih], tentativo[im], p, provvisorio=True)
        nuovi_gruppi = gruppi_invertiti(tentativo[ih], nuova['masse'], gruppi)
        if np.array_equal(nuovi_gruppi, gruppi):
            q = sorgenti(tentativo)
            tentativo[indici['cumulati']] = precedente[indici['cumulati']]+dt*q['cumulati']
            trasportata, condotta, portate = trasporto(tentativo[ih], nuova, vecchia, dt, p)
            # Il residuo del singolo nodo ricostruisce il flusso convettivo interno al gruppo.
            residuo_nodi = (nuova['masse']*tentativo[ih]-energia_vecchia)/dt-q['piscina']-trasportata
            mixing = -np.cumsum(residuo_nodi)[:-1]
            return tentativo, dict(nfev=nfev, iterazioni=iterazione+1, gruppi=gruppi,
                                   mixing=mixing, conduzione=condotta, portate=portate)
        gruppi = nuovi_gruppi
    raise RuntimeError('Mescolamento non convergente')


def integra_strati(sorgenti, iniziale, p, indici, masse_circuito, capacita_parete, eventi, c):
    """Avanzo a passi impliciti; salvo gli stati risolti, senza interpolare le inversioni."""
    fine = c.durata_ore*3600
    uscite = np.append(np.arange(0, fine, c.output_ogni_s), fine)
    stato = iniziale.copy()
    t = 0.
    tempi, stati = [t], [stato.copy()]
    diagnostiche = [dict(mixing=np.zeros(p['n']-1), conduzione=np.zeros(p['n']-1),
                         portate=np.zeros(p['n']-1), gruppi=np.arange(p['n']))]
    t_eventi = [[] for _ in eventi]
    nfev = passi = ripetizioni = 0
    arresto = False
    for uscita in uscite[1:]:
        while t < uscita-1e-8:
            dt = min(c.max_passo_s, c.passo_stratificazione_s, uscita-t)
            prima = np.array([e(t, stato) for e in eventi])
            while True:
                try:
                    nuovo, info = passo_implicito(stato, dt, sorgenti, p, indici,
                                                  masse_circuito, capacita_parete)
                    break
                except (RuntimeError, ValueError, FloatingPointError) as errore:
                    dt /= 2
                    ripetizioni += 1
                    if dt < 1e-3:
                        arrestato = RuntimeError(f'Passo stratificato fallito a t={t:g} s: {errore}')
                        arrestato.stato = stato.copy()
                        arrestato.tempo_s = t
                        raise arrestato from errore
            dopo = np.array([e(t+dt, nuovo) for e in eventi])
            attraversati = np.flatnonzero((prima >= 0) & (dopo <= 0))
            if len(attraversati):
                # Localizzo il primo limite risolvendo nuovamente passi dal medesimo stato.
                basso, alto = 0., dt
                for _ in range(36):
                    mezzo = (basso+alto)/2
                    prova, dettagli = passo_implicito(stato, mezzo, sorgenti, p, indici,
                                                      masse_circuito, capacita_parete)
                    margini = np.array([e(t+mezzo, prova) for e in eventi])
                    if np.any(margini[attraversati] < 0):
                        alto = mezzo
                    else:
                        basso = mezzo
                        nuovo, info = prova, dettagli
                    if alto-basso < 1e-5:
                        break
                dt = basso
                if dt <= 0:
                    nuovo = stato.copy()
                indice_evento = int(attraversati[np.argmin(abs(
                    np.array([eventi[i](t+dt, nuovo) for i in attraversati])))])
                t_eventi[indice_evento].append(t+dt)
                arresto = True
            t += dt
            stato = nuovo
            nfev += info['nfev']
            passi += 1
            if arresto:
                break
        tempi.append(t)
        stati.append(stato.copy())
        diagnostiche.append(info)
        if arresto:
            break
    return SimpleNamespace(t=np.array(tempi), y=np.array(stati).T,
                           t_events=t_eventi, diagnostiche=diagnostiche,
                           nfev=nfev, passi=passi, ripetizioni=ripetizioni)
