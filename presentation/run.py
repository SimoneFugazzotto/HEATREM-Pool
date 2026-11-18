"""Explicit simulation runner for presentation recipes; never launched by main.py."""
from pathlib import Path
from types import SimpleNamespace
import argparse
import csv
import json
import sys
import time
from _common import (ROOT,DEFAULT_RESULTS,load_deck,selected_figures,resolve_cases,
                     case_folder,reusable,sha256,write_json)

FIELDS=('time_s','T_s_C','T_b_C','T_p_C','T_bottom_C','M_ev_kg','H_m',
        'R_E_J','R_M_kg','Q_p_W','onb_length_m')


def run_case(case,output_root,save_full=False):
    import numpy as np
    sys.path.insert(0,str(ROOT))
    from solver import simulate
    folder=case_folder(output_root,case)
    if reusable(folder,case):
        metadata=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
        if 'main_csv_sha256' not in metadata:
            # Upgrade a verified full-state cache without repeating its simulation.
            full=folder/'full_results.npz'
            if not full.is_file() or metadata.get('full_sha256')!=sha256(full):
                raise ValueError('This legacy cache has only reduced data; use a new --output-root.')
            with np.load(full,allow_pickle=False) as arrays:
                result={name:arrays[name].copy() for name in arrays.files}
            result.update(L=case['length_m'],pool_model=case['input']['pool_model'],
                mixed_convection_model=case['input']['mixed_convection_model'],
                u_m_s=case['input']['u_m_s'],event=metadata['event'])
            from _csv_results import export_csv
            metadata['main_csv_sha256']=export_csv(result,folder/'csv')
            write_json(folder/'metadata.json',metadata)
        if save_full:
            full=folder/'full_results.npz'
            if not full.is_file() or metadata.get('full_sha256')!=sha256(full):
                raise ValueError('This cached case has no verified full-state NPZ; '
                                 'choose a new --output-root with --save-full.')
        print(f'{case["name"]}: reuse {case["id"][:12]}',flush=True)
        return metadata
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f'{folder}: incomplete or altered run. Existing files are preserved; '
                         'choose a new --output-root to retry.')
    folder.mkdir(parents=True,exist_ok=True)
    write_json(folder/'input.json',dict(length_m=case['length_m'],**case['input']))
    write_json(folder/'metadata.json',dict(status='running',case_id=case['id'],case=case))
    print(f'{case["name"]}: start {case["input"]["duration_h"]:g} h, id {case["id"][:12]}',flush=True)
    start=time.perf_counter()
    try:
        result=simulate(case['length_m'],SimpleNamespace(**case['input']))
        columns={name:result['T_layers_C'][0] if name=='T_bottom_C' else result[name] for name in FIELDS}
        if not all(np.all(np.isfinite(value)) for value in columns.values()):
            raise ValueError('Nonfinite values in saved results')
        csv_path=folder/'runs.csv'
        with csv_path.open('w',newline='',encoding='utf-8') as stream:
            writer=csv.writer(stream);writer.writerow(columns);writer.writerows(zip(*columns.values()))
        times=result['time_s']
        scale=np.maximum(case['input']['Q_H_kW']*1000*times[1:],1.)
        metadata=dict(case=case,case_id=case['id'],event=result['event'],
            final_time_s=float(times[-1]),runtime_s=time.perf_counter()-start,
            warnings=result['warnings'],csv_sha256=sha256(csv_path),
            max_mass_residual_kg=float(np.max(abs(result['R_M_kg']))),
            max_energy_residual_J=float(np.max(abs(result['R_E_J']))),
            max_relative_energy_residual=float(np.max(abs(result['R_E_J'][1:])/scale)))
        if save_full:
            np.savez_compressed(folder/'full_results.npz',**{k:v for k,v in result.items() if isinstance(v,np.ndarray)})
            metadata['full_sha256']=sha256(folder/'full_results.npz')
        duration_ok=(result['event']=='DURATION_COMPLETED' and
                     abs(float(times[-1])-case['input']['duration_h']*3600)<1e-6)
        audit_ok=(metadata['max_mass_residual_kg']<1e-5 and metadata['max_relative_energy_residual']<2e-5)
        metadata['status']='complete' if duration_ok and audit_ok else 'failed'
        if metadata['status']=='complete':
            from _csv_results import export_csv
            metadata['main_csv_sha256']=export_csv(result,folder/'csv')
        write_json(folder/'metadata.json',metadata)
        if metadata['status']!='complete':
            raise ValueError('Early physical stop or failed conservation audit; case is not complete')
        print(f'{case["name"]}: complete, {metadata["runtime_s"]:.1f} s',flush=True)
        return metadata
    except Exception as error:
        write_json(folder/'failure.json',dict(error=str(error),case_id=case['id']))
        raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deck',default='heatrem')
    parser.add_argument('--figure',help='Optional figure ID from the deck recipe')
    parser.add_argument('--case',help='Optional single case from the selected figure(s)')
    parser.add_argument('--plan',action='store_true',help='Show inputs and case IDs without running')
    parser.add_argument('--duration-h',type=float,help='Explicit override for exploratory/short runs')
    parser.add_argument('--output-interval-s',type=float)
    parser.add_argument('--output-root',type=Path,default=DEFAULT_RESULTS)
    parser.add_argument('--save-full',action='store_true')
    args=parser.parse_args(argv)
    figures=selected_figures(load_deck(args.deck),args.figure)
    cases=resolve_cases(figures,args.duration_h,args.output_interval_s)
    if args.case:
        if args.case not in cases:parser.error(f'Unknown selected case: {args.case}')
        cases={args.case:cases[args.case]}
    plan=dict(deck=args.deck,figures=list(figures),cases=cases,
              output_folders={name:str(case_folder(args.output_root,case)) for name,case in cases.items()})
    if args.plan:
        print(json.dumps(plan,indent=2));return
    # Preflight every selected case before starting any new calculation.
    for case in cases.values():
        folder=case_folder(args.output_root,case)
        if folder.exists() and any(folder.iterdir()) and not reusable(folder,case):
            raise ValueError(f'Incomplete or altered run in {folder}; choose a new --output-root')
    for case in cases.values():
        run_case(case,args.output_root,args.save_full)


if __name__=='__main__':main()
