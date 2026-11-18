"""Resolve deck recipes and shared simulation cases without running the model."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import importlib.metadata
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_RESULTS = ROOT/'results'/'presentation'
MODEL_FILES = ('config.py','solver.py','pool.py','correlations.py')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def load_deck(name='heatrem'):
    if not name.replace('_','').replace('-','').isalnum():
        raise ValueError('Deck name must contain only letters, digits, underscores or hyphens')
    return json.loads((HERE/'decks'/f'{name}.json').read_text(encoding='utf-8'))


def selected_figures(deck, figure=None):
    if figure is not None and figure not in deck['figures']:
        raise ValueError(f'Unknown figure {figure!r}; choose from {list(deck["figures"])}')
    return {key:spec for key,spec in deck['figures'].items() if figure is None or key==figure}


def source_info():
    try:
        commit=subprocess.run(['git','-C',str(ROOT),'rev-parse','HEAD'],
                              capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError):
        commit=None
    return dict(commit=commit,model_sha256={name:sha256(ROOT/name) for name in MODEL_FILES},
                python=sys.version,packages={name:importlib.metadata.version(name)
                for name in ('numpy','scipy','iapws')})


def case_identity(inputs, length, source):
    # Labels and deck names do not affect identity: equal cases share one result.
    identity=dict(result_schema=1,length_m=length,input=inputs,
                  model_sha256=source['model_sha256'],python=source['python'],packages=source['packages'])
    return hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()


def resolve_cases(figures, duration_h=None, output_interval_s=None):
    sys.path.insert(0,str(ROOT))
    import config
    from solver import validate_input
    current={key:value for key,value in vars(config).items() if not key.startswith('_')}
    source=source_info()
    resolved={}
    for figure in figures.values():
        catalog=json.loads((HERE/'cases'/figure['case_file']).read_text(encoding='utf-8'))
        for name in figure['runs'].values():
            spec=catalog['cases'][name]
            overrides=catalog['defaults'] | spec.get('overrides',{})
            if set(overrides)-set(current):
                raise ValueError(f'{name}: unknown model input names {set(overrides)-set(current)}')
            inputs=current | overrides
            if duration_h is not None:inputs['duration_h']=duration_h
            if output_interval_s is not None:inputs['output_interval_s']=output_interval_s
            inputs=json.loads(json.dumps(inputs))
            length=spec.get('length_m',catalog['length_m'])
            validate_input(SimpleNamespace(**inputs),length)
            case=dict(name=name,length_m=length,input=inputs,source=source,
                      id=case_identity(inputs,length,source))
            if name in resolved and resolved[name]['id']!=case['id']:
                raise ValueError(f'Conflicting definitions of case {name!r}')
            resolved[name]=case
    return resolved


def case_folder(output_root, case):
    return Path(output_root)/'cases'/case['id']


def reusable(folder, case):
    path=Path(folder)/'metadata.json'
    if not path.is_file():return False
    metadata=json.loads(path.read_text(encoding='utf-8'))
    csv=Path(folder)/'runs.csv'
    from _csv_results import valid_csv
    if 'main_csv_sha256' in metadata and not valid_csv(Path(folder)/'csv',metadata['main_csv_sha256']):
        return False
    return (metadata.get('status')=='complete' and metadata.get('case_id')==case['id']
            and csv.is_file() and metadata.get('csv_sha256')==sha256(csv))


def load_saved_case(output_root, case, full=False):
    import numpy as np
    folder=case_folder(output_root,case)
    if not reusable(folder,case):
        raise ValueError(f'{case["name"]}: no compatible completed run in {folder}. '
                         'Run presentation/run.py explicitly first.')
    metadata=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    if 'main_csv_sha256' in metadata:
        from _csv_results import read_csv
        return read_csv(folder/'csv',metadata['main_csv_sha256'],case['length_m'])
    if full:
        path=folder/'full_results.npz'
        metadata=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
        if not path.is_file() or metadata.get('full_sha256')!=sha256(path):
            raise ValueError(f'{case["name"]}: verified full-state results required for profiles; '
                             'rerun with --save-full in a new --output-root')
        with np.load(path,allow_pickle=False) as arrays:
            return {name:arrays[name].copy() for name in arrays.files}
    return np.genfromtxt(folder/'runs.csv',delimiter=',',names=True,ndmin=1)
