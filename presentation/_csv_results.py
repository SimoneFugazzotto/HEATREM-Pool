"""Normal-main CSV exports and reconstruction, with per-file integrity checks."""
from pathlib import Path
import json
import numpy as np
from _common import sha256,write_json,ROOT

def export_csv(result,folder):
    # Importing main does not execute it. Use its exporter, never its plot routine.
    import sys
    sys.path.insert(0,str(ROOT))
    from main import export
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    export(result,folder)
    paths=sorted(folder.glob('*.csv'))
    return {p.name:sha256(p) for p in paths}

def valid_csv(folder,hashes):
    folder=Path(folder)
    return bool(hashes) and all((folder/name).is_file() and sha256(folder/name)==value
                               for name,value in hashes.items())

def read_csv(folder,hashes,length):
    folder=Path(folder)
    if not valid_csv(folder,hashes):
        raise ValueError(f'{folder}: incomplete or altered main CSV export')
    tag=f'L{length:g}m'.replace('.','p')
    def read(name):
        return np.genfromtxt(folder/f'{name}_{tag}.csv',delimiter=';',names=True,
                             dtype=None,encoding='utf-8-sig',ndmin=1)
    transient=read('transient')
    result={name:transient[name] for name in transient.dtype.names}
    conversions={'H_m':('H_cm',.01),'inlet_C':('T_inlet_C',1.),'outlet_C':('T_outlet_C',1.),
        'm_dot_ev_kg_s':('m_dot_ev_kg_h',1/3600)}
    for name in transient.dtype.names:
        if name.endswith('_MJ'):conversions[name[:-3]+'_J']=(name,1e6)
        elif name.endswith('_kW'):conversions[name[:-3]+'_W']=(name,1000.)
    for target,(source,factor) in conversions.items():result[target]=transient[source]*factor
    layers=read('layers');nt=len(transient)
    indices=np.unique(layers['layer_from_bottom']);n=len(indices)
    if not np.array_equal(indices,np.arange(1,n+1)) or len(layers)!=nt*n:
        raise ValueError('Invalid layer table dimensions')
    if not np.array_equal(layers['time_s'],np.repeat(transient['time_s'],n)):
        raise ValueError('Layer and transient times differ')
    if not np.array_equal(layers['layer_from_bottom'],np.tile(indices,nt)):
        raise ValueError('Layer rows are not ordered from bottom to top')
    lower=layers['z_lower_m'].reshape(nt,n).T
    upper=layers['z_upper_m'].reshape(nt,n).T
    if np.any(upper<=lower) or not np.allclose(upper[:-1],lower[1:],rtol=0,atol=1e-12):
        raise ValueError('Invalid or noncontiguous layer faces')
    result['z_faces_m']=np.vstack((lower,upper[-1]))
    for field,target in [('T_C','T_layers_C'),('mass_kg','M_layers_kg'),('h_J_kg','h_layers_Jkg')]:
        result[target]=layers[field].reshape(nt,n).T
    result['T_bottom_C']=result['T_layers_C'][0]
    result['final_coil_profile']=read('final_coil_profile')
    result['final_pool_profile']=read('final_pool_profile')
    if n>1:result['interfaces']=read('interfaces')
    return result

def load_approved_case(path):
    path=Path(path)
    metadata=json.loads((path/'metadata.json').read_text(encoding='utf-8'))
    if sha256(path/'input.json')!=metadata['input_sha256']:
        raise ValueError(f'{path}: approved input changed')
    inputs=json.loads((path/'input.json').read_text(encoding='utf-8'))
    return read_csv(path/'csv',metadata['csv_sha256'],inputs['length_m'])
