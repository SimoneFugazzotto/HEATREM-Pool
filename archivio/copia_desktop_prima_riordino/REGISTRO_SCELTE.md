# HEATREM v1.2 — registro delle scelte e delle assunzioni

| Elemento | Provenienza | Stato | Conseguenze |
|---|---|---|---|
| Serpentine L = 8/10/12 m | Incontro Bonifetto, variabili di confronto | APPROVATO per studio | Non sono lunghezze definitive d'impianto |
| Piscina 2x4x0,30 m | Incontro Bonifetto | DATO DI PROGETTO PRELIMINARE | Verifica strutturale e franco necessari |
| Livello iniziale 0,28 m | Scelta precedente del programma, non quota confermata | IPOTESI MODIFICABILE | Il 0D precedente partiva anche da 0,30 m |
| Lunghezze nominali tratti secondario H1+H2+S1+S2+S3=15 m | Datasheet, Tab. 2 | PRELIMINARE | Non definisce completamente ogni curva e l'intero sviluppo |
| Ripartizione mandata 8,5 m / ritorno 6,5 m | Semplificazione precedente | IPOTESI NON CONFERMATA | Influenza ritardo/volume del transitorio |
| Riscaldatore equivalente 1 m con Q=50 kW | Semplificazione approvata | MODELLO EQUIVALENTE | Non simula primario/CHX vero |
| Portata 0,10 kg/s imposta | Semplificazione approvata | MODELLO EQUIVALENTE | Nessuna verifica della circolazione naturale |
| Pressione secondario 80 bar assoluti | Interpretazione precedente di nominale 80 bar | DA CONFERMARE UNITÀ (assoluta/manometrica) | IAPWS Tsat interno e densità variano |
| Tubi 2 pollici SCH40 | Articolo Testoni/Bonifetto | GEOMETRIA DI RIFERIMENTO | Il datasheet dà nominale interno indicativo 45 mm |
| Conducibilità parete 16 W/(m K) | Ipotesi inox del programma | DA CONFERMARE | Influenza Tw e q |
| Massa di riferimento fissa nel circuito | Riduzione del modello approvata provvisoriamente | NON TERMODINAMICAMENTE COMPLETO | Non risolve continuità/EOS/pressione dinamica |
| Inerzia termica pareti serpentina con due nodi superficiali | Scelta successiva approvata dall’utente | IMPLEMENTATA v1.2 | Elimina bilancio algebrico ONB, aggiunge accumulo metallico e potenziali scale rapide |
| Inerzia pareti tubi esterni e CHX | Non richiesta in questa modifica | ESCLUSA | Accumulo esterno da valutare in futuro |
| Densità acciaio 7850 kg/m³ e cp 500 J/(kg K) | Ipotesi materiali | DA VERIFICARE | Capacità termica e inerzia della serpentina |
| Temperatura iniziale parete uguale a T piscina (default) | Ipotesi iniziale dichiarata, configurabile | DA VERIFICARE | Influenza primi minuti della simulazione |
| Interno laminare Nu=3,66 | Limite classico sviluppato/Tw costante | ASSUNZIONE DI CORRELAZIONE | Ingresso e wall BC variabile non descritti |
| Interno transizione Gnielinski 2013 | Letteratura approvata | IMPLEMENTATO | Limiti da validare per curve/misto |
| Attrito in transizione | Nessun modello approvato | NON MODELLATO | Nessun smoothstep; portata prescritta |
| Convezione esterna Churchill–Chu | Letteratura e decisioni precedenti | IMPLEMENTATO | Cilindro isolato, ignora bottom/wake/passate |
| ONB Bergles–Rohsenow | Lavoro PRHR 2022 | IMPLEMENTATO COME STIMA | Siti di nucleazione reali sconosciuti |
| Csf = 0,013 | Liu et al. PRHR, trasferito come riferimento | DA VERIFICARE SU SUPERFICIE REALE | Forte influenza sul boiling |
| Raccordo smoothstep 1K | Scelta precedente autonoma | ELIMINATO | La parete dinamica consente Q_in e Q_out distinti, switch ONB resta netto e può causare chattering |
| Subcooled PRHR Eq. 5 | Modello pubblicato approvato | IMPLEMENTATO | Non validato specificamente per HEATREM |
| Saturated pool boiling | Escluso da esplicita richiesta utente | NON IMPLEMENTATO | Soltanto evento di avvicinamento a Tsat |
| CHF Zuber | Correlazione su piscina satura idealizzata | SOLO DIAGNOSTICA | Nessun arresto automatico; non sicurezza |
| Proprietà out-of-domain | Nessun extrapolato fisico | CONTROLLI RIGOROSI | Stop esplicito anziché clipping nei risultati |
| Stadi BDF temporanei | Necessità di localizzare eventi | SOLO NUMERICO, DICHIARATO | Clip numerica di prova, non stati accettati |
| Piscina 0D e Shah 2023 | Semplificazione precedente | APPROVATO COME FASE PRELIMINARE | Stratificazione/agitazione/fuga bolle non modellate |
| Perdita di massa da bolle | Mancano modelli di trasporto/condensazione | NON MODELLATA | Non inferire evaporazione netta da q_nb/hfg |
| Accoppiamento primario e CHX reale | Ancora fuori ambito | NON MODELLATO | Q=50 kW è imposto all'equivalente, non realmente dimostrato |

**Regola di lavoro:** qualsiasi nuova chiusura empirica, raccordo, limite fisico o parametrazione che modifichi i risultati deve essere discussa e approvata prima di essere introdotta.
