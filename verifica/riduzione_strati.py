"""Confronto 6/20 volumi nel riscaldamento corrente, senza cambiare la fisica.

Richiede i CSV e input.json originali a 20 strati. Non sostituisce le prove
di raffreddamento o la validazione fisica del mescolamento istantaneo.
"""
from pathlib import Path
import csv
import json
import sys
import time
import numpy as np

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RADICE))
import config
from solver import simula
from main import esporta, grafici, RISULTATI, CASO


def verifica():
    riferimento=RADICE/'results'/'stratificazione'/'strati20_passo30s'/CASO
    prima=json.loads((riferimento/'input.json').read_text(encoding='utf-8'))
    attuali={k:v for k,v in vars(config).items() if not k.startswith('_')}
    # JSON trasforma le tuple in liste: uniformo il formato prima del confronto.
    attuali=json.loads(json.dumps(attuali))
    assert prima['n_strati_sopra_serpentina']==15
    assert attuali['n_strati_sopra_serpentina']==1
    for k,v in prima.items():
        if k!='n_strati_sopra_serpentina':
            assert attuali[k]==v, f'Input diverso dal riferimento: {k}'
    out=RADICE/'results'/'riduzione_strati'
    out.mkdir(parents=True,exist_ok=True)
    (out/'input.json').write_text(json.dumps(attuali,indent=2),encoding='utf-8')
    (out/'input_riferimento.json').write_text(json.dumps(prima,indent=2),encoding='utf-8')
    RISULTATI.mkdir(parents=True,exist_ok=True)
    (RISULTATI/'input.json').write_text(json.dumps(attuali,indent=2),encoding='utf-8')
    esiti,runs=[],[]
    for L in config.lunghezze_serpentina_m:
        print(f'L = {L:g} m: confronto 6/20 volumi...',flush=True)
        tic=time.perf_counter()
        r=simula(L)
        secondi=time.perf_counter()-tic
        assert r['evento']=='DURATA_COMPLETATA'
        assert r['T_strati_C'].shape[0]==6
        assert np.max(abs(r['residuo_massa_kg']))<1e-5
        assert np.max(abs(r['residuo_J']))<1.
        assert np.min(np.diff(r['T_strati_C'],axis=0),initial=0)>-1e-6
        tag=f'L{L:g}m'
        with (riferimento/'csv'/f'transitorio_{tag}.csv').open(encoding='utf-8-sig') as f:
            righe=list(csv.DictReader(f,delimiter=';'))
        np.testing.assert_allclose(r['tempo_s'],[float(x['tempo_s']) for x in righe],atol=1e-8)
        valori=dict(T_superficie_C=r['T_superficie_C'],T_piscina_C=r['T_piscina_C'],
                    T_fascia_tubi_C=r['T_fascia_tubi_C'],T_fondo_C=r['T_strati_C'][0],
                    evaporata_kg=r['evaporata_kg'],livello_cm=100*r['livello_m'])
        delta={k:float(np.max(abs(v-np.array([float(x[k]) for x in righe])))) for k,v in valori.items()}
        # Aggregazione della sola zona che risulta mescolata: soglie fissate
        # prima del confronto, molto inferiori alle differenze fra lunghezze.
        assert max(delta[k] for k in delta if k.startswith('T_'))<.002
        assert delta['evaporata_kg']<.005
        assert delta['livello_cm']<.001
        esporta(r)
        esporta(r,out/'csv')
        np.savez_compressed(out/f'{tag}.npz',**{k:v for k,v in r.items() if isinstance(v,np.ndarray)})
        e=dict(L_m=L,secondi=secondi,delta_massimi=delta,
               evaporata_kg=float(r['evaporata_kg'][-1]),
               max_residuo_J=float(np.max(abs(r['residuo_J']))))
        esiti.append(e)
        runs.append(r)
        print(json.dumps(e),flush=True)
        (out/'esiti.json').write_text(json.dumps(esiti,indent=2),encoding='utf-8')
    grafici(runs)
    testo=['# Riduzione della discretizzazione verticale','',
           '13 novembre 2026. Sei volumi: quattro sotto i tubi, uno nella loro fascia, uno sopra.',
           'Confronto con venti volumi, a parita di tutti gli altri input e sorgenti.',
           'I delta sono massimi su otto ore; non soltanto differenze finali.','',
           '| L [m] | Max delta Ts [C] | Max delta T fondo [C] | Max delta evaporata [kg] | Max delta livello [cm] | Durata [s] |',
           '|---:|---:|---:|---:|---:|---:|']
    for e in esiti:
        d=e['delta_massimi']
        testo.append(f'| {e["L_m"]:g} | {d["T_superficie_C"]:.6g} | {d["T_fondo_C"]:.6g} | '
                     f'{d["evaporata_kg"]:.6g} | {d["livello_cm"]:.6g} | {e["secondi"]:.1f} |')
    testo+=['','Soglie: temperature <0.002 C, evaporata <0.005 kg, livello <0.001 cm.',
            'Massa: residuo <1e-5 kg; energia: residuo <1 J.',
            'La fascia dei tubi resta separata: la resistenza conduttiva verso il fondo non cambia.',
            'La riduzione e verificata per questo riscaldamento; un solo strato superiore non risolve gradienti stabili sopra i tubi.',
            'La campagna precedente confrontava quattro strati inferiori con otto: max delta evaporata 0.098 kg.',
            '', 'Riproduzione: `python verifica/riduzione_strati.py`.',
            'Dati e input: `results/riduzione_strati/`; grafici nel percorso standard a sei strati.']
    (Path(__file__).parent/'RIDUZIONE_STRATI_ESITO.md').write_text('\n'.join(testo)+'\n',encoding='utf-8')
    return esiti


if __name__=='__main__':
    verifica()
