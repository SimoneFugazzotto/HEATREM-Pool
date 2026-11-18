"""Vertical profiles from saved layer temperatures and moving layer faces."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from .pool_temperatures import STYLE

def profile_data(run,hours):
    rows=[]
    for hour in hours:
        matches=np.flatnonzero(np.isclose(run['time_s'],hour*3600,rtol=0,atol=1e-6))
        if len(matches)!=1:
            raise ValueError(f'Exactly one saved profile required at {hour:g} h; no interpolation')
        i=int(matches[0]);faces=run['z_faces_m'][:,i]*100;temps=run['T_layers_C'][:,i]
        if len(faces)!=len(temps)+1 or np.any(np.diff(faces)<=0):
            raise ValueError('Invalid layer faces')
        rows.extend((hour,j,faces[j],faces[j+1],temps[j]) for j in range(len(temps)))
    return np.rec.fromrecords(rows,names='time_h,layer_index,z_bottom_cm,z_top_cm,T_C')

def from_csv(path,output,spec):
    return draw(np.genfromtxt(path,delimiter=',',names=True,ndmin=1),output,spec)

def from_runs(runs,output,spec):
    return draw(profile_data(runs['stratified'],spec['plot']['hours']),output,spec)

def draw(d,output,spec):
    if not all(np.isfinite(d[name]).all() for name in d.dtype.names):
        raise ValueError('Nonfinite profile values')
    for hour in spec['plot']['hours']:
        p=d[d['time_h']==hour]
        if len(p)<1 or np.any(p['z_top_cm']<=p['z_bottom_cm']):
            raise ValueError('Missing or invalid profile')
        if not np.allclose(p['z_top_cm'][:-1],p['z_bottom_cm'][1:],rtol=0,atol=1e-9):
            raise ValueError('Noncontiguous layers')
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.15)
        for hour,color in zip((1,2,4,6,8),('#9fc3d4','#5c9bb6','#17668a','#0f4a66','#253441')):
            p=d[d['time_h']==hour]
            z=np.append(p['z_bottom_cm'],p['z_top_cm'][-1])
            ax.plot(np.repeat(p['T_C'],2),np.repeat(z,2)[1:-1],color=color,label=f'{hour} h')
            ax.plot(p['T_C'][-1],p['z_top_cm'][-1],'o',color=color,ms=4,zorder=3)
        ax.axhspan(*spec['plot']['tube_layer_cm'],color='#f0ddc6',alpha=.55,lw=0,zorder=0)
        ax.text(17,8.0,'tube layer',fontsize=9.5,color='#b98752',va='center')
        ax.set(xlim=(15,85),ylim=(0,31),xlabel='Temperature [°C]',
               ylabel='Elevation above floor [cm]',title=f"Vertical profiles, L = {spec['plot']['length_m']:g} m")
        ax.set_xticks(np.arange(20,81,10))
        ax.set_yticks(np.arange(0,31,5))
        legend=ax.legend(loc='upper left',fontsize=9.5)
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        box=legend.get_window_extent(renderer)
        for line in ax.lines:
            assert not line.get_path().transformed(ax.transData).intersects_bbox(box,filled=False)

        try:
            for extension in ('png','svg'):
                fig.savefig(output/f"{spec.get('output_stem','vertical_profiles')}.{extension}",
                            dpi=300,facecolor='white')
        finally:
            plt.close(fig)
