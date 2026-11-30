# Versioni conservate

- `versione_precedente/`: contenuto della vecchia cartella principale HEATREM,
  prima del riordino dell'11 novembre 2026. Comprende modello a classi, test,
  documentazione e verifiche storiche. I sorgenti sono conservati senza modifiche.
- `semplice_prima_riordino/`: sorgenti della versione semplice prima dei nuovi
  commenti e nomi espliciti. Ambiente e risultati operativi sono stati trasferiti
  nella cartella principale, senza duplicarli qui.
- `impronte_precedente.json`: impronte SHA-256 dei file della vecchia radice,
  per verificarne la conservazione.

Il modello da usare e modificare ora e nella radice di HEATREM. Gli input e i
rapporti di queste cartelle sono storici: leggere le date e le configurazioni.
Lo script `documenti_sviluppo/verifica/compare_legacy.py` (archiviato, non più eseguibile da quella posizione) eseguiva in processi separati il
modello principale e quello in `versione_precedente/`.

Il vecchio script di confronto dentro `semplice_prima_riordino/verifica/` e una
copia storica, non il punto di avvio corrente. Le vecchie istruzioni di avvio
vanno interpretate nel loro contesto originale.

## Copia gia presente sul Desktop

`copia_desktop_prima_riordino/` conserva tutti i file del repository Desktop
prima del trasferimento, identici al commit 12454af. La cartella .git originale
e rimasta al suo posto: non e stata sostituita da quella della copia Documenti.

## Documenti di sviluppo

`documenti_sviluppo/` raccoglie le note di progetto in italiano, la revisione
del primo manuale e la documentazione della traduzione in inglese, spostate da
`docs/` il 30 novembre 2026. Indice: [documenti_sviluppo/README.md](documenti_sviluppo/README.md).
