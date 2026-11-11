# Lavorare con Git su HEATREM

Il ramo principale `main` contiene il modello semplice nella radice del
repository. Le versioni precedenti sono conservate in `archivio/`.
I rami storici `debug-lsoda` e `heatrem-semplice` restano disponibili.

## Posizione di lavoro

Usare questa cartella:
`C:\Users\simon\OneDrive\Desktop\Università\Borsa di Ricerca\Script\HEATREM`.

Aprire la cartella in VS Code oppure il suo `HEATREM.code-workspace`.
Il remoto `origin` e `https://github.com/SimoneFugazzotto/HEATREM.git`.
La copia in Documenti resta un riferimento del trasferimento.

## Uso quotidiano

- `git status`: mostra ramo e modifiche locali.
- `git diff`: mostra le modifiche non ancora registrate.
- `git pull --ff-only`: aggiorna il ramo corrente senza merge automatici.
- Commit e push restano azioni esplicite, da eseguire su richiesta dell'utente.

Il riordino conserva la cronologia del ramo `heatrem-semplice`, che include gli
aggiornamenti di `debug-lsoda` e il riferimento iniziale di `main`.
La vecchia versione operativa e in `archivio/versione_precedente/`;
`archivio/copia_desktop_prima_riordino/` conserva anche il precedente contenuto
locale del Desktop. Leggere `archivio/LEGGIMI.md` per distinguere le copie.

Ambiente Python, risultati generati, cache e log sono esclusi dal caricamento.
Avvio e verifiche del modello sono descritti nel README.
