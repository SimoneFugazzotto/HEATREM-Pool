# HEATREM — Verifica numerica completa, serpentine 8 e 12 m

Data: 9 novembre 2026. Ramo locale: `debug-lsoda`; base verificata: `12454af3db011eecbb22f204d303ae698b02dbdc`. Nessun commit o push eseguito; `main` non modificato.

## Esito

Sono state completate **otto corse da 28.800 s**, con acqua reale IAPWS-IF97 e LSODA: nominale, passo dimezzato, tolleranze raffinate e 80 celle per ciascuna lunghezza. Tutte terminano con `DURATA_COMPLETATA`, senza evento terminale di validità. Non è stato ripetuto il caso da 10 m già analizzato in `VERIFICA_DEBUG.md`.

Non sono emersi difetti numerici che richiedano modifiche a `solver.py` o alle correlazioni. I profili finali, i bilanci e gli osservabili integrali sono stabili alle risoluzioni provate. **Le commutazioni ONB non convergono in numero o intervallo temporale:** resta il limite della legge discontinua già discusso per 10 m. Quindi «simulazione completata» non significa «innesco fisicamente validato».

## Configurazione e riproducibilità

Configurazione originale: potenza 50 kW, portata interna 0,10 kg/s, pressione interna 80 bar assoluti, Do/Di 60,3/52,5 mm; piscina 2 × 4 m, livello iniziale 0,28 m, temperatura iniziale 20 °C; secondario inizialmente a 30 °C; parete inizialmente a 20 °C. IAPWS è tabulata ogni 0,5 °C come nel modello esistente. Il raffinamento delle tabelle termofisiche non è incluso in questa campagna. Le 12 celle di mandata e le 12 di ritorno restano invariate.

| Variante | Celle coil | max_step [s] | rtol | atol h [J/kg] | atol parete [K] |
|---|---:|---:|---:|---:|---:|
| base | 40 | 30 | 3e-5 | 0,15 | 1e-4 |
| step | 40 | 15 | 3e-5 | 0,15 | 1e-4 |
| tol | 40 | 15 | 1e-5 | 0,05 | 3e-5 |
| space | 80 | 15 | 1e-5 | 0,05 | 3e-5 |

L'ambiente è quello già disponibile: Python 3.12.11, NumPy 2.5.4, SciPy 1.18.1 e IAPWS 1.5.5. `verifica_completa.py` applica solo una cache esatta a `onset_T`, senza arrotondare le chiavi, cambiare soglia o modificare le equazioni. Non altera il codice operativo. Le corse sono state lanciate in processi distinti: le durate includono gli audit e dipendono dalla concorrenza.

Da questa cartella, con le dipendenze di `requirements.txt`:

```text
python verifica_completa.py 8 base
python verifica_completa.py 12 base
python verifica_completa.py 8 step
python verifica_completa.py 12 step
python verifica_completa.py 8 tol
python verifica_completa.py 12 tol
python verifica_completa.py 8 space
python verifica_completa.py 12 space
python diagnosi_onb.py
python controlli_stati.py
python riepilogo_verifiche.py
python genera_rapporto_numerico.py
```

Lo script non riesegue un caso con `metrics.json` già presente: per una nuova campagna spostare prima la relativa cartella di risultati. `states.npz` conserva i passi accettati; `audit_1s.npz` conserva potenze dei singoli nodi, regimi e distanza dalla soglia ogni secondo. I CSV ordinari sono esportati ogni 120 s. Questi file NPZ sono presenti localmente ma ignorati dal `.gitignore` esistente; non sono stati pubblicati.

## Risultati globali delle corse completate

Tutte le righe hanno durata 28.800 s, proprietà IAPWS e metodo LSODA. I massimi del residuo globale sono sui campioni di output, non un supremo matematico continuo.

| Caso | T piscina finale [°C] | Q piscina finale [W] | Max |R globale| [J] | Passi accettati | Tempo corsa + audit [s] |
| --- | --- | --- | --- | --- | --- |
| L8_base | 82.125789386 | 49993.424332 | 1766.116 | 1410 | 109.6 |
| L8_step | 82.125884235 | 49993.428285 | 1187.328 | 2396 | 134.7 |
| L8_tol | 82.125916026 | 49993.429611 | 675.114 | 3302 | 207.8 |
| L8_space | 82.125948123 | 49993.417955 | 1319.544 | 3913 | 369.9 |
| L12_base | 82.126519875 | 49989.287904 | 1386.611 | 1567 | 113.3 |
| L12_step | 82.126595512 | 49989.292787 | 595.715 | 2566 | 133.4 |
| L12_tol | 82.126611084 | 49989.293792 | 504.600 | 3343 | 197.5 |
| L12_space | 82.126688596 | 49989.366878 | 780.138 | 4504 | 421.8 |

Per le corse nominali, il massimo residuo è 1.766,116 J (8 m) e 1.386,611 J (12 m), rispettivamente circa 1,23e-6 e 9,63e-7 dell'energia immessa di 1,44 GJ. Il residuo mostra piccoli incrementi in corrispondenza delle transizioni ONB: è un errore finito d'integrazione, non chiusura esatta.

Il bilancio verificato è quello del modello ridotto:

\[
R(t)=\sum_i m_{ref,i}[h_i(t)-h_i(0)]+\Delta E_w+
[M_bh_b-M_{b0}h_{b0}]-Q_Ht+E_{evap}+E_{env}.
\]

La massa immagazzinata del circuito è quella di riferimento costante. Non si presenta questo bilancio come verifica di un circuito comprimibile completo o della circolazione naturale.

| Stato finale nominale | 8 m | 12 m |
|---|---:|---:|
| Livello piscina [cm] | 24,128051 | 24,108610 |
| Massa evaporata cumulata [kg] | 362,111761 | 363,305106 |
| T ingresso coil [°C] | 240,956168 | 222,020843 |
| T uscita coil [°C] | 127,866228 | 107,024018 |
| Massima Tw esterna finale [°C] | 108,210506 | 107,606619 |
| Lunghezza in ramo ONB [m] | 4,6 | 3,9 |
| Frazione in ramo ONB | 0,575 | 0,325 |
| T_ONB finale [°C] | 102,692583 | 102,692006 |

Il tubo resta coperto: la sua sommità è a 11,03 cm dal fondo. La piscina rimane sotto il limite Shah di 94,2 °C; il fluido interno resta monofase e lontano dalla saturazione a 80 bar. Gli eventi di validità sono rimasti attivi: non sono stati disabilitati per completare le corse.

## Pareti: bilancio locale e integrale

Per ogni cella sono mantenuti due nodi con capacità `Ci=Co=C_half`:

\[
C_i\dot T_{wi}=Q_{in}-Q_{cond},\quad
C_o\dot T_{wo}=Q_{cond}-Q_{out},\quad
\dot E_w=\sum_j(Q_{in,j}-Q_{out,j}).
\]

La cancellazione della conduzione è stata controllata anche numericamente tramite RHS. Questa identità algebrica non dimostra da sola che l'integratore segua le equazioni: sono stati eseguiti anche i due controlli indipendenti seguenti.

**Integrale:** valutazione delle potenze sulla soluzione continua LSODA ogni 1 s e trapezi separati per ognuno dei 2N nodi; confronto con `C*(T_finale-T_iniziale)`. La quadratura è ripetuta ogni 2 s per valutarne la sensibilità, senza confonderne il passo con `max_step` del risolutore. La tabella include il massimo errore locale e la somma dei valori assoluti, evitando di nascondere cancellazioni fra nodi.

| Caso | E parete [J] | Q accumulo finale [W] | Errore integrale totale 1 s [J] | Max errore nodo 1 s [J] | Somma |errori nodo| 1 s [J] | Errore totale 2 s [J] |
| --- | --- | --- | --- | --- | --- | --- |
| L8_base | 1894833.663 | 0.505278 | 26.722 | 6.659 | 113.742 | 39.094 |
| L8_step | 1894834.729 | 0.504959 | 8.723 | 3.919 | 88.385 | 22.380 |
| L8_tol | 1894835.087 | 0.504852 | 21.737 | 4.533 | 209.132 | 34.176 |
| L8_space | 1894099.627 | 0.505333 | 26.204 | 2.102 | 211.239 | 39.051 |
| L12_base | 2649216.377 | 1.137456 | 73.853 | 10.153 | 150.501 | 96.480 |
| L12_step | 2649218.160 | 1.136928 | 50.524 | 7.348 | 152.070 | 73.576 |
| L12_tol | 2649218.527 | 1.136820 | 31.583 | 4.958 | 291.241 | 57.355 |
| L12_space | 2647637.884 | 1.129368 | 26.777 | 3.247 | 333.643 | 43.292 |

Per i nominali, gli errori integrali totali a 1 s sono circa 0,001410% dell'energia di parete (8 m) e 0,002788% (12 m). Il massimo errore locale a 1 s, nell'intera campagna, è 10,153 J. Rapportando l'errore di ciascun nodo alla propria energia netta accumulata, il massimo è 0,02980%; nei casi `tol` è 0,01648% (8 m) e 0,01496% (12 m). I valori per tutte le corse sono in `quadrature_local_relative_percent.json`. La diminuzione del passo di quadratura riduce gli errori locali rispetto a 2 s; non elimina le difficoltà d'integrazione di una legge discontinua. Questi valori sono scarti osservati, non limiti certificati né uno studio formale dell'ordine della quadratura.

**Derivata:** derivata centrata della soluzione continua con epsilon 0,001 s; confronto con la RHS sullo stesso stato e istante. Tempi controllati: tutti gli output interni a 120 s, più campioni a partire da 60 s ogni 300 s. Sono esclusi gli estremi 0 e 28.800 s. Gli scarti delle temperature parete sono convertiti in watt tramite le capacità; quelli delle entalpie interne tramite le masse di riferimento.

| Caso | Max difetto nodo interno [W] | Max difetto nodo esterno [W] | Max difetto parete totale [W] | Max difetto cella fluido [W] |
| --- | --- | --- | --- | --- |
| L8_base | 0.116758 | 0.101722 | 0.245320 | 0.987823 |
| L8_step | 0.087296 | 0.113342 | 0.245320 | 0.987823 |
| L8_tol | 0.046093 | 0.037525 | 0.171363 | 1.217166 |
| L8_space | 0.024229 | 0.316326 | 0.317620 | 1.418653 |
| L12_base | 0.107787 | 1.304600 | 1.240938 | 0.399810 |
| L12_step | 0.115244 | 1.084381 | 1.165072 | 0.399810 |
| L12_tol | 0.066401 | 0.076039 | 0.094827 | 0.392491 |
| L12_space | 0.041362 | 0.079097 | 0.128090 | 1.539775 |

Il nominale 12 m raggiunge 1,304600 W sul nodo esterno a 25.860 s; con tolleranze raffinate il massimo nodo esterno scende a 0,076039 W. Nel caso 8 m / 80 celle compare 0,316326 W a 21.480 s: il massimo locale non è monotono con il raffinamento, come atteso vicino a uno switch discontinuo. Non è stato osservato il difetto di centinaia di watt e il falso profilo documentati per BDF a 10 m. Non si dichiara però una precisione puntuale uniforme attraverso l'ONB: in un punto di commutazione la derivata classica può non esistere.

I massimi sul fluido, fino a circa 1,54 W per cella nella campagna, appartengono al confronto derivata/interpolante a tolleranza finita; sono riportati anche quando peggiorano. Non si deduce l'accuratezza locale dal solo piccolo errore globale.

## Raffinamenti separati e quantitativi

`base→step` modifica solo il passo massimo; `step→tol` modifica le tolleranze a passo invariato; `tol→space` modifica solo le celle coil. I profili finali delle 80 celle sono interpolati linearmente ai centri delle 40 celle; non viene interpolata una temperatura in punti fuori dal dominio dei centri.

| Confronto | ΔT piscina finale [K] | ΔQ finale [W] | Max |ΔTw finale| [K] | Max |Δq lineare finale| [W/m] |
| --- | --- | --- | --- | --- |
| L8_base_to_step | 0.000094849 | 0.003953 | 0.000084578 | 0.006211 |
| L8_step_to_tol | 0.000031790 | 0.001325 | 0.000028351 | 0.002079 |
| L8_tol_to_space | 0.000032097 | -0.011655 | 0.080964145 | 88.381825 |
| L12_base_to_step | 0.000075637 | 0.004882 | 0.000071807 | 0.006124 |
| L12_step_to_tol | 0.000015572 | 0.001005 | 0.000014783 | 0.001261 |
| L12_tol_to_space | 0.000077512 | 0.073086 | 0.092496385 | 126.653330 |

I risultati finali integrali sono poco sensibili alle variazioni provate. La differenza spaziale locale di flusso (fino a 126,65 W/m) è più evidente della differenza di potenza integrale: non va nascosta. Due griglie coil non bastano per stimare un ordine di convergenza o fare Richardson; mandata e ritorno non sono stati raffinati. La conclusione è una sensibilità alla griglia della serpentina, non indipendenza rigorosa dalla discretizzazione di tutto il circuito.

## ONB: commutazioni e mancata convergenza del dettaglio

Il numero seguente somma i cambi di regime di ogni cella fra passi accettati, valutati sullo stato finale di ciascun passo. Non conta i tentativi RHS/Jacobiano rifiutati. Il campionamento a 1 s serve come confronto e può perdere commutazioni ravvicinate. Il numero di celle cambia nella variante `space`: i totali fra griglie non hanno identico numero di superfici di commutazione.

| Caso | Cambi su passi accettati | Cambi campionati a 1 s | Min intervallo nella stessa cella [s] |
| --- | --- | --- | --- |
| L8_base | 35 | 33 | 1.908941334 |
| L8_step | 57 | 37 | 0.197340400 |
| L8_tol | 95 | 29 | 0.032362474 |
| L8_space | 189 | 63 | 0.041598373 |
| L12_base | 29 | 21 | 0.195900718 |
| L12_step | 43 | 25 | 0.124998860 |
| L12_tol | 121 | 21 | 0.000886652 |
| L12_space | 342 | 64 | 0.001458498 |

Già a 40 celle, stringere le tolleranze aumenta i cambi: 35→95 (8 m), 29→121 (12 m). Il minimo intervallo scende fino a 0,000886652 s nel caso 12 m raffinato. Queste commutazioni non sono una frequenza fisica prevista; nemmeno il conteggio sui passi accettati può escludere attraversamenti interni non risolti. Nessuna isteresi o regolarizzazione è stata aggiunta per ridurne il numero.

`diagnosi_onb.py` rivaluta i due rami senza modificarli: nei campioni esaminati il salto relativo raggiunge circa 0,336%; vicino a fine corsa è circa 22,19 W/m², cioè 0,0866%. La sottrazione interna alla quadratura è allora negativa. L'origine matematica e le implicazioni fisiche sono analizzate in `INDAGINE_SCIENTIFICA_ONB.md`.

## Profili, stati e anomalie

![Profili e bilanci 8/12 m](verification_results/verifica_8_12.png)

Nei profili finali di tutte le otto corse, Tw esterna diminuisce lungo x: nessun incremento fra centri consecutivi e nessuna inversione isolata analoga al minimo spurio del vecchio caso BDF. La pendenza cambia vicino al passaggio di regime; questo non è stato nascosto mediante smoothing. Sono stati ispezionati anche i transitori di piscina e residuo globale e verificata la finitezza di tutti gli stati accettati.

`controlli_stati.py` campiona ogni decimo passo accettato e verifica l'ordine termico, il segno del flusso, Rayleigh, rapporto al CHF-proxy e le identità istantanee. Il rapporto Zuber resta soltanto una diagnostica orientativa, non una certificazione del margine al CHF nella geometria reale.

| Caso | Max |identità globale RHS| [W] | Max |identità parete RHS| [W] | Min Twi−Two [K] | Min Two−Tpool [K] | Max CHF-proxy |
| --- | --- | --- | --- | --- | --- |
| L8_base | 4.366e-11 | 9.095e-13 | 0.000000 | 0.000000 | 0.061483 |
| L8_step | 2.910e-11 | 9.095e-13 | 0.000000 | 0.000000 | 0.061488 |
| L8_tol | 2.910e-11 | 9.095e-13 | 0.000000 | 0.000000 | 0.061489 |
| L8_space | 6.548e-11 | 9.095e-13 | 0.000000 | 0.000000 | 0.062656 |
| L12_base | 3.638e-11 | 1.364e-12 | 0.000000 | 0.000000 | 0.050659 |
| L12_step | 4.366e-11 | 1.364e-12 | 0.000000 | 0.000000 | 0.050662 |
| L12_tol | 3.638e-11 | 1.364e-12 | 0.000000 | 0.000000 | 0.050663 |
| L12_space | 4.366e-11 | 9.095e-13 | 0.000000 | 0.000000 | 0.052174 |

I minimi nulli includono lo stato iniziale, con parete e piscina isoterme; a quel punto Ra=0 e il flag di campo Churchill–Chu può comparire. Non è un'anomalia locale di flusso, che è nullo per ΔT=0. I flag completi di ciascuna corsa sono conservati in `metrics.json`; restano i limiti dichiarati su cilindro isolato, superficie non caratterizzata, portata imposta, piscina 0D e assenza di trasporto di bolle.

## Verifiche software e consegna

- **47 test passati** in 28,39 s: suite esistente esclusa intenzionalmente la regressione reale da 10 m (`--ignore=tests/test_onb_regression.py`), per non ripetere la verifica già documentata.
- Compilazione Python dei nuovi strumenti di audit completata.
- Otto metriche finali presenti, con durata ed evento verificati prima di generare questo rapporto.
- Figura generata dai dati e ispezionata visivamente.
- Codice operativo e fisica invariati; aggiunti solo strumenti diagnostici, risultati e documenti.

File di dettaglio: `verification_results/L{8,12}_{base,step,tol,space}/metrics.json`, CSV transitorio e profilo, `derivative_defects.csv`; `comparisons.json`, `state_checks.json`, `onb_law.json` e figura riepilogativa. Gli stati NPZ e gli audit ogni secondo sono conservati localmente e rendono disponibili controlli più approfonditi senza confonderli con file pubblicati sul remoto.

**Non verificato:** validazione sperimentale, incertezza delle correlazioni, trasporto di vapore, stratificazione, sensibilità alla tabella IAPWS, griglia dell'intero circuito, tolleranze più severe di quelle indicate, unicità o convergenza della legge discontinua in senso matematico. Non sono state eseguite formulazioni fisiche alternative. Non è necessaria una correzione puramente numerica aggiuntiva sulla base dei risultati presenti; il prossimo passo naturale è la decisione scientifica sul modello ONB, dopo esame del rapporto bibliografico.
