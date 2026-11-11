# HEATREM semplice

La stessa fisica del caso attuale di HEATREM, organizzata in quattro file:

- `config.py`: parametri dell'esperimento e dell'integrazione.
- `correlations.py`: proprieta IAPWS, tabelle e correlazioni di scambio.
- `solver.py`: geometria, scambi, bilanci, eventi e integrazione LSODA.
- `main.py`: avvio, esportazione CSV e grafici.

Modifica `config.py`, poi scegli uno di questi avvii:

- Doppio clic su `avvia_windows.bat`.
- In VS Code apri `HEATREM_semplice.code-workspace`, poi premi F5 e scegli
  `Avvia HEATREM`. La configurazione usa esplicitamente il Python dedicato.
- Dal terminale PowerShell, nella cartella `HEATREM_semplice`:

```powershell
& '.\.venv\Scripts\python.exe' .\main.py
```

Su questo computer e presente un ambiente indipendente in `.venv`, con Python
3.12.11 e le librerie installate. Non dipende da `HEATREM_debug_work` e non usa
il Python 3.14 predefinito. Il solo comando `python main.py` in un terminale
gia aperto puo invece continuare a usare il Python globale: usa uno degli avvii
indicati sopra oppure apri un nuovo terminale nell'editor dopo aver selezionato
l'ambiente `.venv`.

L'ambiente e locale e non va copiato su GitHub. Per preparare il progetto su
un altro computer con Python installato:

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
```

### Pulsante Esegui di VS Code

La combinazione delle estensioni Python installate puo quotare due volte i
percorsi con spazi: il terminale mostra allora un argomento come `'"C:/.../main.py"'`
e Python cerca un nome file che contiene letteralmente le virgolette.
Per questo progetto e disattivata l'integrazione sperimentale Python Environments
(`python.useEnvironmentsExtension: false`); resta attiva l'estensione Python
standard, con la stessa `.venv`. Dopo aver aperto il workspace, esegui una volta
`Developer: Reload Window` dalla tavolozza comandi per applicare il cambio.
Apri e avvia `main.py`: gli altri tre file contengono parametri e funzioni e
non eseguono la simulazione da soli.

Gli output finiscono in `results/csv/` e `results/immagini/`, accanto allo script,
indipendentemente dalla cartella da cui lo avvii. Una nuova esecuzione aggiorna
i file dei casi eseguiti; i file relativi ad altri casi precedenti restano presenti.

## Modello conservato

Secondario 1D a volumi finiti upwind, pressione e portata imposte, inventario
di riferimento costante. Riscaldatore equivalente distribuito nella mandata.
Piscina 0D con bilanci di massa ed entalpia. Parete della serpentina con due
nodi termici per cella e resistenza conduttiva radiale completa.

Interno: Gnielinski 2013 con transizione 2300..4000 e Nu laminare 3,66.
Esterno: Churchill-Chu; ONB Bergles-Rohsenow; dopo l'innesco, legge PRHR
sottoraffreddata basata su Rohsenow, con passaggio netto come nell'originale.
Shah descrive soltanto l'evaporazione dalla superficie libera. La potenza
incrementale del boiling non viene convertita in massa evaporata.

Il bilancio controllato e:

    Delta E circuito + Delta E parete + Delta E piscina
        - E riscaldatore + E vapore uscente = residuo

L'interpolazione IAPWS, LSODA, celle, tolleranze e condizioni iniziali sono
conservati. E stato eliminato lo stato ausiliario, identicamente nullo, per
l'energia verso l'aria; non contribuisce alle equazioni del caso scelto.

## Semplificazioni del codice

Non ci sono classi di simulatore, configurazione o risultato, modelli alternativi
selezionabili, switch per attivare la fisica o disattivare gli arresti.
Rimangono due piccole strutture dati in correlations: tabella IAPWS e stato
di saturazione, usate solo per tenere insieme proprieta con nomi leggibili.
Convezione e irraggiamento verso l'aria restano esclusi, come nel config attuale.
La parete parte alla temperatura della piscina, come con il precedente default.

Gli arresti sono sempre attivi: limite Shah, prossimita alla saturazione interna
e della piscina, superamento bordo e scopertura tubo. Il segno X sui grafici
indica un arresto anticipato; il motivo e riportato nei CSV e in console.
I valori provvisori dell'integratore possono essere limitati per localizzare
gli eventi; i risultati salvati non vengono estrapolati fuori dalle tabelle.

## Limiti fisici

Non sono modellati circolazione naturale, CHX reale, bifase interno, boiling
saturo, stratificazione piscina, trasporto delle bolle, sfioro e reintegro.
Le correlazioni non sono validate sulla geometria reale della serpentina.
Zuber e solo una diagnostica indicativa. Il passaggio ONB discontinuo mantiene
il limite numerico noto della versione precedente: il confronto tra versioni
verifica la riscrittura, non costituisce validazione fisica del modello.

I valori attuali sono vasca alta 1 m e livello iniziale 0,30 m, copiati dal
config presente al momento della riscrittura. I vecchi rapporti con vasca
0,30 m e livello 0,28 m si riferiscono a input diversi.

Il confronto riproducibile con l'originale e in `verifica/confronta.py`;
il rapporto e in `verifica/CONFRONTO.md`. In locale l'originale resta nella cartella
affiancata `../HEATREM`; nel repository GitHub e alla radice, mentre questa
versione e nella sottocartella `HEATREM_semplice`. Lo script di confronto
riconosce entrambe le disposizioni.

L'avviso Rayleigh esclude soltanto t=0 se parete e piscina hanno la stessa
temperatura iniziale; i controlli sugli istanti successivi rimangono attivi.
