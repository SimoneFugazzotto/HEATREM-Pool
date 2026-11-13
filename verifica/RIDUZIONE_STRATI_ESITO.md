# Riduzione della discretizzazione verticale

13 novembre 2026. Sei volumi: quattro sotto i tubi, uno nella loro fascia, uno sopra.
Confronto con venti volumi, a parita di tutti gli altri input e sorgenti.
I delta sono massimi su otto ore; non soltanto differenze finali.

| L [m] | Max delta Ts [C] | Max delta T fondo [C] | Max delta evaporata [kg] | Max delta livello [cm] | Durata [s] |
|---:|---:|---:|---:|---:|---:|
| 8 | 3.2685e-13 | 9.9476e-14 | 9.66338e-13 | 6.03961e-14 | 221.8 |
| 10 | 5.11591e-13 | 1.63425e-13 | 1.76215e-12 | 5.32907e-14 | 221.9 |
| 12 | 4.40536e-13 | 1.13687e-13 | 1.98952e-12 | 1.35003e-13 | 287.9 |

Soglie: temperature <0.002 C, evaporata <0.005 kg, livello <0.001 cm.
Massa: residuo <1e-5 kg; energia: residuo <1 J.
La fascia dei tubi resta separata: la resistenza conduttiva verso il fondo non cambia.
La riduzione e verificata per questo riscaldamento; un solo strato superiore non risolve gradienti stabili sopra i tubi.
La campagna precedente confrontava quattro strati inferiori con otto: max delta evaporata 0.098 kg.

Riproduzione: `python verifica/riduzione_strati.py`.
Dati e input: `results/riduzione_strati/`; grafici nel percorso standard a sei strati.
