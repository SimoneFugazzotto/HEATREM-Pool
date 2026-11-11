# HEATREM

Il modello principale e la versione semplice, ora direttamente in questa cartella.
Modifica `config.py`, poi esegui `main.py`.

## Avvio su questo PC

Apri `HEATREM.code-workspace` in VS Code. Apri `main.py` e premi F5, oppure
fai doppio clic su `avvia_windows.bat`. Entrambi usano il Python dedicato in
`.venv`, trasferito e riconfigurato insieme al modello.

Dal terminale PowerShell nella cartella HEATREM:

```powershell
& '.\.venv\Scripts\python.exe' .\main.py
```

Non avviare `config.py`, `solver.py` o `correlations.py`: sono moduli richiamati
da `main.py`. In VS Code resta disattivata l'integrazione sperimentale
Python Environments che causava la doppia quotatura dei percorsi con spazi.
Se avevi aperto il vecchio workspace, apri quello nuovo e ricarica la finestra.

## Dove leggere il codice

- `config.py`: geometria, condizioni fisiche e impostazioni numeriche, con unita.
- `solver.py`: segue l'ordine fisico del calcolo descritto sotto.
- `correlations.py`: proprieta IAPWS e correlazioni di scambio, con commenti ai passaggi.
- `main.py`: esecuzione dei casi, CSV e grafici.
- `verifica/`: confronto riproducibile con il modello precedente.
- `archivio/`: versioni di partenza, rapporti e test storici conservati.

## Come leggere simula

`simula(L, c=config)` simula una lunghezza L in metri. c contiene i parametri.
Le sei sezioni accompagnano il calcolo:

1. Proprieta e geometria: tabelle acqua, celle del circuito, masse, superfici,
   capacita termiche dei nodi di parete e distribuzione del riscaldatore.
2. `scambi`: dalle entalpie ricavo le temperature, calcolo Reynolds e Prandtl,
   poi h interno con Gnielinski. Calcolo pressione esterna e scambio con la
   piscina. Ottengo tre potenze distinte: fluido-parete, conduzione nella parete,
   parete-piscina. Sono diverse durante l'accumulo nel metallo.
3. `bilanci`: calcolo le derivate di entalpie, massa, accumuli e temperature
   di parete. LSODA richiama questa funzione per avanzare nel tempo.
4. Eventi: arresto ai limiti di temperatura, validita di Shah, bordo o immersione.
5. Integrazione: preparo lo stato iniziale, integro e campiono gli istanti di output.
6. Risultati: ricostruisco gli scambi, controllo il bilancio energetico e preparo
   le grandezze da esportare.

Il vettore `stato` contiene prima le entalpie del circuito, poi entalpia e massa
piscina, massa evaporata ed energia uscente cumulate, infine le temperature dei
due nodi di parete. Gli indici e le selezioni hanno nomi espliciti nel codice.
`solver_trial=True` riguarda soltanto valutazioni numeriche provvisorie per
localizzare gli arresti; i risultati salvati non vengono estrapolati.

## Risultati

`results/csv/` contiene transitori e profili finali; `results/immagini/` contiene
le figure. I percorsi sono relativi a `main.py`, indipendentemente dalla cartella
usata per avviare Python. Una nuova esecuzione aggiorna i casi eseguiti; gli
output di eventuali altri casi restano presenti.

## Fisica conservata

Secondario 1D a volumi finiti upwind, con portata e pressione imposte e massa
di riferimento costante nelle celle. Riscaldatore equivalente nella mandata;
piscina 0D con massa variabile; parete della serpentina con due nodi per cella
e resistenza radiale completa.

Interno: Gnielinski 2013 con transizione 2300-4000 e limite laminare Nu=3,66.
Esterno: Churchill-Chu, ONB Bergles-Rohsenow e legge PRHR/Rohsenow
sottoraffreddata, con la stessa commutazione netta della versione precedente.
Shah descrive soltanto l'evaporazione dalla superficie libera: l'incremento del
boiling non viene trasformato in perdita di massa.

Non sono ancora modellati stratificazione, trasporto delle bolle, circolazione
naturale del circuito, CHX reale, bifase interno, boiling saturo, sfioro e reintegro.
Convezione e irraggiamento verso l'aria restano esclusi. Zuber e soltanto una
diagnostica. I parametri fisici e le equazioni non sono stati modificati in questo
riordino; le correlazioni non sono validate sulla geometria reale.

I valori attuali sono vasca alta 1 m, livello iniziale 0,30 m e pianta 2 x 4 m.
I rapporti storici possono usare geometrie diverse: non sono input aggiornati.

## Verifica del riordino

```powershell
& '.\.venv\Scripts\python.exe' .\verifica\confronta.py
```

Lo script confronta il modello corrente con `archivio/versione_precedente/`,
in processi separati, per tutte le lunghezze di config. Controlla temperature,
potenze, massa evaporata, livello, accumuli e residuo energetico.
Il rapporto aggiornato e `verifica/CONFRONTO.md`.
L'equivalenza numerica non costituisce validazione fisica o una nuova campagna
di convergenza di griglia e passo.

## Installazione su un altro PC

L'ambiente .venv e locale e non va caricato su GitHub. Dalla radice:

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
```

## GitHub

Il ramo principale `main` contiene questa organizzazione: modello semplice
alla radice e versioni precedenti in `archivio/`. Per lavorare con Git leggere
`GUIDA_GIT.md`.
