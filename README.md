# HEATREM — Secondario transitorio 1D + piscina 0D + ONB sottoraffreddato

**Versione 1.2 — parete della sola serpentina con inerzia termica.**

La modifica richiesta è circoscritta: **non si impone più `Q_fluido = Q_piscina` su ogni cella della serpentina**. Il metallo accumula/cede energia nel tempo. L'errore precedente `SALTO_ONB_SENZA_RADICE` non viene più generato perché la radice algebrica della parete è stata eliminata; il passaggio ONB **non** è stato raccordato o smussato. Non sono state cambiate le correlazioni della v1.1.

> Modello di ricerca **ridotto**, non validato sulla geometria/superficie HEATREM. Non verifica la circolazione naturale, non risolve la pressione dinamica né la conservazione di massa con EOS nel secondario, non trasporta bolle nella piscina e **non** simula boiling saturo. Se la discontinuità ONB genera oscillazioni numeriche, la parete dinamica da sola non garantisce una soluzione fisica: effettuare analisi di convergenza e discutere il modello.

## Avvio

1. Estrarre la cartella `HEATREM_Boiling` contenuta nello ZIP.
2. Installare una volta le librerie: `python -m pip install -r requirements.txt`.
3. Aprire `config.py` e modificare gli input persistenti.
4. Doppio clic su `avvia_windows.bat` (oppure avvio di `avvia.py` da IDE). Non servono parametri a riga di comando.
5. Aprire PNG e CSV in `results/`.

Test: `python -m pytest -q` (richiede pytest, già in requirements).

## Nuovo modello delle pareti — **solo serpentina immersa**

Ogni cella di lunghezza `dx` ha due temperature come variabili di stato:
- `Tw_i(x,t)` sulla superficie interna;
- `Tw_o(x,t)` sulla superficie esterna.

La resistenza radiale del cilindro è mantenuta. Si aggiunge l'energia accumulata in due metà di capacità termica, senza conduzione assiale:

```text
Q_fluido,i = hi * pi * Di * dx * (Tf - Tw_i)
Q_cond,i   = 2*pi*k_wall*dx/ln(Do/Di) * (Tw_i - Tw_o)
Q_pool,i   = pi * Do * dx * q_ext''(Tw_o, Tpool, p_esterno)

C_half,i * dTw_i/dt = Q_fluido,i - Q_cond,i
C_half,i * dTw_o/dt = Q_cond,i - Q_pool,i

C_half,i = 1/2 * rho_metal * cp_metal * pi/4*(Do**2-Di**2)*dx
```

Il circuito sottrae dal fluido `Q_fluido,i` e la piscina riceve `Q_pool,i`. Sono intenzionalmente **diversi durante il transitorio**; la differenza è l'accumulo di energia nella parete. In condizioni stazionarie i tre flussi si eguagliano automaticamente, preservando il coefficiente convettivo interno, la resistenza conduttiva completa e la legge esterna originale. Non esiste più un bilancio algebrico che imponga una radice continua all'ONB.

**Nuovi parametri, dichiaratamente ipotetici, in `config.py`:**
- `densita_parete_kg_m3 = 7850.0` (da sostituire con dato reale dell'acciaio);
- `cp_parete_J_kgK = 500.0` (calore specifico medio ipotizzato, costante);
- `temperatura_iniziale_parete_C = None` (assume inizialmente la temperatura della piscina, perché la serpentina è immersa; può essere impostata esplicitamente);
- `atol_parete_K = 1e-4` (sola tolleranza numerica dell'integratore).

La parete delle **tubazioni esterne**, il metallo dello scambiatore a piastre e gli eventuali supporti continuano a non avere inerzia termica. Questa è una scelta di ambito: l'errore di radice ONB riguardava la serpentina immersa. Se sarà importante per i primi minuti dell'esperimento, l'inventario metallico del resto del circuito andrà aggiunto successivamente.

## ONB, subcooled boiling e limiti

- Convezione esterna: Churchill–Chu per cilindro orizzontale isolato.
- Soglia ONB: Bergles–Rohsenow secondo lo studio PRHR 2022, oppure opzione a superheat fisso per sola sensibilità.
- Dopo ONB: Rohsenow come termine del modello PRHR sottoraffreddato. **Nessun blend/smoothstep introdotto**. Lo switch netto resta quello della versione v1.1.
- `0` = convezione naturale; `1` = boiling nucleato sottoraffreddato; il **boiling saturo non è modellato**. È attivo l'evento `PISCINA_VERSO_BOILING_SATURO: NON_IMPLEMENTATO`.
- Shah (2023) si applica alla **sola** evaporazione di superficie tranquilla, interrompendo il calcolo oltre 94,2 °C. Non trasformiamo `Q_extra_boiling` in vapore fuggito.
- Zuber CHF è **solo diagnostica**, non un interlock validato.
- Proprietà del liquido per le condizioni fisiche salvate non vengono estrapolate; il solutore può limitare gli stati *provvisori* BDF per valutare eventi, esattamente come nella v1.1.

## Il resto del circuito: ipotesi NON cambiate

- Secondario termico equivalente con portata di riferimento **imposta** 0,10 kg/s, pressione prescritta 80 bar **assoluti** da confermare, sorgente equivalente da 50 kW e massa di inventario fissata a `rho_ref * V`.
- Serpentina da 8, 10 o 12 m, tubo 2\" SCH40 di riferimento (Di=52,5 mm; Do=60,3 mm), non ancora dimensione esecutiva certa.
- Tratti di collegamento 15 m nominali, ripartizione 8,5/6,5 m ipotizzata.
- Piscina 2x4x0,30 m, livello iniziale 0,28 m **ipotizzato**; temperatura iniziale 20 °C; Shah per superficie libera non agitata.
- Quasi-incomprimibilità con inventario di riferimento: la conservazione energetica verificata è **delle equazioni ridotte adottate**, non una validazione del circuito termoidraulico pressurizzato reale.

## Nuovi risultati

In aggiunta ai precedenti file:

- `transitorio_L...csv`: `Q_fluido_verso_parete_kW`, `accumulo_parete_kW`, `E_accumulata_parete_MJ`.
- `profilo_finale_L...csv`: `T_parete_interna_C` oltre alla parete esterna.
- `potenza_fluido_parete.png`, `accumulo_parete_kW.png`, `energia_parete_MJ.png`.
- `riepilogo_transitori.csv`: energia accumulata finale nel metallo, capacità totale del metallo.

**Bilancio globale verificato:**

```text
E_circuito(t) + E_parete(t) + E_piscina(t)
 - E_iniettata(t) + E_vapore_uscito(t) + E_ambiente(t) = 0
```

I termini di accumulo sono differenze dallo stato iniziale. Il flusso di vapore uscente nel modello è solo quello previsto da Shah dalla superficie libera; le bolle esterne non vengono trasportate.

## Verifica e limiti pratici

La suite aggiornata passa **46 test con fluido artificiale controllato; 1 test IAPWS saltato per assenza della libreria nell'ambiente di sviluppo**. In particolare, test separati verificano le due capacità, il termine di conduzione, l'identità esatta della derivata di energia nella parete, il passaggio ONB, il bilancio globale e l'output.

Tre prove integrate da 8 ore con **FakeWater** sono terminate senza l'errore di radice ONB. Il maggiore residuo globale osservato è stato di circa 43 kJ su 1440 MJ immessi (circa 3e-5), compatibile con le tolleranze del test integrato ma da verificare con raffinamenti e IAPWS. Questi dati **non sono risultati previsionali HEATREM**.

**Da rifare sul tuo computer prima di interpretare qualsiasi risultato HEATREM:** test IAPWS e run 8/10/12 m con acqua reale, controllo degli eventi, residuo energetico, sensibilità a passo/celle e ai parametri di parete/ONB. Non è dimostrato a priori che qualunque discontinuità ONB si integri senza oscillazioni o perdita di regolarità.

## Fonti

- Modello transitorio a volumi finiti con capacità termica della parete: [MathWorks Pipe (TL)](https://www.mathworks.com/help/hydro/ref/pipetl.html), [COMSOL pipe heat transfer](https://doc.comsol.com/6.4/doc/com.comsol.help.pipe/pipe_ug_heattransfer.06.17.html).
- Articolo di riferimento per le correlazioni ONB e boiling sottoraffreddato PRHR, [studio 2022](https://www.nst.sinap.ac.cn/article/id/985); studi sperimentali PRHR di [Liu et al. 2017](https://doi.org/10.1155/2017/3497103).
- [IAPWS](https://iapws.org/) per proprietà di acqua e superficie.
- Allegato tecnico HEATREM e Testoni/Bonifetto, documenti di progetto precedentemente forniti.
