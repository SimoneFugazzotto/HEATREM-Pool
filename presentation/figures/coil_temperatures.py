"""Approved inlet/outlet comparison, reading the shared normal-main CSV data."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from .pool_temperatures import STYLE

def from_runs(runs,output,spec):
    d={}
    for length in (8,10,12):
        run=runs[f'L{length}']
        if 'time_h' not in d:d['time_h']=run['time_s']/3600
        elif not np.array_equal(d['time_h'],run['time_s']/3600):
            raise ValueError('All three lengths must have identical saved times')
        for quantity in ('inlet','outlet'):
            values=run[f'{quantity}_C']
            if not np.isfinite(values).all():
                raise ValueError('Nonfinite coil temperature')
            d[f'L{length}_{quantity}_C']=values
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.15)
        curves=[]
        for length,color in ((8,'#17668a'),(10,'#b44927'),(12,'#218b79')):
            curves+=ax.plot(d['time_h'],d[f'L{length}_inlet_C'],color=color,label=f'L = {length} m')
            curves+=ax.plot(d['time_h'],d[f'L{length}_outlet_C'],color=color,ls='--')
        ax.plot([],[],color='#687985',label='coil inlet')
        ax.plot([],[],color='#687985',ls='--',label='coil outlet')
        ax.set(xlim=(0,8),ylim=(0,260),xlabel='Time [h]',ylabel='Circuit water temperature [°C]',
               title='Coil inlet and outlet temperatures')
        ax.set_xticks(np.arange(0,9))
        legend=ax.legend(loc='lower right',fontsize=9.5,ncol=2)
        fig.canvas.draw()
        box=legend.get_window_extent(fig.canvas.get_renderer())
        assert not any(line.get_path().transformed(ax.transData).intersects_bbox(box,filled=False) for line in curves)

        try:
            for extension in ('png','svg'):
                fig.savefig(output/f'coil_temperatures.{extension}',dpi=300,facecolor='white')
        finally:
            plt.close(fig)
