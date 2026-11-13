# Verifica degli scambi atmosferici

Verifiche delle correlazioni e transitori IAPWS/LSODA: PASSATI.

| Vento [m/s] | Scelta | L [m] | T finale [C] | Evaporata [kg] | Max residuo [J] |
|---|---|---|---|---|---|
| 0 | combinata | 8 | 79.031092 | 300.872140 | 790.683 |
| 0 | combinata | 10 | 79.032583 | 301.497913 | 781.109 |
| 0 | combinata | 12 | 79.033844 | 301.925145 | 422.618 |
| 0 | massimo | 8 | 79.031092 | 300.872140 | 790.683 |
| 0 | massimo | 10 | 79.032583 | 301.497913 | 781.109 |
| 0 | massimo | 12 | 79.033844 | 301.925145 | 422.618 |
| 1 | combinata | 8 | 70.906066 | 343.114780 | 711.101 |
| 1 | combinata | 10 | 70.908156 | 343.784021 | 426.223 |
| 1 | combinata | 12 | 70.909697 | 344.237107 | 212.614 |
| 1 | massimo | 8 | 70.909703 | 343.179814 | 273.568 |
| 1 | massimo | 10 | 70.911734 | 343.849492 | 426.27 |
| 1 | massimo | 12 | 70.913285 | 344.302552 | 122.128 |

Raffinamento: max differenza T piscina 0.000493841 C; massa evaporata 0.00205815 kg.
Soglie fissate prima della prova: 0.02 C e 0.05 kg.
Bilancio energetico: residuo < 1e-5 dell'energia di riferimento; massa < 1e-7 kg.
Quadratura indipendente delle potenze: accordo entro 0.2% (minimo 10 J).
Provati anche vento 3 m/s con entrambi i criteri e arresti a 7.1 C e inizio condensazione.

Il raffinamento riguarda tempo e tabelle; non e una nuova verifica spaziale della serpentina.
La verifica numerica non e validazione sperimentale del modello combinato.
Durata delle prove transitorie: 308.4 s.

Riproduzione: `.venv/Scripts/python.exe verifica/scambi_atmosferici.py`.

## Confronto dei criteri a pari serpentina

L = 8 m. Differenze definite come combinata meno massimo.

| Vento [m/s] | T combinata [C] | T massimo [C] | Evaporata combinata [kg] | Evaporata massimo [kg] | Delta massa [kg] |
|---|---|---|---|---|---|
| 0 | 79.031092 | 79.031092 | 300.872140 | 300.872140 | -0.000000 |
| 1 | 70.906066 | 70.909703 | 343.114780 | 343.179814 | -0.065034 |
| 3 | 53.509511 | 53.606738 | 424.906367 | 426.898865 | -1.992498 |
