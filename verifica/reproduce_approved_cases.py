"""Rerun the approved presentation cases with the current code and compare the CSVs.

python verifica/reproduce_approved_cases.py                    # six thermal cases
python verifica/reproduce_approved_cases.py thermal_uniform_L8  # selected cases

Each case reads presentation/data/cases/<case>/input.json, runs solver.simulate
with the current defaults for settings absent from that file, exports the
standard main CSVs to a temporary folder and compares them column by column
with the approved CSVs. Approved data and config.py are not modified.
Conservation residuals (R_E_J, R_M_kg) are reported separately, because they
are round-off quantities close to zero.
"""
from pathlib import Path
from types import SimpleNamespace
import csv
import json
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'presentation'))
from solver import simulate                 # noqa: E402
from _csv_results import export_csv         # noqa: E402

CASES = ('thermal_uniform_L8', 'thermal_uniform_L10', 'thermal_uniform_L12',
         'thermal_stratified_L8', 'thermal_stratified_L10', 'thermal_stratified_L12')
RESIDUALS = ('R_E_J', 'R_M_kg')
SMALL = 1e-3   # below this magnitude, report absolute instead of relative differences


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f, delimiter=';'))
    return rows[0], rows[1:]


def compare(approved_folder, new_folder):
    worst_rel = (0.0, '')
    worst_abs = (0.0, '')
    worst_res = (0.0, '')
    notes = []
    for old_file in sorted(approved_folder.glob('*.csv')):
        new_file = new_folder/old_file.name
        if not new_file.is_file():
            notes.append(f'missing {old_file.name}')
            continue
        h_old, old = read(old_file)
        h_new, new = read(new_file)
        if len(old) != len(new):
            notes.append(f'{old_file.name}: {len(old)} rows approved, {len(new)} now')
        added = sorted(set(h_new)-set(h_old))
        if added:
            notes.append(f'{old_file.name}: new columns {added}')
        for column in h_old:
            if column not in h_new:
                notes.append(f'{old_file.name}: column {column} no longer exported')
                continue
            i, j = h_old.index(column), h_new.index(column)
            for row_old, row_new in zip(old, new):
                a, b = row_old[i], row_new[j]
                if a == b:
                    continue
                try:
                    x, y = float(a), float(b)
                except ValueError:
                    notes.append(f'{old_file.name}: {column} text {a!r} -> {b!r}')
                    break
                where = f'{old_file.name}:{column}'
                if column in RESIDUALS:
                    if abs(x-y) > worst_res[0]:
                        worst_res = (abs(x-y), where)
                elif abs(x) > SMALL:
                    if abs(x-y)/abs(x) > worst_rel[0]:
                        worst_rel = (abs(x-y)/abs(x), where)
                elif abs(x-y) > worst_abs[0]:
                    worst_abs = (abs(x-y), where)
    return worst_rel, worst_abs, worst_res, notes


def main(cases):
    for name in cases:
        folder = ROOT/'presentation'/'data'/'cases'/name
        inputs = json.loads((folder/'input.json').read_text(encoding='utf-8'))
        length = json.loads((folder/'metadata.json').read_text(encoding='utf-8'))['length_m']
        start = time.time()
        result = simulate(length, SimpleNamespace(**inputs))
        result.update(L=length, pool_model=inputs['pool_model'],
                      mixed_convection_model=inputs['mixed_convection_model'],
                      u_m_s=inputs['u_m_s'])
        with tempfile.TemporaryDirectory() as tmp:
            export_csv(result, Path(tmp)/'csv')
            rel, absolute, residual, notes = compare(folder/'csv', Path(tmp)/'csv')
        print(f'{name}: {time.time()-start:.0f} s, event {result["event"]}, '
              f'evaporation {result.get("evaporation_model", "shah")}')
        print(f'  max relative difference (|value| > {SMALL:g}): {rel[0]:.1e} {rel[1]}')
        print(f'  max absolute difference (|value| <= {SMALL:g}): {absolute[0]:.1e} {absolute[1]}')
        print(f'  max absolute difference of residuals: {residual[0]:.1e} {residual[1]}')
        for note in notes:
            print(f'  note: {note}')
        sys.stdout.flush()


if __name__ == '__main__':
    main(sys.argv[1:] or CASES)
