# Verifica della stratificazione

Configurazione base dei dati salvati: 20 strati, passo massimo 30 s.

Verifiche del codice; non validazione sperimentale della piscina.

| Caso | Ore | Ts [C] | T media [C] | Fondo [C] | Evaporata [kg] | Durata calcolo [s] | Max residuo [J] |
|---|---:|---:|---:|---:|---:|---:|---:|
| strati_L8 | 8.0000 | 78.32764 | 75.45447 | 60.46245 | 312.42520 | 287.1 | 4.36604e-06 |
| strati_L10 | 8.0000 | 78.32963 | 75.45375 | 60.50207 | 313.03112 | 281.7 | 4.55976e-06 |
| strati_L12 | 8.0000 | 78.33110 | 75.45077 | 60.52899 | 313.44511 | 226.8 | 3.51667e-06 |
| tempo_meta_L8 | 8.0000 | 78.32919 | 75.45719 | 60.47107 | 312.42280 | 290.1 | 1.45584e-05 |
| uniforme_L8 | 8.0000 | 79.03109 | 79.03109 | 79.03109 | 300.87214 | 24.6 | 790.683 |
| vento_L8 | 8.0000 | 53.14303 | 51.56976 | 44.00736 | 431.05270 | 149.9 | 2.17035e-05 |
| spazio_grosso_L8 | 8.0000 | 78.32295 | 75.33635 | 60.38837 | 312.82117 | 242.7 | 5.03659e-06 |
| spazio_fine_L8 | 8.0000 | 78.32895 | 75.48304 | 60.47811 | 312.32967 | 387.6 | 2.29478e-06 |
| tempo_quarto_L8 | 8.0000 | 78.32996 | 75.45854 | 60.47537 | 312.42160 | 489.7 | 1.75238e-05 |

Tempi misurati su questo PC durante la campagna; possono includere esecuzioni concorrenti.
Massimo residuo di massa: 2.50111e-11 kg.

## Raffinamenti rispetto al caso base

| Caso | Max delta Ts [C] | Max delta T media [C] | Max delta evaporata [kg] | Max delta H [m] |
|---|---:|---:|---:|---:|
| tempo_meta_L8 | 0.0211286 | 0.0176213 | 0.0407428 | 7.31538e-06 |
| tempo_quarto_L8 | 0.0329611 | 0.0274978 | 0.0611152 | 1.09731e-05 |
| spazio_grosso_L8 | 0.0599254 | 0.118213 | 0.402232 | 6.84355e-05 |
| spazio_fine_L8 | 0.0152142 | 0.0286382 | 0.0975636 | 1.66087e-05 |

I delta sono massimi sull'intero transitorio, non solo allo stato finale.
Soglie: raffinamento temporale <0.05 C e <0.1 kg; spaziale fine <0.2 C e <0.25 kg.
Il raffinamento spaziale modifica gli strati sotto e sopra i tubi; la fascia dei tubi resta intera.
Il raffinamento numerico non misura l'incertezza dovuta a pennacchi, penetrazione convettiva e bolle.

## Prove strutturali

- Soluzione indipendente di bilanci lineari con vincoli: limite Lambda infinito del mixing.
- Entalpia conservata con cp variabile; rilascio dei gruppi durante il raffreddamento.
- Conduzione stabile senza mixing; evaporazione con massa e livello variabili.
- Chiusura geometrica IAPWS, cancellazione dei flussi interni, Jacobiano indipendente.
- Arresto fra output e scopertura: stato finale dal lato valido del limite.

Riproduzione: `python verifica/stratificazione.py`; solo prove rapide: aggiungere `--rapida`.
Coerenza con i paper e limiti: [STRATIFICAZIONE.md](../archivio/documenti_sviluppo/design/STRATIFICAZIONE.md).

Fra 15 e 7.5 s: max delta Ts 0.0118326 C, evaporata 0.0203724 kg.
Confrontare la riduzione degli errori con il primo ordine temporale previsto.

## Riferimento precedente

Con piscina uniforme, confronto diretto con il solver precedente su 8 ore: max delta T piscina 1.26334e-11 C, max delta massa evaporata 4.87432e-11 kg.
Le verifiche degli scambi atmosferici restano separate e usano il modello uniforme.

Confronto della riduzione a sei volumi: [RIDUZIONE_STRATI_ESITO.md](../archivio/documenti_sviluppo/verifica/RIDUZIONE_STRATI_ESITO.md).
