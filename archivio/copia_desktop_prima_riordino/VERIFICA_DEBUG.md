# HEATREM v1.2 — verifica numerica ONB (10 m, 8 ore)

Data: 9 novembre 2026. Acqua reale IAPWS-IF97; nessun FakeWater nelle prove da 8 ore.

## Esito e modifica

In `solver.py`, `solve_ivp(..., method='BDF')` diventa `method='LSODA'`. Restano identiche tutte le equazioni, le tabelle, le tolleranze predefinite, le correlazioni, lo switch netto ONB, le due capacità della parete e gli eventi di validità. Nessun raccordo, smoothing, isteresi o boiling saturo aggiunto.

## Causa riprodotta

La corsa BDF riproduce esattamente i CSV originali, compreso il minimo a 4,125 m. Durante il passaggio ONB la differenza finita del Jacobiano attraversa il salto di flusso: misura il salto diviso una perturbazione molto piccola. La diagonale della cella passa da circa -0,77 a -201.028,76 1/s. BDF riutilizza questa matrice fino a fine corsa. Le piccole correzioni Newton non garantiscono più un piccolo residuo delle equazioni fisiche.

A 28.800 s, per la cella a 4,125 m, la variazione effettiva numerica è -0,005544 K/s, mentre la RHS dello stesso stato prescrive +1,513025 K/s. Questo dimostra un falso avanzamento numerico, non un semplice errore di indicizzazione CSV. La traccia riproducibile è in `jacobian_trace.json` e `trace_jacobian.py`.

Ridurre solo il passo BDF a 5 s non basta: resta uno scarto massimo parete di circa 66,89 W nei campioni controllati. Anche BDF con rtol=1e-7 e passo 5 s mostra scarti fino a 119,53 W, benché il profilo finale appaia corretto. Non basta quindi controllare il solo profilo finale o il solo residuo energetico globale.

## Confronto finale prima/dopo

| Grandezza | Prima: BDF | Dopo: LSODA |
|---|---:|---:|
| T piscina [°C] | 82.128451 | 82.126147 |
| Q piscina [kW] | 49.511257 | 49.991138 |
| Q accumulo parete [W] | 511.081368 | 0.826521 |
| Energia netta parete [MJ] | 2.274019 | 2.278133 |
| Max residuo energetico globale [J] | 1991.294639 | 1180.149391 |
| Max difetto derivata parete campionata [W] | 452.009838 | 0.168406 |

| x [m] | Tw esterna prima [°C] | Tw esterna dopo [°C] | q prima [W/m] | q dopo [W/m] |
|---|---:|---:|---:|---:|
| 3.875 | 103.434879 | 103.437349 | 5088.860 | 5090.378 |
| 4.125 | 97.511251 | 102.739682 | 3268.972 | 4867.672 |
| 4.375 | 102.022635 | 102.084824 | 4634.035 | 4654.465 |

![Confronto](debug_results/confronto_10m.png)

## Bilancio della parete e istanti di esportazione

`Ew = sum(Ci*(Twi-Twi0) + Co*(Two-Two0))` e `dEw/dt = sum(Qin-Qout)`. La conduzione fra i due nodi si cancella esattamente. Queste equazioni erano già corrette e non sono state cambiate.

Le potenze CSV vengono rivalutate dallo stesso vettore di stato e dallo stesso istante delle temperature; anche il profilo finale usa l’ultimo stato effettivo. Non è stato trovato un disallineamento temporale negli export.

Controlli indipendenti: (1) derivata centrata della soluzione continua del risolutore con epsilon=0,001 s, agli istanti interni di output; (2) integrale trapezoidale della RHS valutata sulla soluzione continua ogni secondo, da 0 a 28.800 s; (3) confronto integrale sui 600 s finali usando direttamente i CSV a 120 s.

Integrale della potenza netta parete ogni secondo: 2278163.487578 J; energia netta dagli stati: 2278132.524490 J. Scarto: 30.963088 J (0.001359%). Con campioni ogni 10 s lo scarto era 585,07 J: la quadratura grossolana è meno accurata. Prima della correzione, anche a 1 s lo scarto era 335.752,78 J.

Il residuo globale LSODA predefinito resta circa 1,18 kJ su 1,44 GJ entranti (8,2e-7). Il bilancio non è matematicamente esatto a tolleranza finita; la verifica di parete è indispensabile perché un piccolo residuo globale, da solo, nascondeva il difetto locale.

## Raffinamento numerico

| Caso | Metodo | Celle coil | max passo [s] | rtol | T piscina finale [°C] | Q piscina finale [W] | Max residuo globale [J] |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline | BDF | 40 | 30 | 3e-05 | 82.128451191 | 49511.257491 | 1991.295 |
| step | BDF | 40 | 5 | 3e-05 | 82.125711737 | 49983.942379 | 4290.659 |
| tight | BDF | 40 | 5 | 1e-07 | 82.126301153 | 49991.141768 | 551.653 |
| fixed | LSODA | 40 | 30 | 3e-05 | 82.126147111 | 49991.138210 | 1180.149 |
| fixed_refined | LSODA | 40 | 15 | 1e-05 | 82.126251049 | 49991.144154 | 419.251 |
| fixed80_refined | LSODA | 80 | 15 | 1e-05 | 82.126293654 | 49991.132429 | 1156.322 |

Con LSODA, passando da 30 s / rtol 3e-5 a 15 s / rtol 1e-5 (atol entalpia 0,15→0,05 J/kg; atol parete 1e-4→3e-5 K), la piscina finale cambia di 0.000103938 °C e la potenza di 0.005944 W. Il massimo cambiamento del profilo di parete sulle stesse 40 celle è 0.000096146 K.

Alle stesse impostazioni raffinate, 40→80 celle della sola serpentina: differenza piscina 0.000042605 °C; differenza potenza 0.011724 W; differenza massima Tw dopo interpolazione lineare dei centri 80→40: 0.087044 K. Le 12 celle di mandata e le 12 di ritorno restano invariate. Questo è un controllo di sensibilità alla griglia della serpentina, non una stima dell’ordine di convergenza dell’intero circuito.

## Test, riproduzione e limiti

Prima: **47 passed**. Dopo: **48 passed**, nessuno skipped, IAPWS presente. Il nuovo test `tests/test_onb_regression.py` esegue il caso reale da 10 m per 8 ore, verifica il profilo, il bilancio integrale sugli ultimi 600 s, il bilancio istantaneo e la coerenza dei CSV. Gli altri test coprono inerzia, correlazioni, massa, energia, eventi e output. Compilazione Python dei file modificati completata.

Ambiente utilizzato: Python 3.12.11, NumPy 2.5.4, SciPy 1.18.1, IAPWS 1.5.5, Matplotlib 3.11.2, pytest 9.2.0. I log dei test sono inclusi.

Dalla cartella del progetto, con le dipendenze di `requirements.txt` installate:

```text
python -m pytest -q --basetemp=.pytest_tmp
python verifica_debug.py baseline
python verifica_debug.py step
python verifica_debug.py tight
python verifica_debug.py fixed_quad
python verifica_debug.py fixed_refined
python verifica_debug.py fixed80_refined
python trace_jacobian.py
```

Lo script di verifica usa una cache ONB esatta esclusivamente per evitare valutazioni identiche ripetute: non arrotonda chiavi, temperature, pressioni o flussi e non cambia l’algoritmo della soglia. Il modello ordinario non è stato modificato per aggiungere questa cache. Le durate registrate dipendono anche dalle prove eseguite contemporaneamente.

I risultati verificati sono quelli delle corse completate nella tabella. Prove LSODA ulteriori con rtol=1e-6, 1e-7 e 1e-8 sono state avviate ma interrotte per costo numerico; non vengono presentate come convergenza dimostrata a quelle tolleranze. Lo switch resta discontinuo e può produrre commutazioni ravvicinate: la correzione elimina il falso profilo osservato e supera i controlli riportati, senza dimostrare regolarità/unicità della soluzione per ogni configurazione.

Non è una validazione sperimentale delle correlazioni o dei parametri HEATREM. I casi reali da 8 e 12 m non sono stati rieseguiti dopo la modifica. Il boiling saturo resta non implementato, con il controllo di validità esistente invariato.

## Limite intrinseco dello switch netto

Una prova diagnostica con derivate unilaterali sul ramo corrente elimina il Jacobiano spurio, ma BDF si arresta a 22.837,734620 s. Nello stato di arresto, cella x=3,875 m e Tw≈T_ONB=102,791458 °C: appena sotto soglia Qcond=1277,792912 W e Qout=1277,718954 W (dTwo/dt=+0,000218 K/s); appena sopra Qcond=1277,792876 W e Qout=1278,651349 W (dTwo/dt=-0,002532 K/s). I due rami spingono verso la soglia da lati opposti. Le commutazioni ravvicinate sono quindi una difficoltà reale della legge discontinua, oltre al falso avanzamento BDF. Questa prova è diagnostica: il Jacobiano unilaterale non fa parte della correzione consegnata.

LSODA mantiene le leggi nette e supera le verifiche numeriche qui riportate, ma non trasforma questa legge in un modello regolare di innesco. I risultati integrati e il profilo convergono alle risoluzioni provate; non si attribuisce significato sperimentale alle commutazioni su tempi arbitrariamente piccoli. Per una trattazione fisica dell'innesco o tolleranze molto più severe servirebbe un passo scientifico dedicato, non un raccordo artificiale nascosto.

## Fonti tecniche e tracciabilità

- [SciPy BDF: Jacobiano e controllo delle tolleranze](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.BDF.html).
- [Codice SciPy BDF](https://github.com/scipy/scipy/blob/v1.18.1/scipy/integrate/_ivp/bdf.py): `solve_bdf_system` e riuso del Jacobiano; verificato anche il sorgente della libreria effettivamente installata.
- [SciPy LSODA](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.LSODA.html).
- Le correlazioni sono quelle del progetto originale: nessuna formula fisica modificata e nessuna nuova giustificazione scientifica richiesta per sostituirle.

La sola modifica al modello operativo è in `solver.py` (metodo e commento). I file aggiunti sono esclusivamente test, strumenti di verifica, risultati e questo rapporto.
