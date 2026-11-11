# HEATREM 1.2 — verifiche della nuova parete dinamica

## Matematica e fisica

Per ogni cella, con area interna `Ai`, esterna `Ao` e resistenza metallica `R_w`, si integrano:

`C_i*dTw_i/dt= h_i Ai (Tf-Tw_i) - (Tw_i-Tw_o)/R_w`

`C_o*dTw_o/dt= (Tw_i-Tw_o)/R_w - q''_ext(Tw_o)*Ao`.

Le capacità `C_i=C_o=C_wall/2` sommano esattamente alla capacità calcolata dalla massa del tubo (non capacità aggiunta fittizia). Sommandole:

`dE_wall/dt = Q_fluid_to_wall - Q_wall_to_pool`.

Il fluido perde `Q_fluid_to_wall` e la piscina riceve `Q_wall_to_pool`, così tutti i flussi interni si cancellano nel bilancio globale. In stato stazionario la differenza tra le potenze tende a zero: `Q_fluido = Q_cond = Q_piscina`.

## Test automatici

**Ultima verifica locale:** `46 passed, 1 skipped` (test IAPWS assente nell'ambiente). Nessun test è stato eseguito con acqua IAPWS reale in questo ambiente; proprietà FakeWater usate per controlli di implementazione.

Tra i controlli:
1. Capacità metallica da geometria cilindrica e massa, verifica indipendente.
2. Equazioni differenziali di entrambe le facce confrontate con bilanci indipendenti.
3. Cancellazione esatta dei termini di conduzione nel bilancio della parete.
4. Conservazione globale a sorgente attiva/disattiva, con evaporazione opzionale.
5. Equilibrio uniforme iniziale: nessuna potenza scambiata né accumulo fittizio.
6. Legge PRHR intatta, nessun smoothstep ONB, nessuna legge di boiling saturo.
7. Passaggio effettivo all'ONB durante un transitorio senza radice di parete.
8. Legge di scambio esterno confrontata indipendentemente con la formula applicata.
9. Export CSV/PNG e test di convergenza già presenti dalla versione precedente.

## Prove integrate 8 ore (SOLO fluido matematico FakeWater)

| L serpentina | Stato | ONB attivo | max residuo integrato | Residuo su 1,44 GJ |
|---|---|---|---|---|
| 8 m | 8h terminate | sì | 744 J | 5,2e-7 |
| 10 m | 8h terminate | sì | 42.840 J | 3,0e-5 |
| 12 m | 8h terminate | sì | 3.611 J | 2,5e-6 |

I numeri sono **esclusivamente** prove numeriche del software: FakeWater ha proprietà artificiali (densità e viscosità costanti, saturazione semplificata) e non rappresenta HEATREM. La differenza nei residui, specialmente nel caso da 10 m, rende importante la sensibilità alle tolleranze dell'integratore e allo switch ONB.

## Test ANCORA DA ESEGUIRE

- `iapws` sul PC dell'utente, per tutte le condizioni reali.
- Bilancio energetico e stabilità con `rtol`, `max_passo_s` e discretizzazioni differenti vicino all'ONB.
- Verifica se lo switch netto di correlazioni produce oscillazioni/chattering in certe condizioni. L'aggiunta di capacità termica elimina il problema della radice algebrica, **non prova l'esistenza/unicità della soluzione di ogni problema con RHS discontinuo**.
- Sensibilità al tipo/metallo reale, alla temperatura iniziale della parete, al parametro `Csf` e al criterio ONB.
- Validazione sperimentale dei coefficienti per tubo con passate/confini vicini e della portata effettiva di circolazione naturale.

## Controllo supplementare di raffinamento su 4 ore (FakeWater, L=10 m)

A parità di condizioni, riducendo `rtol` da `3e-5` a `1e-5` e `max_passo_s` da 30 a 15 s:

| Configurazione | T piscina finale | Q piscina finale | max frazione ONB | max residuo E |
|---|---:|---:|---:|---:|
| rtol=3e-5, 30 s | 73,562049 °C | 49.665,05 W | 0,4500 | 172,98 J |
| rtol=1e-5, 15 s | 73,562129 °C | 49.665,06 W | 0,4500 | 72,90 J |

Differenze: 0,00008 °C e circa 0,01 W sui risultati finali. **È un controllo limitato di sensibilità numerica**, non una convergenza globale dimostrata per tutte le condizioni né una validazione HEATREM con IAPWS.
