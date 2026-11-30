"""Compare six and twenty volumes for heating with unchanged physics.

Requires the original twenty-layer CSVs and input.json. This does not replace
cooling tests or physical validation of instantaneous mixing."""
from pathlib import Path
import csv
import json
import sys
import time
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import config
from solver import simulate
from main import export, plots, RESULTS, CASE


def verify():
    reference=ROOT/'results'/'stratification'/'layers20_step30s'/CASE
    before=json.loads((reference/'input.json').read_text(encoding='utf-8'))
    current={k:v for k,v in vars(config).items() if not k.startswith('_')}
    # JSON converts tuples to lists; normalize formats before comparison.
    current=json.loads(json.dumps(current))
    assert before['N_u']==15
    assert current['N_u']==1
    for k,v in before.items():
        if k!='N_u':
            assert current[k]==v, f'Input differs from reference: {k}'
    out=ROOT/'results'/'layer_reduction'
    out.mkdir(parents=True,exist_ok=True)
    (out/'input.json').write_text(json.dumps(current,indent=2),encoding='utf-8')
    (out/'input_riferimento.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
    RESULTS.mkdir(parents=True,exist_ok=True)
    (RESULTS/'input.json').write_text(json.dumps(current,indent=2),encoding='utf-8')
    outcomes,runs=[],[]
    for L in config.coil_lengths_m:
        print(f'L = {L:g} m: comparing 6/20 volumes...',flush=True)
        tic=time.perf_counter()
        r=simulate(L)
        seconds=time.perf_counter()-tic
        assert r['event']=='DURATION_COMPLETED'
        assert r['T_layers_C'].shape[0]==6
        assert np.max(abs(r['R_M_kg']))<1e-5
        assert np.max(abs(r['R_E_J']))<1.
        assert np.min(np.diff(r['T_layers_C'],axis=0),initial=0)>-1e-6
        tag=f'L{L:g}m'
        with (reference/'csv'/f'transient_{tag}.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f,delimiter=';'))
        np.testing.assert_allclose(r['time_s'],[float(x['time_s']) for x in rows],atol=1e-8)
        values=dict(T_s_C=r['T_s_C'],T_p_C=r['T_p_C'],
                    T_b_C=r['T_b_C'],T_bottom_C=r['T_layers_C'][0],
                    M_ev_kg=r['M_ev_kg'],H_cm=100*r['H_m'])
        delta={k:float(np.max(abs(v-np.array([float(x[k]) for x in rows])))) for k,v in values.items()}
        # Aggregate only the mixed region. Thresholds were fixed before the
        # comparison, well below differences between coil lengths.
        assert max(delta[k] for k in delta if k.startswith('T_'))<.002
        assert delta['M_ev_kg']<.005
        assert delta['H_cm']<.001
        export(r)
        export(r,out/'csv')
        np.savez_compressed(out/f'{tag}.npz',**{k:v for k,v in r.items() if isinstance(v,np.ndarray)})
        e=dict(L_m=L,seconds=seconds,max_deltas=delta,
               M_ev_kg=float(r['M_ev_kg'][-1]),
               max_energy_residual_J=float(np.max(abs(r['R_E_J']))))
        outcomes.append(e)
        runs.append(r)
        print(json.dumps(e),flush=True)
        (out/'outcomes.json').write_text(json.dumps(outcomes,indent=2),encoding='utf-8')
    plots(runs)
    text=['# Vertical discretization reduction','',
           '13 November 2026. Six volumes: four below the tubes, one in their band and one above.',
           'Compare with twenty volumes at identical other inputs and sources.',
           'Deltas are maxima over eight hours, not just final differences.','',
           '| L [m] | Max delta Ts [C] | Max delta Bottom T [C] | Max delta evaporata [kg] | Max delta H [cm] | Runtime [s] |',
           '|---:|---:|---:|---:|---:|---:|']
    for e in outcomes:
        d=e['max_deltas']
        text.append(f'| {e["L_m"]:g} | {d["T_s_C"]:.6g} | {d["T_bottom_C"]:.6g} | '
                     f'{d["M_ev_kg"]:.6g} | {d["H_cm"]:.6g} | {e["seconds"]:.1f} |')
    text+=['','Thresholds: temperature <0.002 C, evaporated mass <0.005 kg, level <0.001 cm.',
            'Mass residual <1e-5 kg; energy residual <1 J.',
            'The tube band remains separate: conductive resistance toward the floor is unchanged.',
            'The reduction is verified for this heating case; one upper layer cannot resolve stable gradients above the tubes.',
            'The previous campaign compared four and eight lower layers: max evaporated-mass delta 0.098 kg.',
            '', 'Reproduce: `python verifica/layer_reduction.py`.',
            'Data and inputs: `results/layer_reduction/`; plots use the standard six-layer path.']
    (Path(__file__).parent/'RIDUZIONE_STRATI_ESITO.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    return outcomes


if __name__=='__main__':
    verify()
