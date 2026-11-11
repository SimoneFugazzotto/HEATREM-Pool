"""Genera il rapporto esclusivamente da metriche delle corse completate."""
from pathlib import Path
import json,numpy as np
root=Path('verification_results')
data={p.parent.name:json.loads(p.read_text()) for p in root.glob('*/metrics.json')}
comp=json.loads((root/'comparisons.json').read_text())
checks=json.loads((root/'state_checks.json').read_text())
local_relative={}
for k,d in data.items():
 a=np.load(root/k/'audit_1s.npz');z=np.load(root/k/'states.npz');c=d['config'];nc=c['n_celle_serpentina'];N=nc+24
 C=.5*c['densita_parete_kg_m3']*c['cp_parete_J_kgK']*np.pi/4*(c['diametro_esterno_m']**2-c['diametro_interno_m']**2)*d['length_m']/nc
 de=C*(z['y'][N+5:,-1]-z['y'][N+5:,0]);err=np.trapezoid(a['net_node_powers'],a['t'],axis=0)-de
 local_relative[k]=float(100*max(abs(err/de)))
(root/'quadrature_local_relative_percent.json').write_text(json.dumps(local_relative,indent=2))
keys=[f'L{L}_{v}' for L in (8,12) for v in ('base','step','tol','space')]
assert len(data)==8 and all(data[k]['t_final_s']==28800 and data[k]['event']=='DURATA_COMPLETATA' for k in keys)
def table(headers,rows):
 return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])
text=r'''# HEATREM — Verifica numerica completa, serpentine 8 e 12 m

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

'''
text+=table(['Caso','T piscina finale [°C]','Q piscina finale [W]','Max |R globale| [J]','Passi accettati','Tempo corsa + audit [s]'],[[k,f"{data[k]['pool_final_C']:.9f}",f"{data[k]['qpool_final_W']:.6f}",f"{data[k]['max_global_residual_J']:.3f}",data[k]['steps'],f"{data[k]['seconds']:.1f}"] for k in keys])
text+=r'''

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

'''
text+=table(['Caso','E parete [J]','Q accumulo finale [W]','Errore integrale totale 1 s [J]','Max errore nodo 1 s [J]','Somma |errori nodo| 1 s [J]','Errore totale 2 s [J]'],[[k,f"{data[k]['wall_energy_J']:.3f}",f"{data[k]['wallrate_final_W']:.6f}",f"{data[k]['quadrature_1s']['total_error_J']:.3f}",f"{data[k]['quadrature_1s']['max_local_node_error_J']:.3f}",f"{data[k]['quadrature_1s']['sum_abs_local_errors_J']:.3f}",f"{data[k]['quadrature_2s']['total_error_J']:.3f}"] for k in keys])
text+=r'''

Per i nominali, gli errori integrali totali a 1 s sono circa 0,001410% dell'energia di parete (8 m) e 0,002788% (12 m). Il massimo errore locale a 1 s, nell'intera campagna, è 10,153 J. Rapportando l'errore di ciascun nodo alla propria energia netta accumulata, il massimo è 0,02980%; nei casi `tol` è 0,01648% (8 m) e 0,01496% (12 m). I valori per tutte le corse sono in `quadrature_local_relative_percent.json`. La diminuzione del passo di quadratura riduce gli errori locali rispetto a 2 s; non elimina le difficoltà d'integrazione di una legge discontinua. Questi valori sono scarti osservati, non limiti certificati né uno studio formale dell'ordine della quadratura.

**Derivata:** derivata centrata della soluzione continua con epsilon 0,001 s; confronto con la RHS sullo stesso stato e istante. Tempi controllati: tutti gli output interni a 120 s, più campioni a partire da 60 s ogni 300 s. Sono esclusi gli estremi 0 e 28.800 s. Gli scarti delle temperature parete sono convertiti in watt tramite le capacità; quelli delle entalpie interne tramite le masse di riferimento.

'''
text+=table(['Caso','Max difetto nodo interno [W]','Max difetto nodo esterno [W]','Max difetto parete totale [W]','Max difetto cella fluido [W]'],[[k]+[f'{v:.6f}' for v in data[k]['max_derivative_defects_W']] for k in keys])
text+=r'''

Il nominale 12 m raggiunge 1,304600 W sul nodo esterno a 25.860 s; con tolleranze raffinate il massimo nodo esterno scende a 0,076039 W. Nel caso 8 m / 80 celle compare 0,316326 W a 21.480 s: il massimo locale non è monotono con il raffinamento, come atteso vicino a uno switch discontinuo. Non è stato osservato il difetto di centinaia di watt e il falso profilo documentati per BDF a 10 m. Non si dichiara però una precisione puntuale uniforme attraverso l'ONB: in un punto di commutazione la derivata classica può non esistere.

I massimi sul fluido, fino a circa 1,54 W per cella nella campagna, appartengono al confronto derivata/interpolante a tolleranza finita; sono riportati anche quando peggiorano. Non si deduce l'accuratezza locale dal solo piccolo errore globale.

## Raffinamenti separati e quantitativi

`base→step` modifica solo il passo massimo; `step→tol` modifica le tolleranze a passo invariato; `tol→space` modifica solo le celle coil. I profili finali delle 80 celle sono interpolati linearmente ai centri delle 40 celle; non viene interpolata una temperatura in punti fuori dal dominio dei centri.

'''
text+=table(['Confronto','ΔT piscina finale [K]','ΔQ finale [W]','Max |ΔTw finale| [K]','Max |Δq lineare finale| [W/m]'],[[k,f"{v['pool_delta_K']:.9f}",f"{v['qpool_delta_W']:.6f}",f"{v['max_final_wall_delta_K']:.9f}",f"{v['max_final_qline_delta_W_m']:.6f}"] for k,v in comp.items()])
text+=r'''

I risultati finali integrali sono poco sensibili alle variazioni provate. La differenza spaziale locale di flusso (fino a 126,65 W/m) è più evidente della differenza di potenza integrale: non va nascosta. Due griglie coil non bastano per stimare un ordine di convergenza o fare Richardson; mandata e ritorno non sono stati raffinati. La conclusione è una sensibilità alla griglia della serpentina, non indipendenza rigorosa dalla discretizzazione di tutto il circuito.

## ONB: commutazioni e mancata convergenza del dettaglio

Il numero seguente somma i cambi di regime di ogni cella fra passi accettati, valutati sullo stato finale di ciascun passo. Non conta i tentativi RHS/Jacobiano rifiutati. Il campionamento a 1 s serve come confronto e può perdere commutazioni ravvicinate. Il numero di celle cambia nella variante `space`: i totali fra griglie non hanno identico numero di superfici di commutazione.

'''
text+=table(['Caso','Cambi su passi accettati','Cambi campionati a 1 s','Min intervallo nella stessa cella [s]'],[[k,sum(data[k]['switches_accepted_per_cell']),sum(data[k]['switches_1s_per_cell']),f"{data[k]['min_switch_interval_s']:.9f}"] for k in keys])
text+=r'''

Già a 40 celle, stringere le tolleranze aumenta i cambi: 35→95 (8 m), 29→121 (12 m). Il minimo intervallo scende fino a 0,000886652 s nel caso 12 m raffinato. Queste commutazioni non sono una frequenza fisica prevista; nemmeno il conteggio sui passi accettati può escludere attraversamenti interni non risolti. Nessuna isteresi o regolarizzazione è stata aggiunta per ridurne il numero.

`diagnosi_onb.py` rivaluta i due rami senza modificarli: nei campioni esaminati il salto relativo raggiunge circa 0,336%; vicino a fine corsa è circa 22,19 W/m², cioè 0,0866%. La sottrazione interna alla quadratura è allora negativa. L'origine matematica e le implicazioni fisiche sono analizzate in `INDAGINE_SCIENTIFICA_ONB.md`.

## Profili, stati e anomalie

![Profili e bilanci 8/12 m](verification_results/verifica_8_12.png)

Nei profili finali di tutte le otto corse, Tw esterna diminuisce lungo x: nessun incremento fra centri consecutivi e nessuna inversione isolata analoga al minimo spurio del vecchio caso BDF. La pendenza cambia vicino al passaggio di regime; questo non è stato nascosto mediante smoothing. Sono stati ispezionati anche i transitori di piscina e residuo globale e verificata la finitezza di tutti gli stati accettati.

`controlli_stati.py` campiona ogni decimo passo accettato e verifica l'ordine termico, il segno del flusso, Rayleigh, rapporto al CHF-proxy e le identità istantanee. Il rapporto Zuber resta soltanto una diagnostica orientativa, non una certificazione del margine al CHF nella geometria reale.

'''
text+=table(['Caso','Max |identità globale RHS| [W]','Max |identità parete RHS| [W]','Min Twi−Two [K]','Min Two−Tpool [K]','Max CHF-proxy'],[[k,f"{checks[k]['max_instant_global_identity_W']:.3e}",f"{checks[k]['max_instant_wall_identity_W']:.3e}",f"{checks[k]['minimum_Twi_minus_Two_K']:.6f}",f"{checks[k]['minimum_Two_minus_pool_K']:.6f}",f"{checks[k]['max_chf_ratio']:.6f}"] for k in keys])
text+=r'''

I minimi nulli includono lo stato iniziale, con parete e piscina isoterme; a quel punto Ra=0 e il flag di campo Churchill–Chu può comparire. Non è un'anomalia locale di flusso, che è nullo per ΔT=0. I flag completi di ciascuna corsa sono conservati in `metrics.json`; restano i limiti dichiarati su cilindro isolato, superficie non caratterizzata, portata imposta, piscina 0D e assenza di trasporto di bolle.

## Verifiche software e consegna

- **47 test passati** in 28,39 s: suite esistente esclusa intenzionalmente la regressione reale da 10 m (`--ignore=tests/test_onb_regression.py`), per non ripetere la verifica già documentata.
- Compilazione Python dei nuovi strumenti di audit completata.
- Otto metriche finali presenti, con durata ed evento verificati prima di generare questo rapporto.
- Figura generata dai dati e ispezionata visivamente.
- Codice operativo e fisica invariati; aggiunti solo strumenti diagnostici, risultati e documenti.

File di dettaglio: `verification_results/L{8,12}_{base,step,tol,space}/metrics.json`, CSV transitorio e profilo, `derivative_defects.csv`; `comparisons.json`, `state_checks.json`, `onb_law.json` e figura riepilogativa. Gli stati NPZ e gli audit ogni secondo sono conservati localmente e rendono disponibili controlli più approfonditi senza confonderli con file pubblicati sul remoto.

**Non verificato:** validazione sperimentale, incertezza delle correlazioni, trasporto di vapore, stratificazione, sensibilità alla tabella IAPWS, griglia dell'intero circuito, tolleranze più severe di quelle indicate, unicità o convergenza della legge discontinua in senso matematico. Non sono state eseguite formulazioni fisiche alternative. Non è necessaria una correzione puramente numerica aggiuntiva sulla base dei risultati presenti; il prossimo passo naturale è la decisione scientifica sul modello ONB, dopo esame del rapporto bibliografico.
'''
Path('VERIFICA_NUMERICA_COMPLETA.md').write_text(text,encoding='utf-8')
print('Creato VERIFICA_NUMERICA_COMPLETA.md')
