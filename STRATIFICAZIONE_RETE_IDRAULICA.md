# HEATREM — stratificazione con rete idraulica

> Documento storico della proposta a rete idraulica. Il modello Python veloce
> ora implementato e descritto in [STRATIFICAZIONE.md](STRATIFICAZIONE.md).
> La rete di quantita di moto seguente non e stata implementata.

Indagine del 12 novembre 2026. Documento di progettazione; nessuna modifica al simulatore.
Questa proposta supera la precedente raccomandazione di usare il solo aggiustamento
convettivo come modello principale. Quello schema resta un riferimento ridotto utile.

## Decisione

Adottare una piscina multivolume con bilanci conservativi di massa ed energia e
portate ottenute dalla quantità di moto. Due colonne con collegamenti laterali
sono la topologia minima da esaminare, non una discretizzazione già convalidata
per HEATREM. Non imporre una portata di ricircolo, un tempo di mescolamento o una
direzione obbligatoria dei flussi. Non applicare Churchill–Chu ad archi della
circonferenza. Non introdurre attrito di parete sui confini interni di acqua.

La parte ancora non chiusa dalle fonti per questa geometria è la rappresentazione
integrata della dissipazione e del trasporto turbolento nella vasca senza setti.
Non esiste, nelle fonti consultate, un coefficiente universale ATHLET/RELAP da
trasferire alla piscina 2 x 4 x 0.30 m. Presentare questa scelta come già priva
di ipotesi o già validata sarebbe scorretto.

## 1. Cosa fa EnergyPlus

L'Engineering Reference corrente distingue conduzione, flusso tra nodi e
mescolamento delle inversioni. L'equazione 19.149 è:

    Q_flow,n = mdot_(n+1)*cp*(T_(n+1)-T_n)
             + mdot_(n-1)*cp*(T_(n-1)-T_n)

Le portate qui indicate sono entranti. Nel sorgente corrente la routine
CalcNodeMassFlows le ricava dalle connessioni use/source, dai loro ingressi e
uscite e dalle portate effettive. Le componenti opposte vengono compensate.
Non risolve una quantità di moto della piscina per trovare un ricircolo
spontaneo sopra una sorgente immersa. Senza flussi alle connessioni questo
meccanismo di advezione non genera da solo un ricircolo.

Il rimescolamento delle inversioni è separato: al termine del sottopasso i gruppi
instabili sono portati alla temperatura media pesata sulle masse. Il codice usa
un cp comune nel bilancio. Per HEATREM con cp variabile, un eventuale confronto
con questo schema deve usare entalpia conservata, non una media aritmetica di T.

Fonti: [Engineering Reference, §§Internodal Flow e Inversion Mixing](https://energyplus.readthedocs.io/en/latest/guides/engineering-reference/19.3-water-thermal-tanks-includes-water-heaters.html);
[sorgente WaterThermalTanks.cc, routine CalcNodeMassFlows e blocco Inversion mixing](https://raw.githubusercontent.com/NatLabRockies/EnergyPlus/develop/src/EnergyPlus/WaterThermalTanks.cc).
Il sorgente develop è stato consultato e scaricato il 12 novembre 2026; non è
un riferimento immutabile a una release.

Il rapporto ORNL/TM-2019/1072 descrive invece una versione precedente, con una
portata di inversione 0.5*m/dt. Non va attribuita alla documentazione corrente.
Quel lavoro identifica inoltre mescolamento da prelievi non riprodotto dal
modello di base e introduce una calibrazione contro dati/CFD. Non si trasferisce
quel parametro alla nostra piscina senza prelievi.
[ORNL, pp. 1–4](https://info.ornl.gov/sites/publications/Files/Pub121810.pdf).

## 2. Cosa giustificano ATHLET e RELAP

ATHLET 3.5 usa volumi per massa ed energia e giunzioni per quantità di moto,
con reti anche multidimensionali. Le strutture termiche sono accoppiate ai
volumi fluido. Questa è la struttura da riprendere; non è la dimostrazione
che qualunque discretizzazione o chiusura funzioni nella nostra piscina.
[Program Overview, §§1.3 e 1.5](https://user-codes.grs.de/sites/default/files/ATHLET_3.5.0_Overview.pdf).

Il Validation Manual ATHLET 3.5.0, §5.5.3, descrive per PERSEO una prima rete
a due canali e una rappresentazione 3D a nove canali uguali in una matrice 3 x 3.
Ho scaricato il manuale ufficiale e verificato i passaggi alle pagine PDF
217–219, pagine stampate 5-103–105. La stessa topologia compare nel manuale
3.3.1, pp. 5-106–107.
PERSEO non riproduce la nostra serpentina piana in una vasca larga e poco profonda.
[Validazione 3.5.0](https://www.grs.de/sites/default/files/2026-01/ATHLET_Validation_Manual_0.pdf);
[validazione 3.3.1](https://www.grs.de/sites/default/files/2023-03/ATHLET_3.3.1_Validation_Manual.pdf).

RELAP5/MOD3.2 documenta l'associazione di ogni superficie di una struttura termica
a un volume idrodinamico; il flusso termico entra nel bilancio di quel volume.
[User's Guide, §3.2, p. 3-3](https://digital.library.unt.edu/ark:/67531/metadc620502/m1/83/).

Lian et al. (2025), DOI 10.7538/yzk.2024.youxian.0626, riportano una sensibilità
alla nodalizzazione nel caso PERSTO e la necessità di almeno due componenti
idraulici per la piscina studiata. Modificano anche correlazioni di scambio:
usare un codice noto non elimina il problema del campo di validità delle
correlazioni. L'indicazione dimensionale di 0.09 m riguarda quel caso, non una
regola universale da usare come passo della nostra piscina.
Ho letto l'abstract esteso dell'editore, non il testo completo cinese.
[Articolo dell'editore](https://yznkxjs.xml-journal.net/en/article/doi/10.7538/yzk.2024.youxian.0626?viewType=HTML).

## 3. Geometria e nodalizzazione proposte

Dati letti nella config locale: pianta 2 x 4 m, H iniziale 0.30 m, D esterno
0.0603 m, luce sotto il tubo 0.05 m, lunghezze 8/10/12 m. Le quote sono:

    fondo del tubo  = 0.05000 m
    asse            = 0.08015 m
    cielo del tubo  = 0.11030 m
    acqua sopra     = 0.18970 m all'inizio

Il codice corrente contiene lunghezza e diametro, ma non una descrizione
completa del percorso x(s), y(s), z(s), con passo e distanze dalle pareti.
La lunghezza non determina da sola l'impronta in pianta né le sezioni di ritorno.
Serve quindi una geometria parametrica delle serpentine per alimentare la rete,
conservando il confronto delle lunghezze già disponibile.

Schema minimo candidato:

    colonna sopra la zona riscaldata     colonna del liquido circostante
                [a,N] <--------------------> [b,N]  superficie
                  |                           |
                [a,k] <--------------------> [b,k]
                  |                           |
    Q_tubo ---> [a,c] <--------------------> [b,c]  fascia dei tubi
                  |                           |
                [a,1] <--------------------> [b,1]  zona inferiore

Le frecce rappresentano collegamenti, non direzioni imposte. Consentire scambi
laterali a più quote permette celle di ricircolo che non attraversino tutto il
fondo. Un unico anello chiuso soltanto sopra e sotto imporrebbe una topologia
non dimostrata e potrebbe mescolare eccessivamente l'acqua sotto il tubo.

Le colonne sono suddivisioni numeriche, senza pareti divisorie reali. Per una
serpentina a più passaggi può essere necessaria una rete con più colonne in
pianta. Due colonne sono il primo candidato da sottoporre a sensibilità; non
sono un vincolo definitivo né un modello in grado di distinguere ogni layout.

La fascia dei tubi può inizialmente essere un unico volume in altezza, che
contiene tutta la circonferenza esterna. Sopra e sotto si possono raffinare
separatamente i volumi. Questa scelta non risolve il gradiente attorno al tubo.
Il raffinamento verticale che taglia la circonferenza richiederebbe una nuova
strategia di accoppiamento, non l'applicazione automatica di h medio agli archi.

## 4. Equazioni da implementare nel modello monofase

### 4.1 Massa

Orientare ciascuna giunzione e usare una sola portata firmata condivisa dai due
volumi. Per il volume i:

    dM_i/dt = somma(mdot_entranti) - somma(mdot_uscenti) - mdot_evap,i

Il termine evaporativo esiste solo ai volumi della superficie libera.
La chiusura geometrica deve collegare M, rho, volume e livello: M_i = rho_i*V_i.
Non si possono integrare massa e temperatura indipendentemente mantenendo
contemporaneamente arbitrari pressione, volume e livello.

### 4.2 Energia termica

Nell'approssimazione liquida a bassa velocità e pressione quasi atmosferica,
trascurando lavoro idrostatico, energia cinetica e dissipazione nel bilancio
termico, si può scrivere un bilancio conservativo di entalpia:

    d(M_i*h_i)/dt = somma(mdot_in*h_donatore) - somma(mdot_out*h_i)
                 + Q_tubo,i + somma(Q_cond,ki)
                 - Q_conv,i - Q_rad,i - mdot_evap,i*h_v,i

La formulazione è un'approssimazione termica esplicita, non il bilancio totale
completo di ATHLET. Se si mantiene il lavoro di pressione nel modello, vanno
inseriti coerentemente i relativi termini e l'eventuale movimento delle facce.

L'entalpia trasportata si prende dal volume donatore (upwind). La stessa energia
esce dal donatore ed entra nel ricevente. Nessun cp medio è necessario per
calcolare mdot*h; T si recupera dalle proprietà IAPWS del progetto.

Se lo stato numerico è h, usare:

    M_i*dh_i/dt = d(M_i*h_i)/dt - h_i*dM_i/dt

L'evaporazione compare quindi come -mdot_evap*(h_v-h_i) nell'equazione di h.
Non aggiungere di nuovo un termine latente alla potenza entalpica uscente.

### 4.3 Conduzione tra volumi

    G_ik = A_ik/(d_i/k_i + d_k/k_k)
    Q_cond,i->k = G_ik*(T_i-T_k)

Qui d_i e d_k sono le distanze centro-faccia. Il contributo entra con segni
opposti nei due volumi. Questo è il solo trasporto molecolare: non sostituisce
il trasporto turbolento irrisolto. Se viene aggiunto un modello turbolento, il
suo contributo e i relativi parametri devono essere identificati separatamente.

### 4.4 Quantità di moto

La struttura monofase di una giunzione orientata i->k è:

    (ell/A_f)*d(mdot)/dt = p_i-p_k - rho_f*g*(z_k-z_i)
                         + termini convettivi di quantità di moto
                         + forze viscose/turbolente - perdite da ostacoli

È una struttura di bilancio, non una chiusura completa pronta da programmare.
Il termine convettivo non va eliminato senza dichiarare l'approssimazione:
nei percorsi aperti con scambi laterali la quantità di moto entra ed esce anche
con tali flussi. La discretizzazione va formulata su una griglia sfalsata di
volumi e giunzioni, con pressione che soddisfa continuità e vincoli geometrici.

Come controllo, per un anello ideale quasi stazionario e senza scambi laterali:

    Delta_p_motrice = g*integrale(rho_ritorno-rho_salita) dz

deve bilanciare le resistenze integrate. Questa relazione è un controllo fisico,
non sostituisce il bilancio locale della rete con crossflow.

Usando i valori IAPWS già calcolati nel progetto a 60 C (rho circa 983.21 kg/m3,
beta circa 5.2313e-4 1/K), per una differenza illustrativa di 1 K su 0.20 m:

    Delta_p_motrice circa rho*g*beta*DeltaT*0.20 = 1.01 Pa

Questo non è un valore previsto di portata. Mostra perché piccole resistenze
aggiunte senza giustificazione possono alterare fortemente il ricircolo.

## 5. Dove servono davvero le correlazioni

### Pareti reali, tubo e confini interni

Darcy–Weisbach con fattore di attrito e perdite localizzate è applicabile quando
il percorso e la relativa correlazione sono giustificati dalla geometria reale.
Un confine acqua-acqua non crea un perimetro bagnato: non si assegna un diametro
idraulico da tubo chiuso alla colonna solo perché è stata chiamata canale.

IAEA-TECDOC-1705, §5.2.4, mostra un caso RELAP con regioni modellate come tubi
equivalenti perché esistono SHROUD reali. Non è la nostra geometria aperta.
[Rapporto IAEA, pp. 75–77](https://www-pub.iaea.org/MTCD/Publications/PDF/TE-1705_web.pdf).

Nella piscina aperta il modello deve distinguere attrito sulle pareti reali,
resistenza dei tubi trasversali, trasporto di quantità di moto attraverso i
collegamenti e sforzi tra zone d'acqua con velocità diverse. La sola presenza
di due bilanci di quantità di moto non determina tutti questi termini.

### Turbolenza ed entrainment

Una portata media attraverso un'interfaccia rappresenta l'advezione risolta.
Non rappresenta automaticamente scambi turbolenti con portata media nulla.
Questi richiedono una chiusura aggiuntiva o una risoluzione più dettagliata.

Il recente modello SAM di Cervi et al. (2026) usa canali di getto e volumi di
piscina, ma le chiusure di scambio sono calibrate contro CFD. Non fornisce una
prova che una rete a due zone possa funzionare senza chiusure geometriche.
Ho consultato l'abstract dell'editore, non il testo completo.
[DOI 10.1080/00295450.2025.2597662](https://www.tandfonline.com/doi/abs/10.1080/00295450.2025.2597662).

Le correlazioni autosimilari per pennacchi lontani dalla sorgente non si
trasferiscono automaticamente: sopra il cielo del tubo abbiamo inizialmente
solo 3.15 diametri prima della superficie. I diversi pennacchi possono interagire
fra loro e con le pareti. Non propongo un coefficiente di entrainment costante
universale per questa regione.

### Scambio parete–acqua

Per il segmento j, con volume associato n(j):

    Q_j = A_j*q_esterno(T_parete,j, T_n(j), p_n(j), ...)
    A_j = pi*D_esterno*Delta_s_j
    Q_tubo,n = somma(Q_j dei segmenti associati a n)

I due nodi radiali di parete restano distinti. La temperatura di ciascuna faccia
è uniforme lungo la circonferenza del segmento. Il termine Q_j sottratto alla
parete è esattamente quello aggiunto all'acqua; non serve una media di T su
frazioni angolari.

La nuova velocità della piscina richiede di controllare il regime di scambio.
Churchill–Chu naturale non incorpora da sola l'eventuale convezione mista.
Per il confronto iniziale si può mantenere la chiusura attuale come ipotesi
esplicita e riportare Re, Gr e Ri=Gr/Re^2 usando diametro e velocità relativa
pertinenti. Ri è un indicatore, non un interruttore universale con soglia arbitraria.
Non si può usare la correlazione di flusso interno per la velocità esterna al tubo.

## 6. Superficie libera, livello e confronto tra lunghezze

Ripartire l'area libera fra i volumi superiori e valutare con la loro temperatura
locale Shah, convezione e irraggiamento, conservando i campi di validità già
controllati. Verificare che l'uso locale della correlazione empirica sia
compatibile con le sue ipotesi; la somma locale è un'estensione da documentare
quando la temperatura superficiale è fortemente disuniforme.

Il vento_a_03m_m_s attuale controlla gli scambi atmosferici. Per trascinare
meccanicamente l'acqua serve anche una tensione tangenziale vento-acqua con
una chiusura appropriata: non viene generata automaticamente dal calcolo
della potenza convettiva. Il primo confronto idraulico proposto è a vento nullo.

Il livello comune deve soddisfare:

    somma(M_i/rho_i) + volume_tubo_immerso = A_piscina*H

con una gestione coerente dei volumi superiori e del movimento della superficie.
Il semplice uso della densità alla temperatura media non riproduce esattamente
la somma dei volumi dei diversi strati.

Le configurazioni di serpentina devono condividere fisica e criteri di
discretizzazione. Variare L modifica sia l'area termica sia la geometria degli
ostacoli. Non si deve imporre una legge di ricircolo dipendente solo da L.

## 7. Evidenza sperimentale vicina e limite delle previsioni

Grazevicius e Bousbia-Salah presentano un confronto CATHARE 3D/FLUENT su acqua
riscaldata da un tubo orizzontale. Il modello di sistema impiega una mesh
cartesiana, quantità di moto multidimensionale e porosità per la sorgente.
Riproduce circolazione e stratificazione ma conserva discrepanze, anche nella
rottura della stratificazione sotto il tubo. Il contributo ETSON consultato
è un lavoro precedente all'articolo NET 2023: i suoi numeri non sono attribuiti
automaticamente alla versione finale. È un riferimento utile per il successivo
confronto, non una validazione di HEATREM.
[Testo completo ETSON](https://etson.eu/sites/default/files/jsp/Audrius_and_Anis-Paper_ETSONAward2020.pdf);
[articolo NET 2023, abstract](https://doi.org/10.1016/j.net.2023.02.017).

L'apparizione di boiling sottoraffreddato introduce altri termini: produzione,
condensazione e trasporto di vapore, scorrimento e scambio di quantità di moto.
La potenza PRHR in eccesso rispetto alla convezione naturale non è direttamente
una produzione di massa di bolle. Non convertirla semplicemente in Q/h_fg.
Il primo modello idraulico deve essere dichiarato monofase; l'ONB è un limite
della sua interpretazione, non un evento da nascondere disattivando il boiling.

## 8. Ordine operativo raccomandato e verifiche

1. Definire il percorso parametrico delle serpentine piane e la mappatura dei
   segmenti sui volumi d'acqua. Rendere espliciti ostacoli e superfici reali.
2. Costruire massa, entalpia e flussi condivisi, verificando conservazione anche
   quando una portata cambia segno. Prescrivere portate soltanto nei test unitari.
3. Aggiungere pressione e quantità di moto, con rete a due colonne e scambi
   laterali come candidato minimo. Definire le chiusure di sforzo/dissipazione
   prima di usare le portate come previsioni fisiche.
4. Verificare equilibrio idrostatico senza correnti spurie, avvio da stato
   isoterma con riscaldamento localizzato, equilibrio di un anello noto, trasporto
   senza perdite artificiali e convergenza con passo temporale/nodalizzazione.
5. Confrontare due colonne con una rete più articolata in pianta. Sensibilità
   alla separazione delle zone e alle chiusure deve essere riportata, non
   assorbita in un coefficiente scelto per far combaciare l'evaporazione.
6. Collegare parete, superficie evaporante e livello mobile. Controllare il
   bilancio globale con gli accumuli nel circuito, nel metallo e nell'acqua.
7. Usare il precedente modello 0D e quello a strati con aggiustamento convettivo
   come confronti ridotti. Nel modello che risolve la circolazione non applicare
   anche il rimescolamento istantaneo indiscriminato: modificherebbe il trasporto
   appena calcolato senza una nuova giustificazione.

Questa è una specifica di studio, non un'implementazione già verificata. La
verifica di conservazione sarà necessaria ma non sufficiente a convalidare
velocità, stratificazione e massa evaporata.

## 9. Come preparare il confronto STAR-CCM+

Prima confrontare acqua monofase, vento nullo, stessa geometria, condizioni
iniziali e perdite superficiali. Una fase a potenza tale da evitare ONB separa
la verifica del ricircolo dalla modellazione delle bolle. Poi ripetere il caso
accoppiato con circuito e parete, senza usare il risultato CFD come risposta
imposta del modello Python durante il confronto.

Confrontare medie sui medesimi volumi (T, entalpia, flussi di massa attraverso
le facce, profili verticali), temperatura superficiale, potenza della serpentina,
evaporazione e livello. Uno scarto nella sola massa evaporata non identifica
la causa dell'errore. Il raffinamento della mesh e del passo temporale CFD
resta distinto dalla sensibilità alla chiusura turbolenta.

Se la CFD viene impiegata per calibrare una chiusura ridotta, separare casi di
calibrazione e casi di verifica, ad esempio usando potenze e geometrie diverse.
Il confronto tra codici costituisce un confronto e una verifica incrociata;
la validazione fisica richiede dati sperimentali pertinenti.
