# Lavorare con Git su HEATREM

Questa e la nuova copia di lavoro. Le altre cartelle e gli ZIP in Script restano intatti come archivio pre-Git.

## Rami iniziali

- main: snapshot del codice di HEATREM_Boiling, versione 1.2. Versione di riferimento iniziale, non una dichiarazione di validazione fisica.
- debug-lsoda: snapshot del codice di HEATREM Boiling debug, con correzione del solutore, strumenti e test aggiuntivi. Ramo aperto, non incorporato in main.
- Tag boiling-v1.2-iniziale: riferimento permanente allo snapshot iniziale di Boiling.

La cronologia Git comincia dall'importazione attuale; non ricostruisce retroattivamente le versioni 0D, 1D e transitorie presenti nelle altre cartelle.

## Uso

Aprire questa cartella nell'editor e lavorare qui. Il ramo attivo iniziale e debug-lsoda.

- git status: mostra il ramo attivo e le modifiche non registrate.
- git diff: mostra le modifiche al codice.
- git add <file>: seleziona i file da registrare.
- git commit -m "Descrizione della modifica": registra le modifiche selezionate in locale.
- git push: carica i commit del ramo corrente su GitHub.
- git switch main / git switch debug-lsoda: cambia versione nella stessa cartella; prima registrare o mettere da parte le modifiche in corso.

Installazione e simulazioni sono descritte in README.md; sul ramo debug leggere anche README_DEBUG.md e VERIFICA_DEBUG.md.

## Risultati e ambiente

Ambiente Python, cache, risultati generati, tracce, log e ZIP sono esclusi da Git. Gli output originali restano nelle cartelle di provenienza. Ogni simulazione lanciata qui genera i propri risultati locali.

Per risultati di ricerca da conservare annotare commit, configurazione e versioni esatte delle dipendenze. I requirements attuali indicano versioni minime e non bloccano un ambiente identico nel tempo.

Il repository resta su OneDrive per scelta attuale. I commit sono espliciti: salvare un file non crea un commit e OneDrive non esegue git push.
