# HEATREM — Indagine scientifica sull'ONB

Data: 9 novembre 2026. Codice esaminato: `debug-lsoda`, commit `12454af3db011eecbb22f204d303ae698b02dbdc`. Nessuna equazione fisica, correlazione, soglia o commutazione è stata modificata. Questo documento distingue **fonte**, **deduzione matematica** e **valutazione per HEATREM**. I risultati numerici sono nel rapporto separato `VERIFICA_NUMERICA_COMPLETA.md`.

## 1. Raccomandazione e livello di evidenza

**Oggi manterrei il modello attuale come riferimento provvisorio per gli studi integrali HEATREM. Non lo considererei una previsione validata dell'innesco.** Non ho trovato evidenze sperimentali pertinenti sufficienti per dichiarare superiore una specifica formulazione continua sulla nostra serpentina. Un raccordo scelto soltanto per far lavorare meglio il risolutore non risolverebbe questa carenza.

Se si decide di sviluppare il modello dell'innesco, sceglierei una transizione continua con contributo nucleato nullo alla soglia, vincolata a dati di **pool boiling sottoraffreddato su tubo immerso e superficie rappresentativi**. La sottrazione del contributo di boiling alla temperatura ONB usata da TRACE costituisce un precedente pubblicato concreto; sostituirvi la nostra convezione naturale e Rohsenow sarebbe però **un adattamento da validare**, non una correlazione già pubblicata e validata per HEATREM. Non raccomando di copiare integralmente una legge di flow boiling.

Questa scelta separa due decisioni: conservare una base confrontabile adesso; scegliere in seguito una legge dell'innesco sulla base di misure. Non è una dimostrazione che lo switch attuale sia fisicamente corretto.

## 2. Quale formula è effettivamente implementata

Nel codice `boiling.py`, a pressione esterna locale e temperatura piscina fissate:

\[
q''_{NC}=h_{NC}(T_w,T_b)(T_w-T_b),\qquad
q''_{sat,NC}=h_{NC}(T_w,T_b)(T_w-T_{sat}),
\]

\[
q''_{NB}=\mu_l h_{fg}\sqrt{\frac{g(\rho_l-\rho_v)}{\sigma}}
\left[\frac{c_{p,l}(T_w-T_{sat})_+}
{C_{sf}h_{fg}Pr_l^{n}}\right]^3.
\]

\[
q''(T_w)=
\begin{cases}
q''_{NC},&T_w<T_{ONB},\\
\sqrt{(q''_{NC})^2+(q''_{NB}-q''_{sat,NC})^2},&T_w\geq T_{ONB}.
\end{cases}
\]

Qui `q_sat,NC` **non** è una nuova valutazione Churchill–Chu con il bulk posto a saturazione: usa lo stesso `h` calcolato al film fra parete e piscina sottoraffreddata. Le proprietà di Rohsenow sono invece quelle del liquido saturo alla pressione locale. Questa distinzione conta quando si confrontano formule apparentemente identiche.

La soglia si ricava dall'intersezione fra la convezione naturale e la legge di incipienza:

\[
T_{ONB}-T_{sat}=0.556
\left[\frac{556.3\,q''_{NC}(T_{ONB},T_b)}{p^{1.156}}\right]^{0.3538p^{0.0234}},
\quad p\,[Pa],\ q''\,[W/m^2].
\]

I coefficienti sono dimensionali: cambiare l'unità di pressione senza trasformarli cambia la correlazione. Gli 80 bar configurati sono la pressione del **fluido interno**, non la pressione da usare per l'ONB esterno.

## 3. Provenienza: cosa si può attribuire agli autori

**Fonte primaria direttamente verificata:** Liu et al. (2022), §2, Eq. (4)–(9), pubblicano esattamente la quadratura e le definizioni sopra; attribuiscono il modello sottoraffreddato al loro riferimento [24], Bergles–Rohsenow (1964). Impiegano McAdams per la convezione naturale; HEATREM usa Churchill–Chu sul cilindro orizzontale. Il confronto complessivo con ROSA riporta sottostima della potenza di circa 7% e massimo scarto delle temperature di 7,4%. Sono scarti del modello completo, non intervalli di confidenza della sola Eq. (5). Non viene fornita una stima statistica indipendente dell'incertezza della quadratura. [Liu et al., 2022](https://www.nst.sinap.ac.cn/article/id/985), [DOI](https://doi.org/10.1007/s41365-022-01083-1).

**Limite della ricostruzione storica:** il rinvio bibliografico del 2022 non prova, da solo, che la particolare formula con `q_sat,NC` sia stata introdotta nel 1964 per pool boiling. L'abstract originale di Bergles–Rohsenow riguarda *forced-convection surface boiling* e avverte che una curva di flow boiling non può essere fondata soltanto su dati di pool boiling saturo. Il rapporto MIT del 1962 documenta studi sperimentali e analitici in piccoli tubi. Il suo PDF e il testo integrale ASME non sono stati accessibili durante questa indagine: rispettivamente risposta 429 e 403. **Non attribuisco quindi agli autori del 1964 una derivazione della specifica Eq. (5) PRHR che non ho potuto controllare.** [Bergles–Rohsenow, DOI originale](https://doi.org/10.1115/1.3688697), [rapporto primario MIT 8767-21](https://dspace.mit.edu/entities/publication/7f7b26df-abbb-4d63-981d-509f6b38fe05).

Rohsenow sviluppò la correlazione di pool boiling nel rapporto MIT 6627-5 del 1951, pubblicato nel 1952. Il parametro `Csf` dipende dall'accoppiamento superficie–fluido; la legge usa proprietà alla saturazione. Questo lavoro è l'origine della legge nucleata, **non una prova dell'origine della specifica quadratura PRHR**. [Rohsenow, rapporto originale](https://dspace.mit.edu/entities/publication/faf41c6d-841c-4f95-9967-81b5b0f1cb1a).

La forma generale asintotica `Y=(1+Z^m)^(1/m)` è documentata da Churchill–Usagi (1972): l'esponente è scelto attraverso il confronto con i dati. È un precedente metodologico per combinare limiti, non la dimostrazione che Liu abbia derivato la propria Eq. (5) da quel lavoro. [Churchill–Usagi, AIChE J. 18, 1121–1128](https://doi.org/10.1002/aic.690180606).

## 4. Interpretazione fisica e matematica della quadratura

Le considerazioni seguenti sono **deduzioni dalla formula**, non spiegazioni testualmente attribuite a Liu o a Bergles–Rohsenow.

In un bagno sottoraffreddato possono coesistere trasporto sensibile dovuto alla convezione e trasferimento associato alla nascita, crescita e condensazione delle bolle. Il bulk non deve essere saturo perché una cavità sulla parete possa generare vapore. Questo motiva l'esistenza di più meccanismi, ma non determina una particolare operazione algebrica fra i loro flussi.

La sottrazione `qNB-q_sat,NC` può essere letta come rimozione di una quota convettiva già rappresentata nella curva nucleata, per limitare un doppio conteggio. Tuttavia la formula non partiziona aree, tempi o massa evaporata e non contiene un bilancio microscopico che imponga quella sottrazione. Non è una correzione di energia latente perduta dalla piscina.

Ponendo `A=qNC>0` e `B=qNB-q_sat,NC`, si ha:

\[
q_{sub}=\sqrt{A^2+B^2},\qquad
q_{sub}-A=\frac{B^2}{\sqrt{A^2+B^2}+A}.
\]

Quando `|B|<<A`, l'incremento è circa `B²/(2A)`; quando `|B|>>A` domina `|B|`. La quadratura produce un passaggio fra contributi dominanti e un incremento più piccolo della somma lineare quando entrambi sono positivi. **I flussi non sono vettori ortogonali**: la conservazione dell'energia non giustifica l'esponente 2. Non si tratta nemmeno della somma in quadratura di due incertezze indipendenti.

Vi sono due limiti da tenere presenti:

1. Il segno di `B` viene perso. Anche se `qNB<q_sat,NC`, la formula aumenta lo scambio rispetto alla convezione naturale. Non si può interpretare sempre `B` come contributo nucleato positivo.
2. Per `Tb→Tsat`, `qNC→q_sat,NC=A`: si ottiene `sqrt(A²+(qNB-A)²)`, che in generale non coincide con `qNB`. La formula da sola non garantisce il raccordo al boiling saturo. HEATREM si arresta prima di quel regime.

La separazione dei meccanismi ha quindi una motivazione fisica; le leggi dei singoli termini sono correlazioni semiempiriche; sottrazione e quadratura costituiscono una chiusura fenomenologica. Non è disponibile una derivazione da primi principi dell'intera formula.

## 5. Perché il modello HEATREM salta all'ONB

**Deduzione esatta:** la continuità alla soglia richiede

\[
q''_{NB}(T_{ONB})=q''_{sat,NC}(T_{ONB}).
\]

La relazione Bergles–Rohsenow vincola invece `qNC` al surriscaldamento di incipienza. Non impone l'uguaglianza sopra alla legge Rohsenow scelta con `Csf=0.013`. Le due condizioni sono indipendenti: conoscere una temperatura di innesco non determina automaticamente l'ampiezza della curva di boiling sviluppato.

Perciò

\[
\Delta q''_{ONB}=\sqrt{(q''_{NC,ONB})^2+
(q''_{NB,ONB}-q''_{sat,NC,ONB})^2}-q''_{NC,ONB}\geq0.
\]

**Calcolo sul codice invariato:** nei campioni diagnostici dei casi 8/12 m, il salto relativo arriva a circa 0,336%. Vicino alla fine delle corse nominali, con `Tb≈82.12 °C` e `p≈102.575 kPa`, si trovano `TONB≈102.694 °C`, `qNC≈25.61 kW/m²`, `qNB≈1.891 kW/m²`, `q_sat,NC≈2.957 kW/m²`: il salto è circa **22,19 W/m² (0,0866%)**, nonostante la differenza dentro il quadrato sia negativa. Questi sono campioni temporali, non massimi continui dimostrati. Dati: `verification_results/onb_law.json`; riproduzione: `python diagnosi_onb.py`.

Se `Qcond` cade fra le due potenze esterne alla soglia, la RHS della parete esterna è positiva sotto e negativa sopra. I due rami spingono verso la stessa superficie di commutazione: passi piccoli e cambi di regime ripetuti sono allora una conseguenza del modello discontinuo. LSODA può fornire risultati integrali stabili, ma non trasforma questa commutazione in un modello di popolazione di bolle. Non si attribuisce alle frequenze calcolate un significato sperimentale.

Un salto di temperatura o isteresi può esistere fisicamente in un esperimento di innesco; **non segue che il salto specifico costruito da queste due correlazioni sia quello fisico**. Servono condizioni di controllo del riscaldamento, storia termica e caratterizzazione della superficie.

## 6. Cosa fanno i codici termoidraulici

### TRACE V5.0 — raccordo pubblicato e direttamente verificato

Il manuale NRC, capitolo 6, pp. 267–278, usa Basu per l'ONB e Gorenflo per il pool boiling. Per eliminare il salto della combinazione a potenza adotta l'approccio di Bjorge–Hall–Rohsenow (1982):

\[
q''=\left[(q''_{FC})^3+(q''_{PB}(T_w)-q''_{BI})^3\right]^{1/3},
\qquad q''_{BI}=q''_{PB}(T_{ONB}),\quad T_w\geq T_{ONB}.
\]

Sotto ONB resta la convezione. Il contributo aggiuntivo si annulla alla soglia. Il testo affronta espressamente la continuità, Eq. (6-70)–(6-71), e tratta pool e flow boiling; i dati dei singoli sottovettori non equivalgono a validazione della nostra geometria. [Manuale NRC originale](https://www.nrc.gov/docs/ML1200/ML120060218.pdf), [copia del PDF consultata, pp. 276–277](https://manuals.plus/m/85435df8047aef988ce51ceac1024752efd0c8a97ab455b250001eb72b87753e.pdf), [Bjorge et al., IJHMT 25, 753–757](https://doi.org/10.1016/0017-9310(82)90087-4).

**Valutazione HEATREM:** è un esempio concreto di raccordo ancorato all'ONB, diverso dalla sottrazione `hNC*(Tw-Tsat)` usata qui. La continuità è verificabile algebricamente; la superiorità fisica per il nostro bagno non lo è. La formula appena riportata descrive il raccordo, non l'intero pacchetto di chiusure TRACE.

### RELAP5/MOD3.2 — distinguere geometrie e transizioni

Il manuale NUREG/CR-5535, vol. IV, §4.2.3, descrive la combinazione Chen e modifiche per evitare discontinuità: ad esempio raccorda il fattore `F` fra sottoraffreddamento 0 e 5 K e corregge il valore limite di `S`. Sono modifiche esplicite, ma riguardano anche il passaggio sottoraffreddato/saturo: **non dimostrano da sole continuità a ogni ONB**. Il vol. I distingue `PREDNB` dalle leggi per l'esterno di fasci orizzontali (`PREBUN`). Non è corretto chiamare l'intero RELAP5 una singola correlazione Chen per qualsiasi tubo immerso. [Manuale primario, p. 4-76](https://digital.library.unt.edu/ark:/67531/metadc622908/m1/137/), [p. 4-78](https://digital.library.unt.edu/ark:/67531/metadc622908/m1/139/), [vol. I, sezione 3.3.10](https://device.report/m/64923f3e8c95d7f7298a1a852e84aee839b715e7874c6f81182683b920640fff.pdf).

**Valutazione HEATREM:** un raccordo numerico dichiarato è pratica documentata; non trasferisce il relativo campo di validità da un canale riscaldato all'esterno di una serpentina.

### CATHARE — verifica della fonte e limite documentale

La documentazione primaria CEA conferma convezione naturale/forzata, boiling sottoraffreddato/saturo e chiusure validate su prove a effetti separati; Bestion (1990) descrive la costruzione sperimentale delle leggi di chiusura. [CEA, Physical Models](https://cathare.cea.fr/Pages/CATHARE/Models.aspx), [Bestion, NED 124, 229–245](https://doi.org/10.1016/0029-5493(90)90294-8).

**Non ho potuto verificare sul manuale fisico primario completo di una versione CATHARE la formula esatta del raccordo ONB.** Descrizioni accademiche secondarie reperite indicano Bowring modificato per rimuovere discontinuità, ma non le assumo come prova della legge effettiva di tutte le versioni. Non attribuisco a CATHARE una rampa, una larghezza di raccordo o una garanzia generale di continuità non controllate. Questo resta un punto documentale aperto: occorre il manuale delle leggi fisiche della versione interessata, non soltanto la descrizione pubblica.

Per tutti e tre i codici, scambio alla parete, generazione di vapore e condensazione nel liquido sono problemi distinti. Una legge del flusso non autorizza a trasformare tutta la potenza nucleata in perdita di massa dalla superficie libera della piscina HEATREM.

## 7. Pertinenza delle evidenze sperimentali a HEATREM

### Evidenza esterna relativamente vicina

Liu et al. (2017) sperimentano un tubo a C in inox 304, diametro 19,05 mm, in acqua distillata a pressione atmosferica. Riportano incertezze di misura ±0,42 °C sulla parete e ±5,52% sulla potenza. Il fit Rohsenow saturo ha errore medio circa 8,37%; la formula additiva sottoraffreddata è confrontata con dati locali e poi modificata mediante coefficienti di fit. La forte stratificazione osservata e la geometria differiscono dalla piscina 0D. **Non è un test diretto della quadratura 2022 né del salto ONB HEATREM.** [Studio sperimentale primario, §§2–4](https://doi.org/10.1155/2017/3497103).

Un esperimento su canale di reattore di ricerca trova che l'ossidazione sposta l'incipienza rispetto alla superficie nominale; sostiene l'importanza della superficie, non l'applicabilità diretta del canale al nostro bagno. [Forrest et al., 2016, DOI 10.1115/1.4031503, scheda degli autori Sandia](https://www.sandia.gov/research/publications/details/effect-of-surface-oxidation-on-the-onset-of-nucleate-boiling-in-a-materials-2016-04-01/).

### Confronto con la configurazione implementata

| Aspetto | HEATREM configurato | Conseguenza della comparazione |
|---|---|---|
| Lato esterno | Acqua atmosferica + battente, circa 0,103 MPa | Pertinenti studi a bassa pressione; non usare gli 8 MPa interni |
| Geometria | Tubo Do 60,3 mm, Di 52,5 mm; lunghezze 8/10/12 m | Diametro molto maggiore del tubo sperimentale 2017 |
| Piscina | 2 × 4 m, livello iniziale 0,28 m, fondo tubo a 0,05 m | Bagno poco profondo; fondo e superficie libera possono influire |
| Temperatura bulk | 20 °C iniziali; circa 82,126 °C a 8 h nei casi 8/12 m | Sottoraffreddamento circa 80→18 K; ONB e boiling sviluppato non intercambiabili |
| Parete esterna | Massimi campionati nominali circa 108,22 e 107,61 °C | Surriscaldamenti modesti, rilevante la regione parzialmente sviluppata |
| Pressione/portata interne | 80 bar assoluti / 0,10 kg/s imposti | Determinano il riscaldamento della parete, non il tipo di boiling esterno |
| Superficie | Inox ipotizzato, `Csf=0.013`, `n=1` | Finitura, ossido, cavità e bagnabilità non misurati |
| Passate | Modello di cilindro isolato; disposizione reale non esplicitata | Nessuna correzione validata per interazione fra passate |
| Piscina 0D | Un'unica temperatura | Non risolve stratificazione, pennacchi, ricircolo o condensazione locale |

**Principali incertezze, valutazione:** superficie e `Csf`; correlazione ONB trasferita dal flow boiling; campo della convezione naturale in bagno confinato; uniformità della temperatura del bagno; orientamento e interazioni fra passate. Il dato mancante è soprattutto il comportamento locale vicino all'innesco, non la precisione IAPWS.

Dalla dipendenza `qNB∝Csf^-3`, una variazione di `Csf` del +10% produce circa -24,9% sul termine Rohsenow; -10% produce circa +37,2%, a surriscaldamento fissato. Non sono variazioni uguali della potenza totale della serpentina, che dipende dalle altre resistenze e dagli stati. Analogamente, `qNB∝ΔTsat³`: l'errore relativo locale è circa `3 δΔT/ΔT`. Una temperatura parete poco accurata vicino a saturazione può dominare l'incertezza della curva nucleata.

Gli scarti del 7–8% di studi PRHR non sono una fascia di errore trasferibile automaticamente a HEATREM. Non è stata trovata una base per assegnare qui un intervallo globale affidabile del tipo «±10%».

## 8. Alternative documentate e limiti

Le espressioni di seguito identificano le famiglie e il raccordo rilevante; non sostituiscono le chiusure accessorie dei lavori citati. Nessuna è stata implementata.

### 8.1 Conservare PRHR + Rohsenow + ONB netto

Espressione: §2. Fondamento: combinazione fenomenologica di convezione e pool boiling. Evidenza: modello PRHR 2022 e confronto ROSA, non validazione dedicata alla serpentina. Continuità: manca salvo coincidenza dei due termini alla soglia (§5). Vantaggi HEATREM: base già verificata, semplice, pertinente come famiglia di meccanismi esterni. Limiti: trasferimento geometrico, innesco e superficie non calibrati. È l'opzione provvisoria raccomandata oggi.

### 8.2 Sovrapposizione additiva di pool boiling

\[
q''=h_n(T_w-T_b)+h_b(T_w-T_{sat})=q''_{NC}+q''_{NB}.
\]

Riferimento: Rohsenow–Choi (1961), ripreso e sperimentato da Liu et al. (2017), Eq. (6). Variante di fit pubblicata nello stesso studio: `qsub=C1 qb+C2 qn`, Eq. (7)–(9). I coefficienti numerici e il campo completo di quest'ultima non sono stati leggibili nelle equazioni del testo web consultato; **non li invento né presento la variante come pronta all'uso**. Fondamento: sovrapposizione/fit. Limite HEATREM: nessun raccordo garantito a un ONB finito; potenziale doppio conteggio. La continuità a `Tw=Tsat` non garantisce continuità a `Tw=TONB>Tsat`. [Liu et al., 2017](https://doi.org/10.1155/2017/3497103).

### 8.3 Raccordo continuo Bjorge/TRACE con Gorenflo

Espressione del raccordo: §6. Curva pool boiling Gorenflo, manuale Eq. (6-68)–(6-74):

\[
h_{PB}=h_0F_p\left(q''_{PB}/q''_0\right)^a
\left(R_p/R_{p0}\right)^{0.133},\qquad q''_{PB}=h_{PB}(T_w-T_{sat}).
\]

`Fp` e `a` dipendono dalla pressione ridotta; la rugosità entra esplicitamente. Fondamento empirico, forma a stato di riferimento. Continuità alla soglia ottenuta dal **raccordo**, non da Gorenflo da sola. Limite: la validazione del pacchetto per sistemi termoidraulici non copre automaticamente il nostro bagno basso. Non sostituire `qBI=qPB(TONB)` con `hNC*(Tw-Tsat)`: sono quantità diverse.

### 8.4 Chen per flow boiling

\[
q''=F h_l(T_w-T_b)+S h_{FZ}(T_w-T_{sat}),
\]

con `F` di amplificazione convettiva e `S` di soppressione nucleata; `hFZ` è il termine Forster–Zuber. Riferimento: Chen (1966), *Ind. Eng. Chem. Process Des. Dev.* 5, 322–329; implementazioni e limiti nel manuale RELAP5 citato. Fondamento semiempirico, con contributi macroscopico e nucleato. Campo originale: fluidi saturi in moto convettivo; estensioni sottoraffreddate richiedono le proprie prescrizioni. Evidenze: dati di flow boiling, non prova su serpentina immersa. Continuità: non garantita se attivato bruscamente a `TONB>Tsat`. [Chen, fonte primaria](https://doi.org/10.1021/i260019a023).

### 8.5 Liu–Winterton, forma asintotica

\[
h_{tp}=\left[(Fh_{lo})^2+(Sh_{nb})^2\right]^{1/2}.
\]

Riferimento: Z. Liu e R.H.S. Winterton (1991), *IJHMT* 34, 2759–2766. È una correlazione per flow boiling saturo/sottoraffreddato in tubi e anuli, con termine nucleato esplicito e correzione convettiva basata anche su Prandtl. Il testo primario integrale non era accessibile; non assegno range numerici o errori da articoli raccomandati automaticamente dalla pagina dell'editore. Continuità interna della combinazione non significa continuità con una soglia ONB esterna aggiunta. Non pertinente come sostituzione diretta della convezione naturale del bagno. [Fonte primaria](https://doi.org/10.1016/0017-9310(91)90234-6).

### 8.6 Partizione meccanicistica del flusso

\[
q''=q''_{conv}+q''_{quench}+q''_{evap},\qquad
q''_{evap}=N_a f\,\frac{\pi d_d^3}{6}\rho_v h_{fg}.
\]

Podowski–Podowski (2009), Eq. (20)–(25), combinano convezione nelle aree non interessate dalle bolle, quenching e vaporizzazione. Servono densità dei siti, diametro di distacco, frequenza e tempi di attesa. Il lavoro confronta parametri e flusso evaporativo con misure di canale, fra cui sottoraffreddamenti 5–15 K. Fondamento più meccanicistico, con chiusure empiriche. Continuità solo se siti/aree/contributi si attivano coerentemente: non è automatica applicando uno switch finito. Limiti HEATREM: molti dati aggiuntivi, campo di moto assente nel 0D, adattamento al pool da validare. [Fonte primaria](https://doi.org/10.1155/2009/387020).

### 8.7 Raccordo progressivo progettato per HEATREM

Una forma `q=(1-w)qNC+w qPRHR`, con `w` continua da 0 a 1, descrive matematicamente una possibile regolarizzazione. **Non è qui una correlazione pubblicata**, non ha una larghezza in kelvin scientificamente determinata e non viene raccomandata come nuova legge fisica. Può essere usata in futuro per una sensibilità dichiarata, dopo approvazione; una rampa arbitraria rischia di scambiare la comodità numerica per informazione sperimentale.

## 9. Decisione comparata

| Opzione | Validità fisica ed evidenze per HEATREM | Continuità/robustezza | Scelta |
|---|---|---|---|
| Attuale PRHR netto | Famiglia esterna pertinente; superficie e innesco non validati | Salto e commutazioni; risultati integrali verificabili con LSODA | Mantenere come riferimento provvisorio |
| Rampa progressiva arbitraria | Nessuna nuova evidenza; introduce una larghezza libera | Miglioramento numerico plausibile | Non adottare come legge predittiva |
| Bjorge/TRACE continuo | Precedente pubblicato, ma trasferimento al bagno da dimostrare | Ancoraggio esatto alla soglia | Primo candidato da confrontare dopo autorizzazione e dati |
| Chen/Liu–Winterton diretti | Flow boiling, geometria esterna diversa | Continuità ONB non automatica | Non preferiti per questa sostituzione |
| Partizione meccanicistica | Descrive più processi ma richiede più informazioni | Dipende dalle chiusure di attivazione | Passo futuro se servono bolle/stratificazione |

La mia preferenza per un futuro raccordo ancorato alla soglia dipende dalla sua coerenza di limite e dalla verificabilità, **non da una superiorità sperimentale oggi dimostrata per HEATREM**. La prova numerica non sceglie la fisica.

## 10. Verifiche mancanti prima di cambiare modello

1. Materiale, finitura, ossido, rugosità, bagnabilità e storia di degasaggio del tubo reale; configurazione e passo delle passate.
2. Curve locali `q''–Tw` in riscaldamento e raffreddamento, con misure vicino all'ONB, a pressioni e sottoraffreddamenti rappresentativi. Separare incertezza di misura da dispersione del modello.
3. Profili verticali della piscina e verifica dell'ipotesi 0D; distinguere boiling locale da evaporazione superficiale e da trasporto di vapore verso la superficie.
4. Confronto a parametri comuni fra legge attuale, raccordo ancorato e dati; identificare `Csf` su dati separati da quelli usati per la verifica finale.
5. Test numerici delle candidate sulla parete dinamica con bilanci locali, non soltanto potenza totale o aspetto dei profili.
6. Per completare la provenienza storica: testo integrale Bergles–Rohsenow 1964 e manuale fisico CATHARE della versione scelta. Il rinvio bibliografico del 2022 e descrizioni secondarie non bastano a chiudere quei due punti.

**Conclusione scientifica:** non è stata identificata una formulazione pubblicata chiaramente superiore e già validata per la nostra configurazione. Mantengo quindi oggi il riferimento attuale, dichiarandone i limiti. Per lo sviluppo sceglierei un raccordo continuo ancorato a ONB e calibrato sul pool, senza chiamare «correlazione di letteratura per HEATREM» un adattamento non ancora verificato. Nessuna di queste proposte è stata implementata.
