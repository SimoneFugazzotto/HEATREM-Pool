"""Compare all six eight-hour cases with the frozen pre-translation Git revision.

python verifica/english_equivalence.py; append --quick for one minute per case.
Requires local Git history and requirements.txt dependencies. No files are changed.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import argparse
import json
import subprocess
import sys
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = '1a85273e67fe268edf6dbc8eb03d456b2ea96718'


def worker(source, output, model, length, duration):
    sys.path.insert(0, str(source))
    import config
    import solver
    english = hasattr(solver, 'simulate')
    settings = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    settings['pool_model' if english else 'modello_piscina'] = (
        model if english else {'uniform': 'uniforme', 'stratified': 'stratificata'}[model])
    if duration is not None:
        settings['duration_h' if english else 'durata_ore'] = duration
    result = (solver.simulate if english else solver.simula)(length, SimpleNamespace(**settings))
    np.savez_compressed(output, **{k: v for k, v in result.items() if isinstance(v, np.ndarray)})
    output.with_suffix('.json').write_text(json.dumps({k: v for k, v in result.items()
        if not isinstance(v, np.ndarray)}, indent=2), encoding='utf-8')


def compare(quick=False):
    names = json.loads((ROOT/'docs'/'review'/'english_names.json').read_text(encoding='utf-8'))
    assert names['reference_commit'] == REFERENCE
    (ROOT/'results').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='english_equivalence_', dir=ROOT/'results') as temporary:
        work = Path(temporary)
        original = work/'original'
        original.mkdir()
        for file in ('config.py', 'correlations.py', 'piscina.py', 'solver.py'):
            result = subprocess.run(['git', '-C', str(ROOT), 'show', f'{REFERENCE}:{file}'],
                                    capture_output=True, check=True)
            (original/file).write_bytes(result.stdout)

        def run_case(case):
            model, length = case
            files = []
            for label, source in [('original', original), ('english', ROOT)]:
                destination = work/f'{label}_{model}_L{length}.npz'
                command = [sys.executable, str(Path(__file__).resolve()), '--worker',
                           '--source', str(source), '--output', str(destination),
                           '--model', model, '--length', str(length)]
                if quick:
                    command += ['--duration-hours', str(1/60)]
                completed = subprocess.run(command, capture_output=True, text=True)
                if completed.returncode:
                    raise RuntimeError(completed.stderr)
                files.append(destination)
            with np.load(files[0]) as a, np.load(files[1]) as b:
                assert {names['results'][k] for k in a.files} == set(b.files)
                for key in a.files:
                    np.testing.assert_array_equal(a[key], b[names['results'][key]],
                                                  err_msg=f'{model}, L={length}, {key}')
                    assert a[key].dtype == b[names['results'][key]].dtype
                    assert a[key].tobytes() == b[names['results'][key]].tobytes()
                fields = len(a.files)
            a, b = [json.loads(p.with_suffix('.json').read_text(encoding='utf-8')) for p in files]
            assert a['n_valutazioni'] == b['n_evaluations']
            assert a['evento'] == 'DURATA_COMPLETATA' and b['event'] == 'DURATION_COMPLETED'
            assert len(a['avvisi']) == len(b['warnings'])
            assert a['indice_strato_tubi'] == b['tube_layer_index']
            print(f'PASS {model}, L={length} m: {fields} arrays exactly equal', flush=True)

        with ThreadPoolExecutor(max_workers=3) as executor:
            list(executor.map(run_case, [(model, length) for model in ('stratified', 'uniform')
                                        for length in (8, 10, 12)]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--source', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--output', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--model', choices=('uniform', 'stratified'), help=argparse.SUPPRESS)
    parser.add_argument('--length', type=float, help=argparse.SUPPRESS)
    parser.add_argument('--duration-hours', type=float, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        worker(args.source, args.output, args.model, args.length, args.duration_hours)
    else:
        compare(args.quick)
