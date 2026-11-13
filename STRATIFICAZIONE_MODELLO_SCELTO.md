# HEATREM — scelta del modello di stratificazione

> Documento storico di analisi CFD. Dopo il chiarimento sull'obiettivo di
> verifiche parametriche veloci, il modello Python implementato e quello
> multinodo descritto in [STRATIFICAZIONE.md](STRATIFICAZIONE.md).
> La raccomandazione 3D seguente riguarda il successivo approfondimento CFD.

Analisi scientifica del 12 novembre 2026. Progetto esaminato nella cartella
`C:\Users\simon\OneDrive\Desktop\Università\Borsa di Ricerca\Script\HEATREM`.
Documento di scelta e specifica fisica: nessuna implementazione del nuovo
modello o validazione di HEATREM è stata eseguita in questa fase.

## 1. Scelta conclusiva e conseguenza sul progetto

Scelgo un **modello ibrido circuito 1D–piscina 3D**, con acqua liquida a proprietà
variabili, moto a basso Mach, bilanci conservativi ai volumi finiti e chiusura
URANS SST k–omega con produzione e dissipazione dovute alla gravità.
La geometria esterna dei tubi è rappresentata esplicitamente. Il circuito resta
monodimensionale e la parete può conservare i due nodi radiali per segmento
dell'attuale modello, dichiarando l'uniformità circonferenziale della sua
temperatura come ipotesi della struttura termica.

Questa scelta è più impegnativa della rete a tre fasce proposta inizialmente:
la piscina diventa un problema CFD URANS. Non è corretto descriverla come una
piccola aggiunta di strati al solver LSODA. Python resta utilizzabile per il
circuito, la preparazione dei casi e l'accoppiamento; per la piscina raccomando
un solutore ai volumi finiti esistente, verificato, anziché costruire da zero
un nuovo codice CFD come parte della modifica a HEATREM.

La scelta del modello fisico non è l'autorizzazione a introdurre una nuova
dipendenza software o a sostituire il solver attuale: il presente incarico è
di analisi. Nessun codice esterno è stato installato per la simulazione.

Le ragioni della scelta sono definite dalla configurazione e dai risultati
che vogliamo ottenere:

- servono velocità e temperature attorno a una sorgente localizzata, non solo
  temperatura media o profilo verticale medio;
- la lunghezza della sorgente in pianta cambia fra le configurazioni;
- non ci sono setti che delimitino percorsi di salita e ritorno;
- il fondo e la superficie sono vicini ai tubi;
- un campo di velocità è necessario anche come base per il futuro trasporto
  delle bolle.

La rete B–A–B rimane una possibile aggregazione dei risultati e un eventuale
modello ridotto successivo. Non la scelgo come modello predittivo finale con
larghezze dei pennacchi e perdite di carico assegnate a priori.

## 2. Configurazione effettivamente considerata

Vasca aperta 2 x 4 m; acqua iniziale 0.30 m; diametro esterno dei tubi 0.0603 m;
luce sotto i tubi 0.05 m; asse a 0.08015 m e cielo a 0.11030 m.
Geometria proposta e disegnata con Python: quattro passaggi sullo stesso piano,
passo fra assi 0.24 m, raggio delle U sull'asse 0.12 m, ingresso e uscita dal
lato corto inferiore. Le lunghezze immerse comprendono gli attacchi interni.

Con a = 0.30 m di attacco per ciascuna estremità e tre curve semicircolari:

    L = 4*ell + 3*pi*R + 2*a

| L immersa [m] | ell fra le curve [m] | Quota y massima dell'asse [m] |
|---:|---:|---:|
| 8 | 1.567257 | 1.987257 |
| 10 | 2.067257 | 2.487257 |
| 12 | 2.567257 | 2.987257 |

I valori derivano dal disegno, non sono risultati di simulazione. La diversa
estensione longitudinale della sorgente rende insufficiente una sola fascia
centrale omogenea per tutti i quattro metri. Una simmetria geometrica non
garantisce inoltre simmetria termica: il fluido interno si raffredda lungo il
percorso. Il dominio iniziale scelto comprende quindi tutta la vasca.

Rapporti geometrici:

    luce_fondo/D = 0.8292
    acqua_sopra_cielo/D = 3.1459
    passo/D = 3.9801

Questi rapporti motivano la rappresentazione dei tubi e delle pareti reali:
né il campo vicino al tubo né quello lontano dalla sorgente possono essere
identificati con un pennacchio libero autosimilare in tutta la piscina.

## 3. Cosa mostrano le fonti pertinenti

### 3.1 Manuali dei codici di sistema

ATHLET 3.5 descrive conservazione di massa ed energia nei volumi e quantità di
moto nei collegamenti; consente reti multidimensionali e strutture termiche
accoppiate. Il manuale distingue espressamente questa rappresentazione da una
descrizione CFD dettagliata degli strati limite. Nel caso PERSEO documenta una
rete a due canali e una a nove canali. Queste informazioni definiscono il
livello di descrizione dei codici, non una correlazione universale di ricircolo.

Fonti ufficiali lette: [Program Overview, §§1.1, 1.3, 1.5](https://user-codes.grs.de/sites/default/files/ATHLET_3.5.0_Overview.pdf);
[Validation Manual 3.5, §5.5.3, pp. 5-103–105](https://www.grs.de/sites/default/files/2026-01/ATHLET_Validation_Manual_0.pdf).

RELAP5/MOD3.2 associa ogni superficie di una struttura termica a un volume
fluido. RELAP5-3D aggiunge un componente multidimensionale: non va confuso con
il solo RELAP5 monodimensionale. Un rapporto ufficiale INL descrive griglie
cartesiane/cilindriche e l'introduzione di termini viscosi nel componente 3D.

Fonti: [RELAP5/MOD3.2, User's Guide, §3.2](https://digital.library.unt.edu/ark:/67531/metadc620502/m1/83/);
[INL/EXT-12-27195, §4](https://inldigitallibrary.inl.gov/content/uploads/50/2026/04/5561096.pdf).
Non ho avuto accesso al testo completo dei manuali recenti RELAP5-3D riservati
ai titolari di licenza; non attribuisco loro formule di chiusura non consultate.

### 3.2 Esperimento con tubo orizzontale e confronto con codice di sistema

Kim et al. (2017) misurano circolazione sopra il riscaldatore e stratificazione
sotto il tubo. Grazevicius e Bousbia-Salah (2023) confrontano quelle misure con
FLUENT e CATHARE-2 3D; il testo completo è stato acquisito e letto. Il modello
CATHARE usa 3600 volumi e porosità per rappresentare il riscaldatore; la CFD usa
SST. Entrambi riproducono il quadro generale, ma conservano errori importanti
vicino all'ebollizione. La rottura della stratificazione viene riportata a
circa 9600 s nei dati, 4400 s in FLUENT e 5600 s in CATHARE. Questo impedisce
di considerare già risolto il problema delle bolle solo scegliendo un codice.

Fonti: [Kim et al., DOI 10.1016/j.anucene.2017.03.036, abstract](https://www.sciencedirect.com/science/article/abs/pii/S0306454917300798);
[Grazevicius e Bousbia-Salah, NET 55, 1555–1562, testo completo](https://gs.elaba.lt/object/elaba:161373475/161373475.pdf).
I numeri qui riportati sono quelli della pubblicazione finale 2023, non del
precedente contributo ETSON, che aveva impostazioni e risultati differenti.

### 3.3 Scelta della turbolenza e della correzione di gravità

Zhang, Lu, Du, Fu e Wu (2015) confrontano modelli RANS e LES con misure su un
sistema IRWST/PRHR con termocoppie e PIV; l'abstract dell'editore raccomanda
SST con risoluzione del sottostrato viscoso. Questo supporta la scelta di SST
per campi di velocità e scambio in acqua attorno a tubi riscaldati. Il testo
integrale non è stato acquisito: non ne assumo coefficienti o geometrie ulteriori.
[DOI 10.1016/j.anucene.2015.04.022](https://www.sciencedirect.com/science/article/abs/pii/S0306454915002224).

Per chiudere il contributo della gravità scelgo la formulazione SGDH pubblicata
da Kelm et al. (2021), equazioni 7–8: include un termine negativo nella
produzione di k in stratificazione stabile e un termine coerente per omega.
La pubblicazione riguarda gas: qui si impiega la chiusura sul gradiente di
densità, mentre proprietà e diffusività dell'acqua sono calcolate separatamente.
Non si trasferiscono proprietà o coefficienti di evaporazione dei gas.
[Testo completo, §2.2.1](https://www.mdpi.com/2311-5521/6/3/100).

La scelta del termine di omega è esplicita perché includere solo la gravità
nella quantità di moto non rappresenta l'effetto della stabilità sulla
turbolenza. Anche il manuale Fluent distingue le opzioni di buoyancy nelle
equazioni di turbolenza.
[Theory Guide, §4.4.4](https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/flu_th/section_xxx_blk_1jb.html).

### 3.4 Perché escludo una chiusura a mixing length costante

I codici multidimensionali ridotti possono impiegare lunghezze di mescolamento
assegnate. Un caso sperimentale di piscina analizzato con MARS mostra che il
valore di default di 0.1 m produce una differenza di temperatura di circa 3 K
contro circa 10 K misurati. La fonte identifica anche diffusione numerica.
Non adotto quindi quel valore come proprietà dell'acqua della nostra piscina.
[Assessment of the MARS Code, §2.2.2](https://onlinelibrary.wiley.com/doi/10.1155/2017/5731420).

### 3.5 Collocazione rispetto a GOTHIC ed EnergyPlus

Harvill, Lane e George (2022) descrivono GOTHIC come strumento ibrido di sistema
e CFD a griglia grossolana, con trasporto 3D e modello a due equazioni per la
turbolenza. Questo mostra che la via intermedia esiste, ma la sua implementazione
contiene comunque chiusure e termini di trasporto da specificare.
[Nuclear Technology 208, 1–26](https://doi.org/10.1080/00295450.2020.1870371).
Ho consultato le sezioni indicizzate dell'editore sulle equazioni e sulla
turbolenza; il PDF completo non è stato acquisito localmente.

EnergyPlus resta un confronto termico ridotto: il suo flusso internodale deriva
dalle connessioni del serbatoio e il mescolamento delle inversioni è separato.
Non lo scelgo per predire il campo di circolazione della piscina.
[Engineering Reference](https://energyplus.readthedocs.io/en/latest/guides/engineering-reference/19.3-water-thermal-tanks-includes-water-heaters.html).

## 4. Equazioni scelte per l'acqua

Variabili medie: densità rho, velocità tridimensionale U, pressione p, entalpia
termica h, energia cinetica turbolenta k_t e frequenza omega. Uso lambda per la
conducibilità termica, per distinguerla da k_t.

### 4.1 Massa e quantità di moto

    d(rho)/dt + div(rho*U) = 0

    d(rho*U)/dt + div(rho*U tensor U)
        = -grad(p) + div(tau_eff) + rho*g

    tau_eff = (mu + mu_t)*(grad(U) + grad(U)^T - (2/3)*div(U)*I)
              - (2/3)*rho*k_t*I

Il contributo isotropo della turbolenza può essere assorbito nella pressione
modificata, purché la convenzione resti coerente. La pressione viene risolta
per soddisfare la continuità; non si impone la stessa pressione ovunque.
La differenza fra gravità e gradiente idrostatico va discretizzata in modo
bilanciato, così che uno stato fermo e stratificato non generi correnti spurie.

Non si aggiungono perdite K sui confini fra volumi. Le resistenze dei tubi e
delle pareti reali emergono dalla soluzione di pressione e sforzi sulla loro
geometria. Questo è il motivo della scelta di risolvere gli ostacoli anziché
usare una porosità scalare con un coefficiente di drag non ancora identificato.

### 4.2 Energia termica

Per il trasporto del calore scelgo l'approssimazione liquida a basso Mach con
entalpia termica riferita alla pressione atmosferica:

    d(rho*h)/dt + div(rho*U*h) = div(lambda_eff*grad(T))

    lambda_eff = lambda + cp*mu_t/Pr_t
    Pr_t = 0.9

Le sorgenti della serpentina sono flussi sulle superfici dei tubi; non si
distribuiscono come una potenza uniforme in tutta la fascia centrale.
La discretizzazione conserva il flusso condiviso fra i volumi. h(T), rho(T),
cp(T), mu(T) e lambda(T) vengono dalle proprietà IAPWS già usate nel progetto.

Questa equazione trascura il lavoro di pressione e il riscaldamento per
dissipazione meccanica: è un'approssimazione dichiarata del modello termico,
non il bilancio totale completo dei codici nucleari. La scala g*H è circa
2.94 J/kg, contro circa 250000 J/kg per riscaldare l'acqua di 60 K. Il termine
meccanico va comunque quantificato a posteriori mediante le velocità calcolate.
Il residuo numerico del bilancio termico non deve essere confuso con l'errore
di questa approssimazione.

### 4.3 Perché non scelgo Boussinesq lineare con proprietà costanti

Le verifiche con le proprietà del progetto danno:

| T [C] | rho [kg/m3] | mu [Pa s] | beta [1/K] |
|---:|---:|---:|---:|
| 20 | 998.2061 | 0.00100160 | 0.00020661 |
| 60 | 983.2106 | 0.00046604 | 0.00052313 |
| 80 | 971.8029 | 0.00035406 | 0.00064166 |

Fra 20 e 80 C la densità cambia del 2.65%, la viscosità di un fattore 2.83 e
beta di un fattore 3.11. Una sola beta e una sola viscosità per tutto il
transitorio altererebbero la spinta e la diffusione viscosa. Le tabelle IAPWS
sono già disponibili: qui conservarle è una scelta pratica oltre che fisica.
Il modello è a bassa velocità con densità termicamente variabile, non una
soluzione delle onde acustiche comprimibili.

## 5. Chiusura della turbolenza

Scelta: SST-2003 k–omega con i coefficienti pubblicati della formulazione,
nessuna taratura sulla massa evaporata. Le due equazioni trasportano k_t e
omega; la viscosità turbolenta è:

    mu_t = rho*a1*k_t / max(a1*omega, S*F2)
    a1 = 0.31

F1 e F2 sono le funzioni di blending del modello SST, non frazioni di volume
acqua assegnate dall'utente. In una realizzazione numerica va fissata una
versione completa del modello: non mescolare coefficienti di SST-1994,
SST-2003 e varianti dei diversi software.

La parte di produzione/dissipazione gravitazionale scelta è:

    P_k,b = -(nu_t/sigma_rho)*(g dot grad(rho))
    P_omega,b = [(gamma1+1)*C3*max(P_k,b,0) - P_k,b]/nu_t

    sigma_rho = 1.0
    gamma1 = 5/9
    C3 = 1

Sono i termini nelle equazioni conservative, come definiti nella fonte Kelm
et al. La loro forma numerica in nu_t -> 0 richiede il limite consistente e le
normali protezioni di positività del solutore, non un nuovo tempo di mixing.
Pr_t e sigma_rho sono coefficienti distinti e restano quelli dichiarati.

Controllo del segno, con z verso l'alto:

- T aumenta salendo: rho diminuisce salendo; g dot grad(rho) > 0;
  P_k,b < 0 e la stratificazione stabile sopprime la turbolenza;
- acqua più calda sotto acqua fredda: il segno si inverte e la turbolenza
  può essere alimentata dal galleggiamento.

Non si taglia a zero P_k,b quando è negativo. Non si aggiunge, sopra questo
modello, il rimescolamento istantaneo degli strati di EnergyPlus.

SST è una chiusura ingegneristica delle fluttuazioni, non una simulazione
diretta di tutti i vortici né una garanzia di transizione laminare–turbolenta
esatta. La scelta si basa sulle grandezze medie d'interesse e sui confronti
in acqua indicati sopra. Una verifica laminare e una sensibilità ai parametri
di inizializzazione della turbolenza fanno parte dei controlli numerici;
non si sceglie il regime da un unico Rayleigh globale.

## 6. Scambio con la serpentina: decisione su Churchill–Chu

Mantengo il modello 1D interno con entalpia, portata e pressione imposte come
oggi. Gnielinski e la gestione della transizione interna restano la chiusura
del fluido dentro il tubo. Non si impone Q = 50 kW sulla piscina: 50 kW è la
potenza del riscaldatore del circuito, mentre Q alla piscina viene dal sistema
accoppiato e dagli accumuli.

Per ogni segmento j della parete:

    C_wi,j*dT_wi,j/dt = Q_in,j - Q_cond,j
    C_wo,j*dT_wo,j/dt = Q_cond,j - Q_out,j

    Q_in,j = h_in,j*A_in,j*(T_secondario,j - T_wi,j)
    Q_cond,j = (T_wi,j - T_wo,j)/R_radiale,j
    Q_out,j = integrale_Aj[-lambda*grad(T) dot n_w->f] dA

La superficie esterna del segmento impone T = T_wo,j all'acqua e U = 0 sul
tubo. Il flusso calcolato nella piscina viene integrato sul segmento e torna
nel bilancio di parete con segno opposto. Con sottostrato risolto, mu_t va a
zero sulla parete e il flusso a contatto usa la conducibilità molecolare.

Quindi **Churchill–Chu non viene applicata ad archi e non è la condizione al
contorno esterna del modello finale**. Resta nel vecchio modello e come
controllo dello scambio integrale di un cilindro isolato. Il nuovo modello
calcola il flusso dalla soluzione dell'acqua, comprese le interazioni con i
passaggi vicini, il fondo e il campo di ricircolo.

La temperatura uniforme lungo la circonferenza della parete è una riduzione
del solido, non un'imposizione di acqua uniforme attorno al tubo. Il confronto
STAR-CCM+ con conduzione completa nel metallo verificherà anche questa ipotesi.
Se il suo effetto è rilevante si estende il solido; non si corregge il risultato
con un h(theta) ottenuto dividendo una correlazione media.

## 7. Superficie libera ed evaporazione

Scelta iniziale: superficie quasi piana, quota H(t) variabile, aria non
discretizzata. Si mantengono le chiusure atmosferiche del progetto, applicate
alle facce della superficie con la temperatura locale T_s. La lunghezza
caratteristica atmosferica resta quella della vasca; non diventa il lato della
cella numerica. La formulazione locale di Shah è un'estensione del modello
empirico della superficie e va documentata come tale.

Per una faccia superficiale:

    j_evap = funzione_Shah(T_s, T_aria, umidita, vento)
    q_uscente = q_conv + q_rad + j_evap*(h_v - h_l,s)

Questo è il flusso termico non advettivo: la massa j_evap porta già con sé
l'entalpia liquida h_l,s nel flusso di massa relativo alla superficie. Nel
bilancio complessivo l'energia uscente è j_evap*h_v. Non si somma due volte
il calore latente.

Con normale uscente dal liquido e velocità della superficie U_s:

    rho*(U-U_s) dot n = j_evap
    dM_pool/dt = -integrale_superficie(j_evap) dA
    integrale_pool(1) dV = somma_i(M_i/rho_i)
    somma_i(M_i/rho_i) + V_tubo_immerso = A_pool*H

La discretizzazione a superficie mobile deve rispettare la conservazione
geometrica. Non imporre U dot n = 0 su un dominio fisso e sottrarre intanto
massa senza aggiornare volume, densità e livello.

Il primo caso scelto è quello attuale a vento nullo: superficie senza sforzo
tangenziale esterno. Il parametro di vento atmosferico resta disponibile nel
modello termico esistente; una previsione idraulica con vento significativo
richiede anche la corrispondente tensione tangenziale acqua–aria.

Per una velocità solo illustrativa di 0.1 m/s, Fr = 0.058 e U^2/(2g) = 0.51 mm.
Questo sostiene l'esame dell'approssimazione piana, ma non è una previsione
della velocità. Fr e deformazione dinamica saranno controllati sui risultati.
Non scelgo VOF aria–acqua per il primo modello, perché la forma delle onde
non è la grandezza di interesse e la recessione evaporativa può essere
rappresentata con una superficie mobile conservativa.

Il campo di validità Shah del codice, 7.1–94.2 C, deve essere controllato su
ogni faccia, non sulla sola temperatura media della piscina.

## 8. Confine monofase e successivo studio delle bolle

Il modello scelto qui descrive la stratificazione e il ricircolo del liquido
prima che la produzione di vapore alla parete richieda un trattamento bifase.
Bergles–Rohsenow rimane un indicatore locale di ONB. Il superamento dell'ONB
segnala il limite del caso monofase; non si continua a dichiarare il campo
idraulico completo semplicemente mantenendo la correlazione PRHR.

Nel modello attuale la comparsa di ONB avveniva già durante le otto ore. Di
conseguenza questa analisi non autorizza a presentare un futuro confronto di
tutte le otto ore come previsione bifase validata. Prima si confrontano i casi
monofase e poi si implementa la fisica delle bolle.

L'estensione necessaria è un modello di vapore disperso con produzione alla
parete, condensazione nel liquido sottoraffreddato, trascinamento, velocità
relativa e scambio di quantità di moto. Non si ricava la produzione di bolle
dividendo per h_fg la differenza fra potenza PRHR e convezione naturale.
Le evidenze sperimentali sul breakup sopra citate rendono questa separazione
necessaria per interpretare correttamente la stratificazione inferiore.

## 9. Metodo numerico e verifiche richieste

Scelta numerica: volumi finiti 3D, pressione e continuità accoppiate in modo
implicito/semi-implicito; advezione limitata di ordine almeno secondo dove la
soluzione è regolare; flussi condivisi alle facce; discretizzazione di gravità
bilanciata. Lo schema upwind del primo ordine serve come confronto numerico,
non come unica verifica del profilo di stratificazione.

La mesh rappresenta tubi, curve e luce da fondo. Scelgo integrazione fino alla
parete per il caso di riferimento, con y+ dell'ordine di uno, strati di celle
normali e raffinamento nei 5 cm inferiori e nella regione sovrastante i tubi.
Il primo spessore di cella non viene fissato come costante universale: si
determina dalla soluzione e si verifica con y+ e convergenza del flusso termico.
Le tre reti devono differire in modo controllato; un semplice numero di
strati verticali non è un criterio sufficiente per questo modello.

L'accoppiamento termico con Python va iterato nel passo: temperatura del
circuito -> flusso interno -> temperatura di parete -> flusso esterno ->
aggiornamento di circuito e parete. Una singola iterazione esplicita non è
assunta convergente per definizione. Conservare e verificare la medesima Q_out
sui due lati dell'interfaccia.

Controlli, prima dei confronti tra serpentine:

1. Equilibrio idrostatico, anche con stratificazione stabile: correnti spurie
   e residui di continuità devono diminuire con la convergenza numerica.
2. Advezione di un profilo termico e diffusione pura: quantificare la diffusione
   numerica e controllare flussi interni uguali e opposti.
3. Caso canonico di cilindro orizzontale, senza confinamento significativo:
   confrontare potenza integrale con Churchill–Chu nel suo campo di validità.
4. Caso sperimentale con tubo orizzontale: profili e velocità, separando i
   risultati prima dell'ONB da quelli che richiedono le bolle.
5. Tre mesh, raffinamento temporale e tolleranza di accoppiamento: temperatura
   superficiale, potenza scambiata e stratificazione devono convergere.
6. Bilanci globali: circuito + parete + acqua, massa evaporata ed energia
   uscente. Quantificare separatamente l'approssimazione dei termini meccanici.

Nessuno di questi test di simulazione è stato eseguito in questa fase di
studio. Sono stati verificati la geometria dello schema, i conti dimensionali
IAPWS, i segni del termine di gravità e la struttura dei bilanci proposti.

## 10. Cosa confrontare fra L = 8, 10 e 12 m

Stesse chiusure, stessa potenza del riscaldatore, stesso stato iniziale, stessa
qualità della mesh e stessi criteri di convergenza. La geometria degli ostacoli
e la superficie termica variano insieme secondo la famiglia scelta.

Registrare T(x,y,z,t), media per quota, profili sotto i tubi e oltre le curve,
temperatura della superficie, flussi verticali e laterali, Q della serpentina,
temperatura di parete e secondario, massa evaporata e livello. Non inferire
una migliore previsione della stratificazione dal solo accordo sulla massa
evaporata.

Il confronto STAR-CCM+ mantiene geometria e condizioni al contorno. Prima si
confronta la stessa fisica monofase; poi si varia la rappresentazione del
metallo e si affronta il modello bifase. Usare gli stessi volumi di media e
le stesse sezioni di flusso nei due strumenti. Il confronto tra codici è una
verifica incrociata; la validazione fisica viene dal confronto sperimentale.

La complessità maggiore rispetto al semplice Python è un risultato della
scelta scientifica: se si vogliono determinare ricircolo e scambio senza
coefficienti geometrici tarati per una rete molto ridotta, occorre risolvere
più spazio e più equazioni. Non prometto tempi di calcolo prima di un caso
pilota e non presento questa proposta come una replica validata di ATHLET.
