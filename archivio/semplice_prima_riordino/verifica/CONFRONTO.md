# Confronto HEATREM originale / semplice

Esito: **PASSATO**.

Verifica eseguita l'11 novembre 2026. SciPy 1.18.1 e IAPWS 1.5.5.

Eseguite entrambe le versioni con acqua IAPWS reale, con gli stessi input
dei config attuali, in processi Python separati. Nessun dato storico riutilizzato.
Confrontati tutti i campioni ogni 120 s, incluso il punto finale, e tutte le celle.
I parametri comuni sono stati confrontati automaticamente; le impronte SHA-256
dei sorgenti originali prima/dopo coincidono. Nessun sorgente originale modificato.

Python 3.12.11; NumPy 2.5.4.
Tempo totale corse, confronto e grafici: 228.0 s.

| L [m] | Fine [h] | T originale [°C] | T semplice [°C] | Q originale [W] | Q semplice [W] |
|---|---|---|---|---|---|
| 8 | 8 | 81.999628715 | 81.999628715 | 49989.391295 | 49989.391295 |
| 10 | 8 | 82.000555992 | 82.000555992 | 49985.784203 | 49985.784203 |
| 12 | 8 | 82.001321407 | 82.001321407 | 49982.970381 | 49982.970381 |

| L [m] | Evap. originale [kg] | Evap. semplice [kg] | Max residuo orig. [J] | Max residuo semplice [J] |
|---|---|---|---|---|
| 8 | 344.657394407 | 344.657394407 | 1341.368366 | 1341.368365 |
| 10 | 345.364343006 | 345.364343006 | 1239.338601 | 1239.338580 |
| 12 | 345.848947947 | 345.848947947 | 783.831520 | 783.831522 |

## Differenze massime su tutto il transitorio

| L [m] | Grandezza | Max differenza assoluta | Tolleranza | Esito |
|---|---|---|---|---|
| 8 | T_piscina_C | 4.12115e-12 | 0.01 | OK |
| 8 | T_circuito_C | 2.23082e-10 | 0.05 | OK |
| 8 | T_parete_interna_C | 4.1598e-10 | 0.05 | OK |
| 8 | T_parete_esterna_C | 1.86387e-09 | 0.05 | OK |
| 8 | evaporata_kg | 1.73088e-11 | 0.05 | OK |
| 8 | massa_piscina_kg | 2.13731e-11 | 0.05 | OK |
| 8 | livello_m | 3.4972e-15 | 2e-05 | OK |
| 8 | Q_piscina_W | 1.21596e-07 | 100 | OK |
| 8 | Q_fluido_W | 6.44941e-08 | 100 | OK |
| 8 | E_parete_J | 8.75443e-07 | 500 | OK |
| 8 | E_evaporazione_J | 4.62532e-05 | 20000 | OK |
| 10 | T_piscina_C | 4.27747e-12 | 0.01 | OK |
| 10 | T_circuito_C | 8.94431e-11 | 0.05 | OK |
| 10 | T_parete_interna_C | 1.54131e-10 | 0.05 | OK |
| 10 | T_parete_esterna_C | 1.89857e-10 | 0.05 | OK |
| 10 | evaporata_kg | 2.73133e-11 | 0.05 | OK |
| 10 | massa_piscina_kg | 2.45564e-11 | 0.05 | OK |
| 10 | livello_m | 3.94129e-15 | 2e-05 | OK |
| 10 | Q_piscina_W | 1.19529e-07 | 100 | OK |
| 10 | Q_fluido_W | 2.17551e-08 | 100 | OK |
| 10 | E_parete_J | 1.92784e-07 | 500 | OK |
| 10 | E_evaporazione_J | 7.27177e-05 | 20000 | OK |
| 12 | T_piscina_C | 4.06857e-11 | 0.01 | OK |
| 12 | T_circuito_C | 1.4266e-09 | 0.05 | OK |
| 12 | T_parete_interna_C | 5.48572e-09 | 0.05 | OK |
| 12 | T_parete_esterna_C | 3.29259e-08 | 0.05 | OK |
| 12 | evaporata_kg | 1.73657e-10 | 0.05 | OK |
| 12 | massa_piscina_kg | 1.85537e-10 | 0.05 | OK |
| 12 | livello_m | 3.10862e-14 | 2e-05 | OK |
| 12 | Q_piscina_W | 3.20668e-06 | 100 | OK |
| 12 | Q_fluido_W | 4.72413e-07 | 100 | OK |
| 12 | E_parete_J | 1.49747e-05 | 500 | OK |
| 12 | E_evaporazione_J | 0.000464439 | 20000 | OK |

Le tolleranze sono fissate nel programma di confronto. Il residuo energetico
massimo deve inoltre restare sotto 1e-5 dell'energia entrante (minimo 1 J).
La rimozione dell'accumulatore nullo verso aria e la diversa organizzazione delle
operazioni possono cambiare il percorso adattivo di LSODA. Non si richiede identita bit a bit.

## ONB e limiti del confronto

Il regime ONB ha una soglia discontinua: si riporta la differenza tra le maschere,
senza usarla come criterio di convergenza fisica dell'innesco. Nessuna legge e stata raccordata.

- L=8 m: DURATA_COMPLETATA; differenza massima lunghezza ONB 8.88178e-16 m; 0 coppie cella/tempo con regime diverso.
- L=10 m: DURATA_COMPLETATA; differenza massima lunghezza ONB 0 m; 0 coppie cella/tempo con regime diverso.
- L=12 m: DURATA_COMPLETATA; differenza massima lunghezza ONB 4.44089e-16 m; 0 coppie cella/tempo con regime diverso.

La verifica dimostra equivalenza numerica sui casi provati; non valida il modello
sull'impianto reale e non ripete l'intera campagna di convergenza di celle/tolleranze.

Dati completi: `../results/confronto/`; CSV operativi: `../results/csv/`;
grafici: `../results/immagini/`. Gli input esatti e le impronte originali sono salvati
insieme ai risultati di confronto.

Riproduzione: `python verifica/confronta.py`, con la cartella originale accanto.

## Controlli aggiuntivi eseguiti

- Tabelle IAPWS: uguaglianza esatta di tutti i punti e di tutte le proprieta.
- Gnielinski: uguaglianza esatta in laminare, transizione e turbolento.
- Soglia ONB e flussi esterni prima/dopo l'innesco: uguaglianza esatta
  a temperature piscina 20, 40, 80 e 94 C.
- Shah: uguaglianza esatta a queste quattro temperature e rifiuto di 7 e 95 C.
- Transitorio breve di 72 s: conservazione della massa entro 1e-8 kg;
  residuo energetico massimo inferiore a 0,01 J.
- Prova dedicata a potenza aumentata: arresto per prossimita alla saturazione
  interna a 1,334806 s, prima della durata richiesta.
- Rifiuto della portata nulla e sintassi di tutti i file nuovi verificati.

Non sono stati rieseguiti tutti gli altri scenari di arresto o una campagna
di convergenza. Le immagini di confronto e dei profili sono state controllate
visivamente.
