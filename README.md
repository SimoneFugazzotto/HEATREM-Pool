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
- `piscina.py`: strati verticali, geometria mobile e mescolamento conservativo.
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
3. `sorgenti`: potenze condivise dai due modelli. Il riferimento uniforme usa
   `bilanci` e LSODA; gli strati usano bilanci impliciti di massa ed entalpia.
4. Eventi: arresto ai limiti di temperatura, validita di Shah, bordo o immersione.
5. Integrazione: preparo lo stato iniziale, integro e campiono gli istanti di output.
6. Risultati: ricostruisco gli scambi, controllo il bilancio energetico e preparo
   le grandezze da esportare.

Il vettore `stato` contiene prima le entalpie del circuito, poi entalpie e massa
piscina, massa evaporata ed energie uscenti (vapore, convezione e irraggiamento)
cumulate, infine le temperature dei
due nodi di parete. Gli indici e le selezioni hanno nomi espliciti nel codice.
`solver_trial=True` riguarda soltanto valutazioni numeriche provvisorie per
localizzare gli arresti; i risultati salvati non vengono estrapolati.

## Risultati

`results/scambi_atmosferici/<criterio>_vento<velocita>ms/csv/` contiene transitori
e profili finali del riferimento uniforme. Per il modello stratificato il percorso
e `results/stratificazione/strati<N>_passo<dt>s/<criterio>_vento<velocita>ms/`.
La sottocartella `immagini/` contiene le figure. I CSV aggiuntivi `strati_L...`
e `profilo_finale_piscina_L...` riportano temperature, masse e quote degli strati.
I percorsi sono relativi a `main.py`, indipendentemente dalla cartella
usata per avviare Python. Una nuova esecuzione aggiorna i casi eseguiti; gli
output di eventuali altri casi restano presenti.

## Fisica conservata

Secondario 1D a volumi finiti upwind, con portata e pressione imposte e massa
di riferimento costante nelle celle. Riscaldatore equivalente nella mandata;
piscina con massa variabile; parete della serpentina con due nodi per cella
e resistenza radiale completa.

Interno: Gnielinski 2013 con transizione 2300-4000 e limite laminare Nu=3,66.
Esterno: Churchill-Chu, ONB Bergles-Rohsenow e legge PRHR/Rohsenow
sottoraffreddata, con la stessa commutazione netta della versione precedente.
Shah descrive soltanto l'evaporazione dalla superficie libera: l'incremento del
boiling non viene trasformato in perdita di massa.

Non sono ancora modellati trasporto delle bolle, circolazione
naturale del circuito, CHX reale, bifase interno, boiling saturo, sfioro e reintegro.
Zuber e soltanto una diagnostica. Sono ora inclusi convezione sensibile con
criterio selezionabile `combinata`/`massimo`, correzione termica di Ackermann
e irraggiamento verso un ambiente radiativo assegnato. La correlazione di Shah
resta invariata. Formule, campi, ipotesi e fonti in `SCAMBI_ATMOSFERICI.md`.
Struttura della serpentina e confronto delle lunghezze restano quelli precedenti.

## Stratificazione verticale

Il valore predefinito `modello_piscina = 'stratificata'` in `config.py` usa
quattro strati sotto i tubi, una fascia contenente l'intera circonferenza e
un solo strato sopra: sei volumi in totale. Nel riscaldamento le due regioni
superiori vengono mescolate, ma la fascia dei tubi resta separata per conservare
lo scambio conduttivo con il fondo. `modello_piscina = 'uniforme'` conserva il riferimento 0D.
Il passo implicito e regolato da `passo_stratificazione_s`, entro `max_passo_s`.
I numeri di strati sotto e sopra sono modificabili separatamente.

Conduzione molecolare e mescolamento delle inversioni seguono il procedimento
multinodo di Cadafalch et al. (2015); il passo viene risolto di nuovo con i nodi
invertiti a temperatura comune. Le perdite atmosferiche usano la superficie,
lo scambio con i tubi la loro fascia. `T_piscina_C` e la media entalpica.
Non e risolta una portata di ricircolo naturale. Metodo, bilanci, estensioni
rispetto ai paper e limiti fisici sono in [STRATIFICAZIONE.md](STRATIFICAZIONE.md).

```powershell
& '.\.venv\Scripts\python.exe' .\verifica\stratificazione.py --rapida
& '.\.venv\Scripts\python.exe' .\verifica\stratificazione.py
```

Esiti in `verifica/STRATIFICAZIONE_ESITO.md`. Queste prove verificano il codice;
non costituiscono validazione sperimentale della piscina.
Il confronto fra i sei volumi attuali e i venti della prima campagna e in
`verifica/RIDUZIONE_STRATI_ESITO.md`; si ripete con
`python verifica/riduzione_strati.py`, usando i risultati originali a venti strati.

I valori attuali sono vasca alta 1 m, livello iniziale 0,30 m e pianta 2 x 4 m.
I rapporti storici possono usare geometrie diverse: non sono input aggiornati.

## Verifica degli scambi atmosferici

```powershell
& '.\.venv\Scripts\python.exe' .\verifica\scambi_atmosferici.py
```

Esito aggiornato in `verifica/SCAMBI_ATMOSFERICI_ESITO.md`; dati e input in
`results/verifica_scambi_atmosferici/`. Include test delle correlazioni,
bilanci, confronto dei criteri con e senza vento e raffinamento temporale/tabelle.

Gli script `verifica/prima_dopo.py` e `verifica/confronto_livello.py` confrontano
i transitori gia salvati prima e dopo gli scambi atmosferici. Richiedono i dati
locali in `results/confronto/` e `results/scambi_atmosferici/`; non eseguono nuove
simulazioni. Grafici e tabelle sono in `results/prima_dopo_scambi/`.

## Verifica storica del riordino

Questo confronto precede l'aggiunta degli scambi atmosferici: il suo rapporto
e storico. L'equivalenza non e piu attesa con le nuove equazioni attive.
L'avvio di `verifica/confronta.py` indirizza alla verifica corrente.
Lo script confrontava il modello con `archivio/versione_precedente/`,
in processi separati, per tutte le lunghezze di config. Controlla temperature,
potenze, massa evaporata, livello, accumuli e residuo energetico.
Il rapporto conservato e `verifica/CONFRONTO.md`.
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
