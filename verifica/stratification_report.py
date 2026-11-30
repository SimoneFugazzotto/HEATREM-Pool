"""Read verified transients and prepare comparisons and principal results."""
from pathlib import Path
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from main import export, plots
import matplotlib.pyplot as plt
from correlations import Table


def report():
    out=ROOT/'results'/'stratification_verification'
    outcomes=json.loads((out/'outcomes.json').read_text(encoding='utf-8'))
    results={}
    for name,e in outcomes.items():
        data=np.load(out/name/'results.npz')
        r={k:data[k] for k in data.files}
        c=json.loads((out/name/'input.json').read_text(encoding='utf-8'))
        L=float(name.split('_L')[-1])
        r.update(L=L,pool_model=c['pool_model'],event=e['event'],
                 mixed_convection_model=c['mixed_convection_model'],
                 u_m_s=c['u_m_s'])
        if 'Phi_cond_W' not in r:
            # For early files from the same campaign, reconstruct conduction only
            # from saved states without repeating the transient simulation.
            tab=Table.construct(c['p_a_Pa'],.05,99.87,c['property_table_step_C'])
            k=tab.at_t(r['T_layers_C'])['k']
            dz=np.diff(r['z_faces_m'],axis=0)/2
            area=c['b_m']*c['l_m']
            r['Phi_cond_W']=area*(r['T_layers_C'][:-1]-r['T_layers_C'][1:])/(dz[:-1]/k[:-1]+dz[1:]/k[1:])
        results[name]=r
    base=results['layers_L8']
    input_base=json.loads((out/'layers_L8'/'input.json').read_text(encoding='utf-8'))
    n_layers=input_base['N_b']+1+input_base['N_u']
    step=min(input_base['dt_strat_max_s'],input_base['dt_max_s'])
    case=f'{input_base["mixed_convection_model"]}_wind{input_base["u_m_s"]:g}ms'.replace('.','p')
    # Current inputs may differ from the saved data's configuration.
    # Derive the output path from saved inputs to avoid mixing layer counts.
    destination=ROOT/'results'/'stratification'/f'layers{n_layers}_step{step:g}s'/case
    comparisons={}
    for name in ['time_half_L8','time_quarter_L8','space_coarse_L8','space_fine_L8']:
        if name not in results:
            continue
        r=results[name]
        comparisons[name]={k:float(np.max(abs(r[k]-base[k]))) for k in
                         ['T_s_C','T_p_C','M_ev_kg','H_m']}
    (out/'refinements.json').write_text(json.dumps(comparisons,indent=2),encoding='utf-8')
    # Thresholds on transient maxima, fixed before the fine-grid comparison.
    for name in ['time_half_L8','time_quarter_L8']:
        if name in comparisons:
            assert comparisons[name]['T_s_C']<.05
            assert comparisons[name]['M_ev_kg']<.1
    assert comparisons['space_fine_L8']['T_s_C']<.2
    assert comparisons['space_fine_L8']['M_ev_kg']<.25
    text=['# Stratification verification','',
           f'Saved-data base configuration: {n_layers} layers, maximum step {step:g} s.', '',
           'Code verification; not experimental pool validation.',
           '', '| Case | Hours | Ts [C] | T mean [C] | Bottom [C] | Evaporated [kg] | Runtime [s] | Max R_E [J] |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name,e in outcomes.items():
        text.append(f'| {name} | {e["time_h"]:.4f} | {e["T_s_C"]:.5f} | '
                     f'{e["T_mean_C"]:.5f} | {e["T_bottom_C"]:.5f} | {e["M_ev_kg"]:.5f} | '
                     f'{e["seconds"]:.1f} | {e["max_energy_residual_J"]:.6g} |')
    text+=['','Times measured on this PC during the campaign; may include concurrent runs.',
            f'Maximum mass residual: {max(e["max_mass_residual_kg"] for e in outcomes.values()):.6g} kg.',
            '', '## Refinements relative to the base case', '',
            '| Case | Max delta Ts [C] | Max delta T mean [C] | Max delta evaporata [kg] | Max delta H [m] |',
            '|---|---:|---:|---:|---:|']
    for name,d in comparisons.items():
        text.append(f'| {name} | {d["T_s_C"]:.6g} | {d["T_p_C"]:.6g} | '
                     f'{d["M_ev_kg"]:.6g} | {d["H_m"]:.6g} |')
    text+=['','Deltas are maxima over the entire transient, not just final-state differences.',
            'Thresholds: time refinement <0.05 C and <0.1 kg; fine spatial mesh <0.2 C and <0.25 kg.',
            'Spatial refinement changes layers below and above the tubes; the tube band remains whole.',
            'Numerical refinement does not measure uncertainty due to plumes, convective penetration or bubbles.',
            '', '## Structural checks', '',
            '- Independent constrained linear balance solution: infinite-conductivity mixing limit.',
            '- Enthalpy conservation with variable cp; group release during cooling.',
            '- Stable conduction without mixing; evaporation with variable mass and level.',
            '- IAPWS geometry closure, internal-flux cancellation and independent Jacobian.',
            '- Stop between outputs and tube uncovering: final state on the valid side of the limit.',
            '', 'Reproduce: `python verifica/stratification.py`; append `--quick` for structural tests only.',
            'Paper correspondence and model limits: [STRATIFICAZIONE.md](../archivio/documenti_sviluppo/design/STRATIFICAZIONE.md).']
    if 'time_quarter_L8' in results:
        half=results['time_half_L8']
        quarter=results['time_quarter_L8']
        dT=float(np.max(abs(half['T_s_C']-quarter['T_s_C'])))
        dm=float(np.max(abs(half['M_ev_kg']-quarter['M_ev_kg'])))
        text+=['',f'Between 15 and 7.5 s: max delta T_s {dT:.6g} C, evaporated mass {dm:.6g} kg.',
                'Compare error reduction with the expected first-order time accuracy.']
    regression=Path(__file__).parent/'regressione_uniforme.json'
    if regression.exists():
        delta=json.loads(regression.read_text(encoding='utf-8'))
        text+=['', '## Previous reference', '',
                f'Uniform-pool comparison with the previous solver over eight hours: '
                f'max pool-temperature delta {delta["T_piscina_C"]:.6g} C, '
                f'max evaporated-mass delta {delta["evaporata_kg"]:.6g} kg.',
                'Atmospheric-exchange checks remain separate and use the uniform model.']
    if (Path(__file__).parent/'RIDUZIONE_STRATI_ESITO.md').exists():
        text+=['','Six-volume reduction comparison: [RIDUZIONE_STRATI_ESITO.md](RIDUZIONE_STRATI_ESITO.md).']
    (Path(__file__).parent/'STRATIFICAZIONE_ESITO.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    nominal=[results[f'layers_L{L:g}'] for L in input_base['coil_lengths_m']]
    for r in nominal:
        export(r,destination/'csv')
    plots(nominal,destination/'images')
    destination.mkdir(parents=True,exist_ok=True)
    (destination/'input.json').write_text(json.dumps(input_base,indent=2),encoding='utf-8')
    fig,axes=plt.subplots(2,2,figsize=(11,8))
    for ax,(key,scale,label) in zip(axes.ravel(),[
            ('T_s_C',1,'Surface temperature [°C]'),
            ('T_p_C',1,'Enthalpy-mean temperature [°C]'),
            ('M_ev_kg',1,'Evaporated mass [kg]'),
            ('H_m',100,'Water level [cm]')]):
        for name in ['uniform_L8','layers_L8']:
            r=results[name]
            ax.plot(r['time_s']/3600,r[key]*scale,label=r['pool_model'])
        ax.set(xlabel='Time [h]',ylabel=label)
        ax.grid(alpha=.25)
        ax.legend()
    fig.suptitle('L = 8 m: uniform and stratified pools')
    fig.tight_layout()
    fig.savefig(out/'uniform_comparison.png',dpi=160)
    plt.close(fig)
    print(json.dumps(comparisons,indent=2),flush=True)
    print('Report and plots:',destination,flush=True)


if __name__=='__main__':
    report()
