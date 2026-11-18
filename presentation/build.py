"""Regenerate presentation figures from approved data or explicit saved runs.

This command never starts a simulation and never overwrites approved assets.
"""
from pathlib import Path
import argparse
import copy
import importlib
from _common import (HERE,DEFAULT_RESULTS,load_deck,selected_figures,resolve_cases,
                     load_saved_case,sha256,write_json)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deck',default='heatrem')
    parser.add_argument('--figure')
    parser.add_argument('--source',choices=('approved','runs'),default='approved')
    parser.add_argument('--duration-h',type=float)
    parser.add_argument('--output-interval-s',type=float)
    parser.add_argument('--output-root',type=Path,default=DEFAULT_RESULTS)
    args=parser.parse_args(argv)
    if args.source=='approved' and (args.duration_h is not None or args.output_interval_s is not None):
        parser.error('Duration/output overrides apply only to --source runs')
    deck=load_deck(args.deck)
    figures=selected_figures(deck,args.figure)
    cases=resolve_cases(figures,args.duration_h,args.output_interval_s) if args.source=='runs' else None
    for name,spec in figures.items():
        module=importlib.import_module('figures.'+spec['module'])
        folder=args.output_root/'figures'/args.deck/args.source
        if args.source=='approved':
            if spec.get('approved_cases'):
                from _csv_results import load_approved_case
                runs={alias:load_approved_case(HERE/'data'/relative)
                      for alias,relative in spec['approved_cases'].items()}
                module.from_runs(runs,folder,spec)
                write_json(folder/f'{name}_source.json',dict(source='approved_main_csv',
                    cases=spec['approved_cases'],provenance=spec['provenance']))
                print(name,'->',folder)
                continue
            data=HERE/'data'/spec['approved_data']
            if sha256(data)!=spec['approved_data_sha256']:
                raise ValueError(f'{data}: approved data changed; review before replacing the reference')
            module.from_csv(data,folder,spec)
            provenance=dict(source='approved',data=spec['approved_data'],sha256=sha256(data),
                            provenance=spec['provenance'])
        else:
            runs={alias:load_saved_case(args.output_root,cases[case_name],full=spec.get('requires_full',False))
                  for alias,case_name in spec['runs'].items()}
            actual=copy.deepcopy(spec)
            for case_spec in actual['plot'].get('cases',[]):
                case_spec['input']=cases[spec['runs'][case_spec['name']]]['input']
            module.from_runs(runs,folder,actual)
            provenance=dict(source='runs',case_ids={alias:cases[n]['id'] for alias,n in spec['runs'].items()})
        write_json(folder/f'{name}_source.json',provenance)
        print(name,'->',folder)


if __name__=='__main__':main()
