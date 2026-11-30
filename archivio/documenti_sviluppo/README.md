# Documenti di sviluppo (archivio)

Documenti spostati da `docs/` e `verifica/` il 30 novembre 2026. Raccontano come
si è arrivati al modello; non descrivono il codice attuale. La descrizione
corrente è il [manuale tecnico](../../docs/README.md).

## `design/` — note di progetto (italiano, 11–13 novembre 2026)

| File | Contenuto |
|---|---|
| [SCAMBI_ATMOSFERICI.md](design/SCAMBI_ATMOSFERICI.md) | Evaporazione, convezione e irraggiamento con piscina ancora uniforme. Sostituita dal capitolo 6 del manuale. |
| [STRATIFICAZIONE.md](design/STRATIFICAZIONE.md) | Modello a strati implementato e corrispondenza con Cadafalch et al. (2015). Sostituita dal capitolo 5. |
| [STRATIFICAZIONE_PROPOSTA.md](design/STRATIFICAZIONE_PROPOSTA.md) | Indagine bibliografica e alternative studiate prima della scelta. |
| [STRATIFICAZIONE_RETE_IDRAULICA.md](design/STRATIFICAZIONE_RETE_IDRAULICA.md) | Proposta di rete idraulica con quantità di moto (EnergyPlus, ATHLET, RELAP). Non implementata. |
| [STRATIFICAZIONE_MODELLO_SCELTO.md](design/STRATIFICAZIONE_MODELLO_SCELTO.md) | Analisi orientata alla CFD (turbolenza, manuali ATHLET) con raccomandazione 3D. Utile come punto di partenza per il confronto CFD (OQ-07). |

## `revisione/` — revisione del primo manuale

[ACROBAT_2026-11-16.md](revisione/ACROBAT_2026-11-16.md): elenco delle 111
annotazioni sul primo manuale PDF e della loro gestione. I punti ancora aperti
sono riportati in [OPEN_QUESTIONS.md](../../docs/OPEN_QUESTIONS.md), che usa gli
stessi numeri di annotazione.

## `traduzione/` — passaggio da italiano a inglese (16–17 novembre 2026)

| File | Contenuto |
|---|---|
| [ENGLISH_TRANSLATION.md](traduzione/ENGLISH_TRANSLATION.md) | Rapporto della traduzione e della verifica di equivalenza bit per bit sui sei casi di 8 h |
| [CODE_NAMING.md](traduzione/CODE_NAMING.md) | Tabella dei nomi italiani e inglesi di parametri e risultati |
| `english_names.json` | La stessa corrispondenza in formato leggibile da programma; usata ancora da `verifica/legacy_data.py` per leggere i risultati archiviati con nomi italiani |
| `english_equivalence.py` | Script della verifica di equivalenza con la revisione `1a85273`. In questa posizione non è eseguibile; per rieseguirlo usare il commit `26b1529`, dove si trova in `verifica/` |

I link interni di questi documenti si riferiscono alla loro posizione originale
in `docs/` e possono non funzionare dall'archivio.
