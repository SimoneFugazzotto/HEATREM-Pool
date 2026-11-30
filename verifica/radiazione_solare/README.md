# HEATREM — Radiazione solare shortwave: studio di sensibilità
Data: 25 novembre 2026. Stato: studio preliminare numerico, non validazione sperimentale.

## Obiettivo e stato del codice
Il codice HEATREM su main rappresenta una piscina stratificata a sei volumi, con evaporazione SR-Q, convezione e longwave (epsilon=0.96, T_r=20 °C). Il termine shortwave è assente. Il contributo solare deve essere separato dal longwave. Lo scopo è scegliere il modello più semplice per temperatura, evaporazione e livello, replicabile in CFD. Non modificare il solver principale finché la sensibilità non è confermata.

Nota del 30 novembre 2026: dal 25 novembre (commit `da68ed0`) la legge di evaporazione di default è Shah. A vento nullo SR-q coincide esattamente con Shah (`correlations._evaporation_flux`), quindi questo studio, svolto a u = 0, non cambia.

## Stato dell'arte
- TRNSYS Type 144: guadagno solare globale da irraggiamento orizzontale e assorbimento effettivo; modello a temperatura uniforme. Manuale: https://sel.me.wisc.edu/trnsys/components/type144-manual.pdf
- EnergyPlus GroundHeatExchanger:Pond: modello lumped, ottica con riflessione/rifrazione e attenuazione, con scambiatore immerso. https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/heat-exchangers.html
- GLM 3.0: attenuazione Beer–Lambert con frazione superficiale; opzione spettrale avanzata con diretta/diffusa, Fresnel e riflessione al fondo. Hipsey et al. (2019), https://doi.org/10.5194/gmd-12-473-2019
- Wu et al. (2009): vasche poco profonde, assorbimento dipendente da spettro, fondo, profondità e riflessioni multiple. https://doi.org/10.1016/j.enconman.2009.03.005
- Vercauteren et al. (2011), tab. 1, dati di Rabl e Nielsen: https://doi.org/10.1029/2011WR010529
Un modello spettrale introduce proprietà ottiche e condizioni geometriche non caratterizzate. La frazione assorbita in acqua non coincide necessariamente con l'assorbimento effettivo del sistema: parte della radiazione raggiunge fondo/serpentina. Il bordo di 0.7 m (geometria provvisoria) potrebbe ombreggiare il pelo libero. Non si assumono questi fattori noti.

## Modelli confrontati
Q_sol = alpha_eff * GHI * A. M0: zero; M1 surface: tutta la potenza nel volume superiore; M2 uniform: distribuzione proporzionale al volume liquido istantaneo; M3 half: 50% M1 + 50% M2; M4 bottom: tutta nel volume inferiore (caso limite, non modello di parete). GHI costante 200/400/800 W/m², alpha=0.85 provvisorio, Q=1.36/2.72/5.44 kW. A 400 W/m² si testano anche alpha=0.60 e 1.00 per M1/M2. Nessuna suddivisione diretta/diffusa, nessun angolo solare. Non si tratta di giornate meteo misurate.

## Metodo ridotto
Piscina 4 x 2 m, H0=0.30 m, serpentina L=12 m, D_o=0.0603 m, clearance 0.05 m, 4 strati inferiori da 0.0125 m, uno contenente il tubo, uno superiore mobile. T0=Ta=Tr=20 °C, UR=50%, u=0, p=101325 Pa, durata 8 h; potenza nominale 50 kW. Il flusso ceduto dalla serpentina Q_p(t) è interpolato dalla simulazione salvata nella repository, NON ricalcolato. Densità approssimata, cp=4185 J/(kg K), conduzione k=0.598+0.0013(T-20) W/(m K), evaporazione SR-Q a vento nullo con Buck e piccolo fattore di correzione interpolato dal CSV di riferimento, calore latente 2501000-2361*T J/kg; convezione interpolata da Q_conv(T_s) del caso originale, extrapolata sopra il range con potenza 1.1, longwave Stefan-Boltzmann. Integrazione esplicita 2 s, flussi di massa per spostamento e mescolamento di strati termicamente invertiti. Verifica passo a 1 s. Si tratta di un surrogato ancorato al caso originale, non indipendente né pienamente conservativo come il solver originale. Non estrapolare a 10/40 kW o vento diverso senza simulazioni accoppiate.

Input: presentation/data/cases/thermal_stratified_L12/csv/transient_L12m.csv, commit e1bcf2c529bc398fd69bc37b98fbe4471a6d6093, blob 0cb37e78609c1b9df6d13fff17cee9faf91d2918. baseline_L12.csv contiene le colonne necessarie senza arrotondamenti; non è un dato sperimentale. Riproduzione: `python verifica/radiazione_solare/solar_sensitivity.py` (Python 3, sola libreria standard). Risultati: results_summary.csv (19 casi), results_transients.csv (campionamento 120 s, sei T, massa evaporata e livello). Il programma non modifica alcun file del solver.

## Risultati finali a 8 h
| GHI W/m² | alpha | modello | dt s | T media °C | T sup °C | T fondo °C | evap kg | H cm |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | 0.85 | uniform | 2 | 75.30 | 78.25 | 59.97 | 306.80 | 26.784 |
| 200 | 0.85 | uniform | 2 | 76.28 | 78.88 | 62.80 | 318.91 | 26.644 |
| 200 | 0.85 | surface | 2 | 75.94 | 78.90 | 60.65 | 320.03 | 26.625 |
| 200 | 0.85 | half | 2 | 76.11 | 78.89 | 61.73 | 319.47 | 26.634 |
| 200 | 0.85 | bottom | 2 | 78.08 | 78.77 | 75.06 | 312.90 | 26.748 |
| 400 | 0.85 | uniform | 2 | 77.24 | 79.48 | 65.62 | 331.11 | 26.502 |
| 400 | 0.85 | surface | 2 | 76.56 | 79.54 | 61.31 | 333.36 | 26.464 |
| 400 | 0.85 | half | 2 | 76.90 | 79.51 | 63.47 | 332.23 | 26.483 |
| 400 | 0.85 | bottom | 2 | 80.00 | 80.00 | 80.00 | 321.98 | 26.664 |
| 800 | 0.85 | uniform | 2 | 79.12 | 80.65 | 71.23 | 355.76 | 26.216 |
| 800 | 0.85 | surface | 2 | 77.74 | 80.75 | 62.57 | 360.31 | 26.137 |
| 800 | 0.85 | half | 2 | 78.44 | 80.70 | 66.92 | 358.03 | 26.176 |
| 800 | 0.85 | bottom | 2 | 81.45 | 81.45 | 81.45 | 348.42 | 26.348 |
| 400 | 0.6 | uniform | 2 | 76.67 | 79.13 | 63.96 | 323.92 | 26.586 |
| 400 | 0.6 | surface | 2 | 76.20 | 79.17 | 60.92 | 325.50 | 26.559 |
| 400 | 1 | uniform | 2 | 77.57 | 79.69 | 66.61 | 335.44 | 26.452 |
| 400 | 1 | surface | 2 | 76.77 | 79.76 | 61.54 | 338.08 | 26.407 |
| 400 | 0.85 | uniform | 1 | 77.24 | 79.48 | 65.62 | 331.12 | 26.502 |
| 400 | 0.85 | surface | 1 | 76.56 | 79.54 | 61.31 | 333.37 | 26.464 |

Riferimento originale: T media 75.364 °C; T sup 78.289 °C; T fondo 60.163 °C; evaporata 307.446 kg; livello 26.775 cm. M0 ridotto: 75.303, 78.253, 59.975 °C; 306.804 kg; 26.784 cm. Scarti piccoli ma confronto calibrato, non validazione. A 400 W/m² il passaggio da M1 a M2 cambia T media di 0.68 °C, T sup 0.05 °C, T fondo 4.31 °C, evaporata 2.24 kg (0.68% rispetto a M2), livello 0.39 mm. A 800 W/m²: 1.38 °C, 0.10 °C, 8.66 °C, 4.54 kg (1.28%), 0.79 mm. M4 può destabilizzare e rimescolare l'acqua: non escludere stratificazione sensibile al fondo. A 400 W/m² alpha=0.60–1.00 cambia l'evaporazione di 11.51 kg in M2, circa cinque volte lo scarto M1–M2. Rispetto a M0, M2 a 400 W/m² aumenta la massa evaporata di 24.31 kg (~7.9%). Il passo dimezzato cambia massa evaporata di meno di 0.015 kg. Tempi osservati nel calcolo originale 0.18–0.23 s/caso a 2 s, dipendenti dall'ambiente; nessun overhead risolto per le sorgenti semplici, non misurato nel solver completo.

## Scelta e compatibilità CFD
Proposta: M2, q'''=alpha_eff*GHI*A/V_acqua, Q_i=q'''*V_i. alpha_eff=0.85 è ipotesi preliminare, non proprietà misurata. Include implicitamente le perdite ottiche/ombreggiamento e il trasferimento dal fondo solo nella misura in cui sono rappresentati dall'assorbimento efficace. M1/M2 richiedono GHI e alpha, M3 aggiunge una frazione, Beer–Lambert un coefficiente di attenuazione, il multibanda richiede più proprietà e dati. Le sorgenti semplici non aggiungono stati al solver.
ANSYS Fluent: energy source nella zona liquida; STAR-CCM+: volumetric heat source. VOF: sorgente di miscela alpha_liquido*q''' con V_acqua=integrale(alpha_liquido dV), per assicurare la medesima potenza totale, evitando doppio conteggio. A 400 W/m², H=0.30 m, L=12 m, V=2.3657 m³ circa, q'''=1150 W/m³ circa. Aggiornare volume e potenza nel tempo, usare identiche condizioni atmosferiche e di evaporazione per confronto Python-CFD.
Prossime verifiche: simulazioni accoppiate nel solver completo a 10/40/50 kW, serie orarie GHI, sensibilità alpha e ombreggiamento reale, verifica bilancio energetico, confronto CFD. Valutare separatamente T del fondo se la stratificazione è obiettivo. Non è stato eseguito alcun caso CFD, né implementato il solare nel solver principale.

## Slide suggerite
1. Sensibilità alla distribuzione: delta massa 1.12/2.24/4.54 kg a 200/400/800 W/m²; mostrare anche delta T fondo, livello e T superficie.
2. Scelta della sorgente volumetrica uniforme: formula, ingressi GHI e alpha, limiti e corrispondenza CFD.

## Revisione 2 — Porting Python (25 novembre 2026)
Lo script JavaScript è sostituito da `solar_sensitivity.py`, con le stesse equazioni e 19 configurazioni. La potenza Q_p(t) resta imposta e interpolata dal CSV originale; non si risolvono circuito, parete della serpentina o retroazione termica. Il modello è separato da HEATREM. Rieseguiti tutti i 19 casi con le quattro serie di ingresso trasferite a 8 decimali e massa iniziale a precisione originale: 3,465 s totali nell'ambiente di prova, 4579 campioni. Scarti massimi rispetto ai CSV originali: T media 1e-8 °C, T superficie 1e-8 °C, T fondo 0 alla precisione del CSV, massa evaporata 2e-8 kg, livello 0 alla precisione del CSV. Sono mantenuti i CSV originali a piena precisione come riferimento storico; lo script Python li rigenera dal baseline originale (per non sovrascriverli, passare il percorso del baseline e una cartella di output alternativa). Nessuna modifica al solver principale, nessuna nuova validazione sperimentale.
