# HEATREM — indagine e proposta per la stratificazione

> Documento storico. Il modello Python veloce ora implementato e descritto
> in [STRATIFICAZIONE.md](STRATIFICAZIONE.md). Le revisioni qui sotto
> conservano le alternative studiate prima della scelta finale.

> Aggiornamento del 12 novembre 2026: per la proposta corrente con trasporto advettivo e quantita di moto vedere [STRATIFICAZIONE_RETE_IDRAULICA.md](STRATIFICAZIONE_RETE_IDRAULICA.md). Questo documento conserva lo studio iniziale del modello a strati con aggiustamento convettivo.

12 novembre 2026. Proposta scientifica e numerica: il modello operativo non e stato modificato.

## Scelta consigliata

Per il prossimo incremento Python consiglio una piscina **1D verticale a volumi
finiti, con entalpia e massa conservate, conduzione molecolare e aggiustamento
convettivo delle inversioni di densita**. Il modello 0D attuale resta il riferimento.
La serpentina mantiene la sua discretizzazione 1D lungo il tubo e i due nodi
termici di parete. La temperatura superficiale e quella dello strato superiore.

Questa e una scelta di modello ridotto per descrivere T(z,t), le temperature
locali di scambio e l'evaporazione. La raccomando per iniziare senza coefficienti
di diffusivita turbolenta o tempi di mescolamento da tarare. La capacita di
prevedere l'effetto della disposizione in pianta e del rimescolamento da bolle
rimane distinta: per questi fenomeni occorrono chiusure ulteriori o CFD.

Revisione dell'accoppiamento dopo lettura del manoscritto Cadafalch: la sezione
4.3 sostituisce la precedente ipotesi di temperature mediate sulle frazioni
circonferenziali. La scelta proposta ora e un nodo d'acqua dedicato alla fascia
dei tubi, con correlazione media sull'intera circonferenza.

La chiusura delle inversioni segue la famiglia di modelli documentata in
EnergyPlus; bilancio entalpico, evaporazione e geometria mobile sono gli
adattamenti qui proposti per HEATREM. Nessuna fonte individuata convalida
questa combinazione sulla nostra specifica vasca.

## 1. La configurazione che conta

| Grandezza | Valore attuale |
|---|---:|
| Pianta | 2 x 4 m |
| Area libera A | 8 m2 |
| Livello iniziale H0 | 0.30 m |
| Diametro esterno D | 0.0603 m |
| Luce fra fondo e tubo | 0.0500 m |
| Quota asse zc | 0.08015 m |
| Quota cielo del tubo | 0.11030 m |
| Acqua iniziale sopra il cielo | 0.18970 m |
| H0/D | 4.975 |
| Lunghezze confrontate | 8, 10, 12 m |
| Potenza del riscaldatore | 50 kW |

La serpentina resta su un unico piano orizzontale. Sono gli strati d'acqua a
essere sovrapposti, non le spire. L'altezza del bordo di 1 m non definisce
l'altezza della colonna liquida.

Il riscaldamento e localizzato in una fascia alta 6.03 cm. Il fluido riscaldato
puo risalire e alimentare una circolazione nella zona superiore; il volume sotto
la serpentina puo riscaldarsi piu lentamente. Il raffreddamento superficiale
produce invece acqua piu densa, che puo scendere e mescolare gli strati instabili.
La stratificazione emerge dalla competizione di questi processi, senza imporre
un gradiente iniziale o un numero fisso di zone calde/fredde.

### Scale fisiche calcolate con le proprieta IAPWS del progetto

Definizioni: alpha = k/(rho*cp), nu = mu/rho, t_diff = ell^2/alpha.
Per un salto illustrativo di 1 K su ell = 0.1897 m:

Ra_ell = g*beta*DeltaT*ell^3/(nu*alpha).

| T acqua | alpha [m2/s] | t_diff su 5 cm [h] | t_diff su 18.97 cm [h] | Ra per 1 K |
|---|---:|---:|---:|---:|
| 20 C | 1.432e-7 | 4.85 | 69.83 | 9.63e7 |
| 60 C | 1.583e-7 | 4.39 | 63.15 | 4.67e8 |
| 80 C | 1.636e-7 | 4.24 | 61.10 | 7.21e8 |

Sono scale dimensionali, non tempi sperimentali di completa omogeneizzazione.
Il salto di 1 K serve solo al confronto delle scale. La sola conduzione puo
essere importante sotto il tubo; sopra il tubo la convezione va rappresentata.
Ra non viene usato come interruttore globale di turbolenza. La soglia 1708 di
Rayleigh-Benard riguarda condizioni al contorno diverse da un tubo immerso.

## 2. Risultati dell'indagine bibliografica

### Fenomeno piu vicino: tubo orizzontale in una piscina

**Kim, Ryu, Euh e Song (2017), Annals of Nuclear Energy 106, 235-246**, DOI
[10.1016/j.anucene.2017.03.036](https://doi.org/10.1016/j.anucene.2017.03.036).
L'esperimento con misure PIV individua circolazione sopra il riscaldatore e
stratificazione sotto. E il riferimento sperimentale piu pertinente trovato
per orientamento della sorgente. L'abstract e gli highlights sono consultabili;
non ho acquisito il testo integrale e non attribuisco al lavoro rapporti geometrici
o correlazioni che non ho potuto leggere.

**Grazevicius, Kaliatka e Uspuras (2020), Nuclear Engineering and Technology 52,
27-36**, DOI [10.1016/j.net.2019.06.022](https://doi.org/10.1016/j.net.2019.06.022).
Lo studio CFD con confronto sperimentale riporta lo stesso assetto e trasferimento
prevalentemente conduttivo verso la regione inferiore. Include fenomeni bifase.
Uso le conclusioni dichiarate nell'abstract; non ne trasferisco una chiusura
di turbolenza o un'accuratezza numerica non verificata nel testo completo.

### Modelli ridotti usati in simulatori riconosciuti

**EnergyPlus, Engineering Reference, Water Thermal Tanks, Stratified Water
Thermal Tank**, [documentazione tecnica](https://energyplus.readthedocs.io/en/latest/guides/engineering-reference/19.3-water-thermal-tanks-includes-water-heaters.html).
La documentazione corrente descrive nodi verticali, conduzione e scambi di massa.
La sezione Inversion Mixing mescola iterativamente i nodi invertiti alla fine
dei sottopassi mediante media pesata. E una chiusura di equilibrio convettivo
rapido, non una correlazione che fornisce la velocita del pennacchio.

**Nash, Badithela e Jain (2017), Applied Energy 195, 877-889**, DOI
[10.1016/j.apenergy.2017.03.092](https://doi.org/10.1016/j.apenergy.2017.03.092),
[copia degli autori](https://engineering.purdue.edu/JainResearchLab/pdf/dynamic-modeling-sensible-thermal-energy-storage-immersed-coil-heat-exchanger.pdf).
E un precedente per serbatoio multinodo con scambiatore immerso; il modello
contiene quattro parametri tarati e viene verificato sperimentalmente sul suo
apparato. Non importo quei parametri nella piscina. Sono stati consultati abstract
e passaggi indicizzati dei metodi; il download integrale non e riuscito.

**Baeten et al. (2016), Applied Energy 172, 217-229**, DOI
[10.1016/j.apenergy.2016.03.118](https://doi.org/10.1016/j.apenergy.2016.03.118).
Il lavoro tratta soprattutto mescolamento da immissioni dirette, con parametri
ricavati da CFD e prove. La nostra sorgente e un tubo chiuso: le portate del
circuito secondario non sono portate entranti nella piscina.

**Langerova e Matuska (2023), Journal of Energy Storage 72, 108507**, DOI
[10.1016/j.est.2023.108507](https://doi.org/10.1016/j.est.2023.108507).
La revisione critica segnala la frammentarieta delle correlazioni per accumuli
con serpentine immerse e la difficolta di trasferire coefficienti fra geometrie.
Non emerge una correlazione universale che trasformi lunghezza e potenza della
serpentina nel profilo verticale della nostra piscina.

### Manuali e correlazioni di base

**ASHRAE Handbook Fundamentals 2025, cap.4**, [Heat Transfer](https://handbook.ashrae.org/Handbooks/F25/SI/f25_ch04/f25_ch04_si.aspx):
definizioni di Rayleigh, proprieta al film e scambio da cilindro orizzontale.
L'esempio di riscaldatore immerso riguarda il coefficiente di scambio tubo-acqua,
non il trasporto verticale nella vasca. Questo e anche il ruolo delle correlazioni
di convezione naturale trattate da Incropera: la legge di scambio non sostituisce
i bilanci e una chiusura del mescolamento.

La documentazione EnergyPlus rimanda, per il modello di accumulo, a Duffie e
Beckman, Solar Engineering of Thermal Processes, e Newton, Modeling of Solar
Storage Tanks (1995). Questi rimandi sono bibliografici: qui non dichiaro una
verifica diretta di specifiche pagine dei due volumi.

### Pennacchi: teoria autorevole, applicazione da distinguere

**Richardson e Hunt (2022), Journal of Fluid Mechanics 934, A11**, DOI
[10.1017/jfm.2021.1070](https://doi.org/10.1017/jfm.2021.1070),
[testo integrale](https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/what-is-the-entrainment-coefficient-of-a-pure-turbulent-line-plume/C67202107351BAD3AB502216A2A5531B).
Per un pennacchio lineare puro gli autori propongono alpha = 0.11 +/- 15% nella
convenzione riferita alla velocita al centro; il valore equivalente top-hat e
alpha_T = 0.16. Confondere le due definizioni altera il modello. Qui la risalita
disponibile e di pochi diametri e risente di superficie, sorgente finita e altri
tubi: l'uso della soluzione autosimilare richiede condizioni alla sorgente e
trattamento delle interazioni. Non scelgo un'origine virtuale per far tornare i dati.

**Fannelop e Webber (2003), JFM 497, 319-334**, DOI
[10.1017/S0022112003006669](https://doi.org/10.1017/S0022112003006669):
le soluzioni per sorgenti di area finita distinguono regione vicina e comportamento
asintotico. Questo rafforza la necessita di non trattare tutta la risalita come
un pennacchio puro da sorgente matematica.

### Vento e turbolenza dell'acqua

La famiglia Henderson-Sellers per laghi usa diffusivita dipendente da vento,
stratificazione e profilo di Ekman. Il suo contesto geometrico differisce molto
dalla vasca. Riferimento originale:
[10.1016/0307-904X(85)90110-6](https://doi.org/10.1016/0307-904X(85)90110-6).
L'applicazione WRF-rLake esplicita le dipendenze da quota del vento e latitudine:
[Wang et al., GMD 2019](https://gmd.copernicus.org/articles/12/2119/2019/).

Una formulazione verticale con trasporto di quantita di moto e chiusura k-epsilon
e disponibile nella famiglia **GOTM**, [manuale tecnico](https://gotm.net/manual/stable/pdf/a4.pdf).
E un percorso per calcolare mescolamento da taglio e galleggiamento, con dati
di sforzo superficiale e condizioni al contorno coerenti. Non e necessaria per
il primo confronto senza vento raccomandato qui.

## 3. Confronto e decisione sui modelli

| Modello | Cosa rappresenta | Decisione per questo incremento |
|---|---|---|
| 0D attuale | Temperatura uniforme e bilancio globale | Riferimento da conservare |
| Strati con sola conduzione | Diffusione verticale | Caso di verifica; manca il ribaltamento instabile |
| Due volumi caldo/freddo | Due temperature e un'interfaccia | Utile interpretazione, ma impone troppa struttura |
| Multinodo con aggiustamento convettivo | Profilo verticale, zona stabile e mescolamento delle inversioni | **Scelta proposta** |
| Multinodo con pennacchi lineari | Portate di risalita, entrainment e ritorno | Estensione quantitativa del mescolamento, dopo chiusura del campo vicino |
| 1D con quantita di moto e k-epsilon | Tempi di turbolenza e taglio superficiale | Opzione per una fase dedicata a vento/mescolamento |
| CFD 3D | Distribuzione in pianta, ricircoli, interazione fra passate | Riferimento successivo per la geometria reale |

Il multinodo proposto fornisce la media orizzontale T(z,t). L'effetto di L entra
tramite area del tubo, potenze di cella, inerzia, acqua spostata e temperature
locali. La variazione della distanza fra passate a parita di L richiede informazione
orizzontale e una chiusura ulteriore; il modello 1D non la distingue.

## 4. Equazioni proposte per HEATREM

### 4.1 Stato della piscina e geometria

Numerazione dal fondo: i = 1..N, con N strato superiore. Avvio con circa 30
strati, poi verifica con 15 e 60; N e una risoluzione numerica, non una proprieta
fisica. Gli stati conservativi sono massa M_i ed energia E_i = M_i*h_i.
T_i e rho_i si ricavano dalle tabelle IAPWS alla pressione atmosferica.

Una griglia a massa segue l'acqua: le masse interne restano fisse fra operazioni
di mescolamento/rimagliatura; l'evaporazione sottrae massa al solo strato superiore.
Le quote degli strati si ricostruiscono dai volumi e dal volume del tubo. Quando
lo strato superficiale diventa troppo piccolo si rimaglia conservando massa
ed entalpia, verificando la sensibilita alla rimagliatura.

Finche il tubo resta interamente immerso:

```text
V_tubo = pi*D^2*L/4
H(t) = [somma_i M_i/rho_i + V_tubo]/A
```

Per assegnare correttamente i volumi vicino alla serpentina, si usa il volume
di tubo effettivamente compreso in ogni fascia, non una sua ripartizione uniforme.
Con R=D/2 e u=(z-zc)/R, l'area della sezione circolare sotto z e:

```text
a(z) = 0                                           u <= -1
a(z) = R^2*[arcsin(u)+pi/2+u*sqrt(1-u^2)]           -1 < u < 1
a(z) = pi*R^2                                     u >= 1
V_i_acqua = A*(z_i-z_(i-1)) - L*[a(z_i)-a(z_(i-1))]
V_i_acqua = M_i/rho_i
```

### 4.2 Conduzione fra strati

Per l'interfaccia i+1/2, con temperature ai centri e distanze d_i e d_(i+1)
dall'interfaccia:

```text
G_(i+1/2) = A_liquida_interfaccia / [d_i/k_i+d_(i+1)/k_(i+1)]
F_(i+1/2) = G_(i+1/2)*(T_i-T_(i+1))
```

F e positivo verso l'alto. G e in W/K e F in W. Ai bordi fondo/superficie
F=0 per questa componente interna; gli scambi superficiali sono un termine
separato. k_i e quello dell'acqua IAPWS. Non viene introdotto un moltiplicatore
turbolento costante. Nell'area dell'interfaccia si sottrae l'ingombro del tubo.

### 4.3 Accoppiamento con la serpentina

La proposta di scambi indipendenti su settori di circonferenza e ritirata come
scelta di implementazione: non e stata trovata una validazione pertinente di
quell'uso della correlazione media del cilindro.

Riferimento aggiunto: Cadafalch et al., Solar Energy 112 (2015), 154-162,
[DOI](https://doi.org/10.1016/j.solener.2014.11.032),
[manoscritto UPC](https://upcommons.upc.edu/server/api/core/bitstreams/b41320bc-8984-493f-8486-38d1b0fcb57e/content),
sezioni 2.2, 2.2.1 e 3.2, pagine 6-9 e 13. Il testo integrale e stato letto.

Il lavoro associa ogni volume del tubo alla temperatura del nodo d'acqua che
lo contiene. Nel suo caso stratificato la serpentina e interamente nel nodo 2.
La formulazione esterna e Churchill (2002) combinata naturale/forzata,
con una componente naturale di forma C*Ra^n; non e Churchill-Chu 1975.
Il lavoro segnala una discrepanza sotto la serpentina dovuta alla penetrazione
convettiva non rappresentata dal modello ridotto.

Per HEATREM propongo un volume d'acqua dedicato alla fascia z=0.0500..0.1103 m,
con temperatura T_c. Le regioni sotto e sopra sono suddivise in altri strati.
Questo colloca l'intero diametro dei tratti orizzontali dentro un nodo d'acqua,
seguendo l'ipotesi di accoppiamento del riferimento. La fascia non e una parete
fisica: e un volume di controllo omogeneizzato.

```text
A_j = pi*D*Delta_s_j
Q_j = A_j*q_esterno(T_parete_esterna,j, T_c, p_j)
Q_sorgente_fascia = somma_j Q_j
```

Le correlazioni attuali conservano il significato di media sul cilindro intero.
Non si importano coefficienti o lunghezze caratteristiche della diversa legge
usata dal riferimento. I due nodi radiali di parete di ogni cella restano
T_parete_interna,j e T_parete_esterna,j, ciascuno uniforme in circonferenza.

Nel raffinamento verticale la fascia resta un unico volume alto 6.03 cm:
si raffinano le regioni sotto e sopra. La convergenza riguarda quindi il modello
con fascia omogeneizzata, non una soluzione risolta lungo la circonferenza.
La zona sotto il tubo occupa circa il 17% dell'altezza iniziale; l'effetto della
penetrazione convettiva merita un confronto specifico con il CFD.

La pressione idrostatica usa la somma dei battenti con rho_i e conserva il
riferimento attuale, il cielo del tubo.

Secondo riferimento letto integralmente: Thevenard e Haddad (2010),
[modello ESP-r](https://publications.ibpsa.org/proceedings/esim/2010/papers/esim2010_1A2_009_016.pdf),
pagine 13-14, Eq.15-18. Anche qui i segmenti sono longitudinali, associati ai
nodi d'acqua: questo non documenta correlazioni indipendenti per archi dello
stesso tubo.

### 4.4 Superficie libera e massa variabile

Per questo incremento Ts = T_N. Shah, convezione sensibile con Ackermann e
irraggiamento leggono Ts, mentre il circuito legge la temperatura dell'acqua
attorno al tubo. Si preserva la distinzione fra superficie, zona tubo e media.

```text
dM_N/dt = -m_ev(T_N)
dM_i/dt = 0                          i < N, fra rimagliature

d(M_i*h_i)/dt = Q_serpentina,i + F_(i-1/2)-F_(i+1/2)
                - delta_iN*[Q_conv(T_N)+Q_rad(T_N)+m_ev(T_N)*h_v(T_N)]
```

Equivalentemente, per l'ultimo strato:

```text
M_N*dh_N/dt = Q_serpentina,N + F_(N-1/2)
             - Q_conv - Q_rad - m_ev*(h_v-h_N)
```

La temperatura del primo strato liquido rappresenta il bulk superficiale:
un film termico liquido submillimetrico e una temperatura di interfaccia distinta
richiederebbero un'ulteriore chiusura. Non viene assegnato arbitrariamente un
coefficiente acqua-superficie per aggiungerli in questa fase.

### 4.5 Mescolamento delle inversioni

Per acqua fra 7.1 e 94.2 C, sopra il massimo di densita a circa 4 C, la stabilita
si controlla con densita riportate alla stessa pressione di riferimento:

```text
stabile:   rho_i >= rho_(i+1)
instabile: rho_i <  rho_(i+1)
```

Per un blocco B instabile, si calcolano:

```text
M_B = somma_(i in B) M_i
h_mix = [somma_(i in B) M_i*h_i]/M_B
h_i_nuovo = h_mix                    per ogni i nel blocco
```

Si allarga e rimescola il blocco finche anche i suoi vicini soddisfano la
stabilita. La media e entalpica e pesata con le masse, cosi vale anche con cp
variabile. Si mescolano le regioni instabili, lasciando evolvere per conduzione
le regioni stabili. Non si ordinano semplicemente le temperature e non si
impone T_superficie > T_fondo.

E un'approssimazione di mescolamento rapido; non fornisce velocita, portata
di ricircolo o entrainment attraverso una regione stabilmente stratificata.

### 4.6 Bilancio globale di controllo

```text
E_piscina = somma_i M_i*h_i
dE_piscina/dt = somma_j Q_j - Q_conv - Q_rad - m_ev*h_v
```

Con circuito e parete:

```text
R_E = DeltaE_circuito + DeltaE_parete + DeltaE_piscina
      - E_riscaldatore + E_vapore + E_convezione + E_irraggiamento
```

R_E deve restare numericamente piccolo. Mescolamento e rimagliatura devono
conservare separatamente somma M_i e somma M_i*h_i. La conduzione interna
deve cancellarsi esattamente nel bilancio globale.

## 5. Perche non adotto subito un pennacchio lineare come chiusura principale

La teoria integrale e un candidato concreto per la fase quantitativa del
mescolamento. Nella convenzione top-hat per un pennacchio piano, si definiscono
q=2*b*w (portata volumetrica per lunghezza), m=2*b*w^2 (flusso di quantita di
moto per lunghezza) e B=q*g' (flusso di galleggiamento per lunghezza):

```text
dq/dz = 2*alpha_T*m/q
dm/dz = B*q/m
dB/dz = -N_b^2*q
N_b^2 = -(g/rho_ref)*d(rho_ambiente)/dz
B_sorgente circa g*beta*q_termico_lineare/(rho*cp)
```

Nel caso ideale di ambiente uniforme e pennacchio puro:

```text
w = [B/(2*alpha_T)]^(1/3)
q = (2*alpha_T)^(2/3)*B^(1/3)*(z-z_origine)
```

Sono formule di modello ideale, non correlazioni gia verificate per HEATREM.
Prima dell'uso occorrono condizioni finite alla sorgente, convenzione coerente
per alpha_T, entrainment di ogni strato, portata discendente di ritorno e
deposito alla quota di intrusione. La potenza Q_j deve entrare una sola volta:
il pennacchio trasporta il calore gia immesso, non e un secondo riscaldatore.
Le passate vicine possono alimentare pennacchi interagenti e la superficie
interrompe la risalita. Un modello di pennacchio indipendente per ogni cella
del circuito dipenderebbe dal numero di celle: i pennacchi vanno associati a
tratti fisici di tubo, non alla discretizzazione numerica.

Questo approccio potrebbe rappresentare un effetto di L sul mescolamento che
l'aggiustamento convettivo non risolve. La raccomandazione attuale e fissare
prima il bilancio stratificato conservativo, e usare il confronto CFD per
valutare se serva questa chiusura e per assegnarne le condizioni vicino al tubo.

## 6. Bolle e vento: cosa risulta gia dal nostro codice

Dai CSV del modello attuale, senza vento, primo campione salvato con ONB:

| L | Primo campione ONB [h] | Lunghezza ONB finale [m] | Incremento di potenza PRHR finale [kW] |
|---|---:|---:|---:|
| 8 m | 3.0333 | 3.60 | 6.650 |
| 10 m | 3.3667 | 3.25 | 4.480 |
| 12 m | 3.6333 | 2.70 | 3.217 |

Sono tempi campionati ogni 120 s, non localizzazioni esatte dell'innesco.
La stratificazione cambiera anche questi tempi. Il tratto successivo all'ONB
nel futuro modello a strati conterra ancora la legge termica PRHR, ma non una
chiusura esplicita del mescolamento bifase. Va etichettato come tale negli output.
L'incremento PRHR rispetto alla convezione non e la potenza latente delle bolle:
non si puo dividerlo per h_fg per ricavarne la portata di vapore.

Per isolare la stratificazione da convezione naturale, la prima matrice proposta
usa vento nullo e distingue risultati prima/dopo ONB. Una prova monofase ottenuta
con potenza piu bassa, senza spegnere artificialmente il boiling, permette anche
di osservare l'evoluzione completa senza sorgente di mescolamento da bolle.

Con vento non nullo restano operativi Shah e lo scambio termico esterno; il
raffreddamento in superficie puo attivare l'aggiustamento convettivo. Il taglio
meccanico del vento sull'acqua richiede invece quantita di moto, ad esempio
tau_s = rho_aria*C_D*|U_aria-U_superficie|*(U_aria-U_superficie), e una chiusura
di turbolenza. Non considero un profilo con vento validato per questo effetto
finche non e incluso. C_D non viene assegnato prendendo un valore oceanico
senza controllare quota del vento, fetch di 2-4 m e stato della superficie.

## 7. Integrazione numerica e verifiche da eseguire nell'implementazione

L'aggiustamento convettivo si applica fra passi fisici accettati, con integrazione
a operatori separati o trattamento equivalente. Non si modifica lo stato dentro
la funzione bilanci richiamata da LSODA: essa valuta anche stadi e perturbazioni
provvisorie. Serve un controllo del passo esterno e della convergenza della
composizione fra integrazione, mescolamento e geometria. Il costo dei riavvii
del solver va misurato prima di fissare l'algoritmo definitivo.

Verifiche previste, con soglie fissate prima delle corse:

1. N=1: riprodurre il modello 0D attuale a input identici.
2. Profilo uniforme senza sorgenti: conservazione di massa ed energia.
3. Profilo stabile: sola conduzione, senza mescolamento spurio.
4. Due o piu strati invertiti: media entalpica corretta e nessuna inversione residua.
5. Conduzione: soluzione analitica semplice o soluzione molto raffinata di riferimento.
6. Evaporazione: massa persa solo alla superficie, volume e livello coerenti con rho(T_i).
7. Accoppiamento tubo-fascia: potenza sottratta alle pareti uguale a quella ricevuta dalla fascia; corretto volume del tubo.
8. Rimagliatura e variazione di livello: conservazione esatta degli stati estesi.
9. Convergenza di strati 15/30/60 e del passo di accoppiamento, per esempio 2/1/0.5 s
   come griglia di prove, non come tempi fisici di mescolamento.
10. Casi 8/10/12 m: T_superficie, media massica, temperatura presso il tubo,
    profilo T(z,t), massa evaporata, livello e bilancio globale.

Non sono gia state eseguite simulazioni stratificate. I calcoli di scala e
l'analisi ONB sopra usano proprieta e risultati del modello esistente.

## 8. Confronto mirato con STAR-CCM+

Il confronto deve usare medie su fasce orizzontali e grandezze integrali:

```text
T_i_CFD(t) = integrale_(V_i) rho*T dV / integrale_(V_i) rho dV
```

Per il confronto energetico si usa invece la media entalpica, coerente con
somma M_i*h_i. Confrontare una temperatura puntuale del pennacchio con la media
di uno strato darebbe uno scarto non rappresentativo.

Prima configurazione: geometria 3D della serpentina piana, acqua iniziale 30 cm,
stesse condizioni del secondario e parete, stesse perdite superficiali; caso
monofase prima ONB e vento nullo. La densita dell'acqua deve produrre galleggiamento
coerente; sul campo 20-80 C varia circa del 2.6%, ma beta cambia sensibilmente:
verificare le proprieta variabili invece di imporre beta costante su tutta la corsa.
La gravita deve essere attiva. Fondo e pareti inizialmente seguono le medesime
ipotesi termiche del Python.

Metriche: T_superficie media, profilo medio verticale, temperatura presso la
serpentina, potenza tubo-acqua, energia accumulata, evaporazione e livello.
Il CFD puo inoltre fornire velocita verticali, portate di ricircolo e scambi fra
fasce, utili per valutare la chiusura a mescolamento rapido.

Si possono distinguere un confronto con chiusure superficiali uguali, per
isolare la stratificazione, e uno successivo con interfaccia/evaporazione risolte,
per valutare anche le chiusure atmosferiche. I confronti con bolle richiedono
un modello bifase coerente. Il CFD verifica la coerenza tra modelli; la
validazione fisica richiede anche dati sperimentali pertinenti.

## Decisione proposta

**Prossimo passo: piscina 1D entalpica a circa 30 strati, conduzione IAPWS,
mescolamento conservativo delle inversioni, temperatura superficiale distinta
dalla media, accoppiamento geometrico della serpentina e livello da somma dei volumi.**

Mantenere `modello_piscina = 'uniforme'` / `'stratificata'` come scelta del futuro
config. Fare il primo confronto a vento nullo, distinguendo il regime pre-ONB
dal regime con boiling. Le chiusure di pennacchi, bolle e taglio del vento
avranno uno stato esplicito nei risultati, senza attribuire al modello a strati
portate di mescolamento che non calcola.
