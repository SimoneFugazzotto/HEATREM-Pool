# Piscina a strati: modello implementato

Implementazione del 12 novembre 2026. Il modello veloce Python scelto dopo la
discussione e una piscina monodimensionale verticale, accoppiata al circuito
e alla parete esistenti. Le precedenti proposte di rete idraulica o CFD sono
studi alternativi, non la descrizione di questo codice.

## Discretizzazione e temperature

Gli strati sono ordinati dal fondo alla superficie. Dal 13 novembre la
configurazione usa quattro strati nei 5 cm sotto i tubi, un unico strato fra
0.0500 e 0.1103 m e un solo strato sopra, fino alla superficie: sei volumi in
totale. Tutta la circonferenza esterna dei tubi appartiene
allo stesso volume d'acqua. La lunghezza della serpentina resta un parametro:
cambiano superficie di scambio, masse del circuito e del metallo e volume
spostato nell'acqua. Non vengono risolte le coordinate orizzontali dei tubi.

Lo scambio esterno di ciascuna cella della serpentina usa la temperatura della
fascia dei tubi. Churchill-Chu e applicata alla circonferenza completa, con
diametro esterno come lunghezza caratteristica, come nella versione precedente.
Non viene applicata una correlazione media a settori circonferenziali.
Ogni cella conserva i due nodi radiali di parete gia presenti.

La prima campagna usava quindici strati sopra i tubi (venti totali). Nel
riscaldamento continuo da acqua uniforme questi nodi assumono la stessa
temperatura per il mescolamento delle inversioni: un solo volume superiore
e sufficiente per questo funzionamento. Mantengo separata la fascia dei tubi
per non cambiare la resistenza conduttiva verso il fondo. I suoi quattro
strati conservano la risoluzione di 1.25 cm gia confrontata con otto strati.
In presenza di gradienti stabili nella regione superiore, per esempio in
raffreddamento, un solo strato sopra limita invece la risoluzione del profilo.
Il confronto diretto 6/20 volumi e in
[verifica/RIDUZIONE_STRATI_ESITO.md](../../verifica/RIDUZIONE_STRATI_ESITO.md).

Evaporazione Shah, convezione atmosferica e irraggiamento usano invece la
temperatura dell'ultimo strato. Il valore storico `T_piscina_C` diventa la
temperatura equivalente dell'entalpia media massica:

    h_media = sum(M_i*h_i)/M
    T_piscina = T(h_media, p_atm)

Non e una media aritmetica delle temperature. Il calore specifico variabile e
gia incluso nella relazione entalpia-temperatura IAPWS; non va moltiplicato
una seconda volta. I CSV distinguono media entalpica, superficie, fascia dei
tubi e fondo. La superficie e la temperatura dell'ultimo volume finito:
non e risolta una pellicola liquida con temperatura interfacciale separata.

## Bilanci conservativi

Per lo strato i, con flussi di interfaccia positivi verso l'alto:

    (M_i* - M_i^n)/dt = F_(i-1/2)* - F_(i+1/2)*
    (M_i* h_i* - M_i^n h_i^n)/dt = Q_i* + Phi_(i-1/2)* - Phi_(i+1/2)*
    Phi_interfaccia_interna = Qcond + F*h_donatore + Qmix

L'asterisco indica il nuovo stato implicito. Phi rappresenta soltanto gli
scambi interni: e zero ai due confini esterni nel bilancio scritto sopra.
Alla superficie, il flusso
energetico uscente e m_ev*h_v + Q_conv + Q_rad; quello massico e m_ev.
Nel codice questi termini superficiali sono raccolti in Q_i e nel bilancio
globale dM/dt = -m_ev, con F_fondo = 0 e F_superficie = m_ev. Il flusso
energetico esterno usa h_v invece dell'entalpia liquida del donatore: non si
aggiunge un secondo termine di calore latente o un'ulteriore uscita m_ev*h_liquido.
Il fondo e le pareti laterali sono adiabatici, come nel precedente modello.

La conduzione molecolare usa le due mezze resistenze in serie:

    Qcond_(i+1/2) = A*(T_i-T_(i+1)) /
                    (dz_i/(2*k_i) + dz_(i+1)/(2*k_(i+1)))

Le interfacce sotto il cielo del tubo sono fisse. Il volume della fascia dei
tubi e A*D_esterno - pi*D_esterno^2*L/4. Gli strati superiori si suddividono
equamente l'altezza disponibile sopra il cielo; le loro facce seguono H.
La densita e ricavata dalla temperatura di ciascuno strato e H dalla massa
totale disponibile: sum(M_i/rho_i) + V_tubo = A*H.

La continuita determina le portate relative alle facce mobili:

    F_(i+1/2) = -sum_(j<=i)(M_j* - M_j^n)/dt

Il trasporto entalpico usa il valore del donatore (upwind). Questo termine
descrive lo spostamento di massa dovuto a dilatazione ed evaporazione; non
e una previsione della portata di ricircolo naturale. Sommandoli, tutti i
flussi interni di conduzione, trasporto e mixing si cancellano.
Come nel precedente modello, il bilancio termico usa entalpia a pressione
assegnata, trascurando lavoro meccanico, energia cinetica e potenziale.

## Mescolamento: procedimento del paper

Il riferimento operativo e Cadafalch et al. (2015), sezione 2.4, letto nel
manoscritto completo degli autori. Per ogni passo:

1. Risolvo insieme circuito, pareti, massa e bilanci degli strati senza vincoli
   di mescolamento ereditati dal passo precedente.
2. Cerco inversioni: acqua piu calda sotto acqua piu fredda. Nel campo liquido
   ammesso, sopra 7.1 C, equivalgono a inversioni di densita.
3. Unisco i nodi contigui invertiti imponendo temperatura comune; sommo i
   loro bilanci e risolvo nuovamente tutto il passo dal medesimo stato iniziale.
4. Mantengo i vincoli gia aggiunti durante quel passo e ripeto fino a eliminare
   le inversioni. Al passo successivo i vincoli ripartono liberi.

Il paper realizza il mixing ponendo la conducibilita equivalente fra i nodi
invertiti al limite infinito. Sommare i bilanci imponendo temperatura comune
realizza direttamente quel limite, evitando di scegliere un numero enorme.
Non correggo soltanto le temperature dopo aver calcolato perdite e scambi:
anche questi vengono ricalcolati alla soluzione comune del passo. Il flusso
`Q_miscelamento_W` viene ricostruito dai residui dei singoli bilanci ed e
positivo verso l'alto; non viene convertito in una portata idraulica.

Si usa Eulero implicito, primo ordine, per i bilanci accoppiati. Il solo
selettore discontinuo ONB viene valutato all'inizio di ogni sottopasso:
la convezione naturale o il ramo PRHR cosi selezionato vengono poi calcolati
alle nuove temperature, con bilanci conservativi. Il selettore riparte dallo
stato precedente anche quando si risolve di nuovo un gruppo invertito.
Questa separazione implicita-esplicita, ancora di primo ordine, evita il
problema osservato nelle prove lunghe: nel salto netto fra i due rami ONB
il sistema completamente implicito puo non avere una radice. Non vengono
smussate le correlazioni o allentate le tolleranze. Il ramo PRHR viene usato
solo sopra la temperatura di saturazione; li il suo innesto nella convezione
e continuo. Il trattamento del selettore e un'estensione numerica HEATREM:
il modello di Cadafalch non contiene la nostra legge di boiling.
Il raffinamento temporale verifica anche l'errore del selettore esplicito.

Il passo massimo e
`min(passo_stratificazione_s, max_passo_s)` e viene ulteriormente ridotto
per raggiungere gli output o recuperare un passo non convergente. Le tolleranze
LSODA restano relative al riferimento uniforme. Per gli strati il sistema
algebrico e scalato con masse e capacita termiche; la soglia massima sui
residui scalati e 1e-7. Gli arresti vengono localizzati risolvendo nuovamente
il passo, senza interpolare attraverso i vincoli di mixing.
Le potenze esportate sono valutazioni istantanee sugli stati salvati;
gli accumuli derivano dai flussi usati nei sottopassi. Non si devono imporre
uguaglianze esatte fra una quadratura grossolana degli output e gli accumuli.

## Coerenza con le fonti e limiti

- **Cadafalch et al. (2015)**: bilanci multinodo, scambiatore immerso associato
  ai nodi e risoluzione ripetuta delle inversioni. Nel loro test stratificato
  la serpentina e nel nodo 2 e il nodo sotto e riscaldato per diffusione.
  Gli autori segnalano esplicitamente che la penetrazione convettiva sotto
  la serpentina e assente dal modello e visibile negli esperimenti.
- **Mather, Hollands e Wright (2002)**: riferimento sperimentale usato anche
  da Cadafalch, con 21 nodi e impulsi di temperatura dello scambiatore. Il suo
  PDF integrale non e stato acquisito: i dettagli riprodotti qui sono quelli
  riportati nel manoscritto di Cadafalch. Non dichiariamo una replica completa.
- **EnergyPlus**: stessa famiglia di bilanci verticali, conduzione e rimozione
  delle inversioni; non e una copia del suo integratore o del suo mixing.
- **ATHLET/RELAP**: e mantenuto il principio di scambio fra struttura termica
  e volume fluido associato. Questa piscina non risolve i loro bilanci di
  quantita di moto, giunzioni idrauliche o trasporto bifase.

Massa variabile, proprieta IAPWS, griglia superiore mobile, perdite superficiali
e accoppiamento al circuito HEATREM sono estensioni, verificate separatamente.
Non viene copiato il fattore 1.3 sulla conducibilita usato per il serbatoio
sperimentale dei paper. Non viene aggiunta una diffusivita turbolenta tarata.
Le correlazioni esterne della serpentina restano quelle di HEATREM: non sono
le medesime chiusure dello scambiatore adottate da Cadafalch.

Il modello assume rapido mescolamento delle regioni instabili e conserva gli
strati stabili. Non risolve velocita, pennacchi, entrainment, disuniformita
orizzontali o penetrazione del moto sotto i tubi. Nei nostri dati i 5 cm sotto
i tubi rappresentano circa il 17% dell'acqua, contro il 5% del test discusso
nel paper: l'incertezza sul fondo non va trascurata. Raffinare la griglia non
elimina questa limitazione fisica. Anche lo strato contenente l'intero tubo
resta una fascia di spessore D, non viene diviso dal raffinamento verticale.
Il vento modifica gli scambi atmosferici; il suo taglio meccanico sull'acqua
e il mescolamento che ne deriva non sono risolti.

La legge locale di boiling sottoraffreddato PRHR/ONB rimane attiva, ma il suo
trasporto di bolle e il mescolamento indotto non sono modellati. Il risultato
contiene un avviso quando ONB e presente. Non e quindi una validazione della
stratificazione in presenza di bolle. Il confronto successivo con CFD dovra
controllare soprattutto profilo medio verticale, penetrazione sotto i tubi,
temperatura superficiale, potenza scambiata e massa evaporata.

## Uso e verifiche

In `config.py`, `modello_piscina = 'stratificata'` attiva il nuovo modello;
`'uniforme'` riattiva il riferimento precedente integrato con LSODA. Gli altri
comandi di avvio e il confronto fra lunghezze restano uguali.

I risultati stratificati sono in
`results/stratificazione/strati<N>_passo<dt>s/<criterio>_vento<velocita>ms/`.
Oltre ai transitori si salvano `strati_L...csv`, il profilo finale della piscina
e `strati_L...png`, con evoluzione delle temperature e profili verticali.
Nei profili ogni temperatura media occupa l'intera altezza del suo volume;
i punti indicano i centri delle celle e le linee arrivano alla superficie.

    .\.venv\Scripts\python.exe verifica/stratificazione.py --rapida
    .\.venv\Scripts\python.exe verifica/stratificazione.py

La prima verifica controlla casi analitici indipendenti, limite di mixing,
cp variabile, rilascio dei vincoli, massa evaporata, geometria IAPWS,
Jacobiano e arresti. La seconda aggiunge transitori completi, vento,
riferimento uniforme e raffinamenti temporale e spaziale. Gli esiti misurati
sono in `verifica/STRATIFICAZIONE_ESITO.md`, i dati in
`results/verifica_stratificazione/`. La conservazione numerica e la coerenza
con il procedimento del paper sono verifiche del codice; la validazione
sperimentale della nostra piscina resta da eseguire.

## Bibliografia

1. Cadafalch J., Carbonell D., Consul R., Ruiz R. (2015), *Modelling of storage
   tanks with immersed heat exchangers*, Solar Energy 112, 154-162.
   [DOI](https://doi.org/10.1016/j.solener.2014.11.032),
   [manoscritto degli autori](https://upcommons.upc.edu/server/api/core/bitstreams/b41320bc-8984-493f-8486-38d1b0fcb57e/content).
   Copia consultata localmente, non versionata: `verifica/stratificazione/fonti/Cadafalch_2015.pdf`,
   SHA256 `7cc54c3a5b8527d76fa56d4deb5d09530bbcaa2476a86d69b37b4b9d95bec6b3`.
   Sezioni 2.1-2.4 e 3.2: metodo e confronto stratificato.
2. Mather D.W., Hollands K.G.T., Wright J.L. (2002), *Single- and multi-tank
   energy storage for solar heating systems: fundamentals*, Solar Energy 73(1),
   3-13. [DOI](https://doi.org/10.1016/S0038-092X(02)00034-8).
   Discussione degli esperimenti riportata da Cadafalch, sezione 3.2.
3. [EnergyPlus Engineering Reference, Water Thermal Tanks](https://energyplus.readthedocs.io/en/latest/guides/engineering-reference/19.3-water-thermal-tanks-includes-water-heaters.html).
   Conduzione tra nodi e inversion mixing; riferimento di confronto, non
   specifica esatta dell'algoritmo implementato.
