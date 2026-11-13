"""Rilegge i transitori verificati, prepara confronto e risultati principali."""
from pathlib import Path
import json
import sys
import numpy as np

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RADICE))
from main import esporta, grafici
import matplotlib.pyplot as plt
from correlations import Table


def rapporto():
    out=RADICE/'results'/'verifica_stratificazione'
    esiti=json.loads((out/'esiti.json').read_text(encoding='utf-8'))
    risultati={}
    for nome,e in esiti.items():
        dati=np.load(out/nome/'risultati.npz')
        r={k:dati[k] for k in dati.files}
        c=json.loads((out/nome/'input.json').read_text(encoding='utf-8'))
        L=float(nome.split('_L')[-1])
        r.update(L=L,modello_piscina=c['modello_piscina'],evento=e['evento'],
                 modello_convezione_mista=c['modello_convezione_mista'],
                 vento_a_03m_m_s=c['vento_a_03m_m_s'])
        if 'Q_conduzione_strati_W' not in r:
            # Compatibilita con i primi file della stessa campagna: ricostruisco
            # la sola conduzione dai valori salvati, senza ripetere il transitorio.
            tab=Table.construct(c['pressione_atm_Pa'],.05,99.87,c['passo_tabella_proprieta_C'])
            k=tab.at_t(r['T_strati_C'])['k']
            dz=np.diff(r['quote_strati_m'],axis=0)/2
            area=c['piscina_lato_m']*c['piscina_lungo_m']
            r['Q_conduzione_strati_W']=area*(r['T_strati_C'][:-1]-r['T_strati_C'][1:])/(dz[:-1]/k[:-1]+dz[1:]/k[1:])
        risultati[nome]=r
    base=risultati['strati_L8']
    input_base=json.loads((out/'strati_L8'/'input.json').read_text(encoding='utf-8'))
    n_strati=input_base['n_strati_sotto_serpentina']+1+input_base['n_strati_sopra_serpentina']
    passo=min(input_base['passo_stratificazione_s'],input_base['max_passo_s'])
    caso=f'{input_base["modello_convezione_mista"]}_vento{input_base["vento_a_03m_m_s"]:g}ms'.replace('.','p')
    # La configurazione corrente puo essere diversa da quella dei dati riletti.
    # Ricavo il percorso dagli input salvati, per non scrivere 20 strati in strati6.
    destinazione=RADICE/'results'/'stratificazione'/f'strati{n_strati}_passo{passo:g}s'/caso
    confronti={}
    for nome in ['tempo_meta_L8','tempo_quarto_L8','spazio_grosso_L8','spazio_fine_L8']:
        if nome not in risultati:
            continue
        r=risultati[nome]
        confronti[nome]={k:float(np.max(abs(r[k]-base[k]))) for k in
                         ['T_superficie_C','T_piscina_C','evaporata_kg','livello_m']}
    (out/'raffinamenti.json').write_text(json.dumps(confronti,indent=2),encoding='utf-8')
    # Soglie sui massimi del transitorio, fissate prima della prova fine.
    for nome in ['tempo_meta_L8','tempo_quarto_L8']:
        if nome in confronti:
            assert confronti[nome]['T_superficie_C']<.05
            assert confronti[nome]['evaporata_kg']<.1
    assert confronti['spazio_fine_L8']['T_superficie_C']<.2
    assert confronti['spazio_fine_L8']['evaporata_kg']<.25
    testo=['# Verifica della stratificazione','',
           f'Configurazione base dei dati salvati: {n_strati} strati, passo massimo {passo:g} s.', '',
           'Verifiche del codice; non validazione sperimentale della piscina.',
           '', '| Caso | Ore | Ts [C] | T media [C] | Fondo [C] | Evaporata [kg] | Durata calcolo [s] | Max residuo [J] |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for nome,e in esiti.items():
        testo.append(f'| {nome} | {e["tempo_h"]:.4f} | {e["T_superficie_C"]:.5f} | '
                     f'{e["T_media_C"]:.5f} | {e["T_fondo_C"]:.5f} | {e["evaporata_kg"]:.5f} | '
                     f'{e["secondi"]:.1f} | {e["max_residuo_J"]:.6g} |')
    testo+=['','Tempi misurati su questo PC durante la campagna; possono includere esecuzioni concorrenti.',
            f'Massimo residuo di massa: {max(e["max_residuo_massa_kg"] for e in esiti.values()):.6g} kg.',
            '', '## Raffinamenti rispetto al caso base', '',
            '| Caso | Max delta Ts [C] | Max delta T media [C] | Max delta evaporata [kg] | Max delta H [m] |',
            '|---|---:|---:|---:|---:|']
    for nome,d in confronti.items():
        testo.append(f'| {nome} | {d["T_superficie_C"]:.6g} | {d["T_piscina_C"]:.6g} | '
                     f'{d["evaporata_kg"]:.6g} | {d["livello_m"]:.6g} |')
    testo+=['','I delta sono massimi sull\'intero transitorio, non solo allo stato finale.',
            'Soglie: raffinamento temporale <0.05 C e <0.1 kg; spaziale fine <0.2 C e <0.25 kg.',
            'Il raffinamento spaziale modifica gli strati sotto e sopra i tubi; la fascia dei tubi resta intera.',
            'Il raffinamento numerico non misura l\'incertezza dovuta a pennacchi, penetrazione convettiva e bolle.',
            '', '## Prove strutturali', '',
            '- Soluzione indipendente di bilanci lineari con vincoli: limite Lambda infinito del mixing.',
            '- Entalpia conservata con cp variabile; rilascio dei gruppi durante il raffreddamento.',
            '- Conduzione stabile senza mixing; evaporazione con massa e livello variabili.',
            '- Chiusura geometrica IAPWS, cancellazione dei flussi interni, Jacobiano indipendente.',
            '- Arresto fra output e scopertura: stato finale dal lato valido del limite.',
            '', 'Riproduzione: `python verifica/stratificazione.py`; solo prove rapide: aggiungere `--rapida`.',
            'Coerenza con i paper e limiti: [STRATIFICAZIONE.md](../STRATIFICAZIONE.md).']
    if 'tempo_quarto_L8' in risultati:
        meta=risultati['tempo_meta_L8']
        quarto=risultati['tempo_quarto_L8']
        dT=float(np.max(abs(meta['T_superficie_C']-quarto['T_superficie_C'])))
        dm=float(np.max(abs(meta['evaporata_kg']-quarto['evaporata_kg'])))
        testo+=['',f'Fra 15 e 7.5 s: max delta Ts {dT:.6g} C, evaporata {dm:.6g} kg.',
                'Confrontare la riduzione degli errori con il primo ordine temporale previsto.']
    regressione=Path(__file__).parent/'regressione_uniforme.json'
    if regressione.exists():
        delta=json.loads(regressione.read_text(encoding='utf-8'))
        testo+=['', '## Riferimento precedente', '',
                f'Con piscina uniforme, confronto diretto con il solver precedente su 8 ore: '
                f'max delta T piscina {delta["T_piscina_C"]:.6g} C, '
                f'max delta massa evaporata {delta["evaporata_kg"]:.6g} kg.',
                'Le verifiche degli scambi atmosferici restano separate e usano il modello uniforme.']
    if (Path(__file__).parent/'RIDUZIONE_STRATI_ESITO.md').exists():
        testo+=['','Confronto della riduzione a sei volumi: [RIDUZIONE_STRATI_ESITO.md](RIDUZIONE_STRATI_ESITO.md).']
    (Path(__file__).parent/'STRATIFICAZIONE_ESITO.md').write_text('\n'.join(testo)+'\n',encoding='utf-8')
    nominali=[risultati[f'strati_L{L:g}'] for L in input_base['lunghezze_serpentina_m']]
    for r in nominali:
        esporta(r,destinazione/'csv')
    grafici(nominali,destinazione/'immagini')
    destinazione.mkdir(parents=True,exist_ok=True)
    (destinazione/'input.json').write_text(json.dumps(input_base,indent=2),encoding='utf-8')
    fig,axes=plt.subplots(2,2,figsize=(11,8))
    for ax,(chiave,scala,label) in zip(axes.ravel(),[
            ('T_superficie_C',1,'Temperatura superficiale [°C]'),
            ('T_piscina_C',1,'Temperatura media entalpica [°C]'),
            ('evaporata_kg',1,'Massa evaporata [kg]'),
            ('livello_m',100,'Livello [cm]')]):
        for nome in ['uniforme_L8','strati_L8']:
            r=risultati[nome]
            ax.plot(r['tempo_s']/3600,r[chiave]*scala,label=r['modello_piscina'])
        ax.set(xlabel='Tempo [h]',ylabel=label)
        ax.grid(alpha=.25)
        ax.legend()
    fig.suptitle('L = 8 m: piscina uniforme e stratificata')
    fig.tight_layout()
    fig.savefig(out/'confronto_uniforme.png',dpi=160)
    plt.close(fig)
    print(json.dumps(confronti,indent=2),flush=True)
    print('Rapporto e grafici:',destinazione,flush=True)


if __name__=='__main__':
    rapporto()
