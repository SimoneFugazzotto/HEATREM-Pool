"""Confronti di griglia e figure dai risultati salvati, senza nuove corse."""
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path('verification_results');data={p.parent.name:json.loads(p.read_text()) for p in root.glob('*/metrics.json')}
comparisons={}
for L in (8,12):
 for a,b in [('base','step'),('step','tol'),('tol','space')]:
  if f'L{L}_{b}' not in data:continue
  da,db=[data[f'L{L}_{k}'] for k in (a,b)]
  comparisons[f'L{L}_{a}_to_{b}']={
   'pool_delta_K':db['pool_final_C']-da['pool_final_C'],
   'qpool_delta_W':db['qpool_final_W']-da['qpool_final_W'],
   'max_final_wall_delta_K':float(max(abs(np.interp(da['x'],db['x'],db['two'])-da['two']))),
   'max_final_qline_delta_W_m':float(max(abs(np.interp(da['x'],db['x'],db['q'])-da['q'])))}
(root/'comparisons.json').write_text(json.dumps(comparisons,indent=2))
fig,ax=plt.subplots(2,2,figsize=(12,8))
for L in (8,12):
 for v,ls in [('base','-'),('tol','--'),('space',':')]:
  k=f'L{L}_{v}'
  if k not in data:continue
  d=data[k];table=np.genfromtxt(root/k/f'transitorio_L{L}m.csv',delimiter=';',names=True,encoding='utf-8-sig',dtype=None)
  ax[0,0].plot(table['tempo_s']/3600,table['T_piscina_C'],ls,label=k)
  ax[0,1].plot(d['x'],d['two'],ls,label=k)
  ax[1,0].plot(d['x'],d['q'],ls,label=k)
  ax[1,1].plot(table['tempo_s']/3600,table['residuo_energia_J'],ls,label=k)
for a,(xl,yl) in zip(ax.flat,[('Tempo [h]','Piscina [°C]'),('x [m]','Parete esterna finale [°C]'),('x [m]','Flusso lineare finale [W/m]'),('Tempo [h]','Residuo globale [J]')]):
 a.set(xlabel=xl,ylabel=yl);a.grid(alpha=.3);a.legend(fontsize=8)
fig.tight_layout();fig.savefig(root/'verifica_8_12.png',dpi=160)
for k,d in data.items():
 print(k, 'upward_final_Tw_steps',int(np.sum(np.diff(d['two'])>0)), 'Qwall',d['wallrate_final_W'],'Twmax',d['wall_outer_max_C'],'fluidmax',d['inner_max_C'])
print(json.dumps(comparisons,indent=2))
