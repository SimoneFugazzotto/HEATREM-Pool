"""Approved pool water level from shared complete main CSV exports."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from .pool_temperatures import STYLE

def from_runs(runs,output,spec):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    data={L:runs[f'L{L}'] for L in (8,10,12)}
    uniform=runs['uniform']
    for run in [*data.values(),uniform]:
        if not np.array_equal(run['time_s'],data[10]['time_s']):
            raise ValueError('All level histories require identical saved times')
        if not np.isfinite(run['H_m']).all():raise ValueError('Nonfinite water level')
        if not np.allclose(run['H_m'],run['z_faces_m'][-1],rtol=0,atol=1e-12):
            raise ValueError('Saved level differs from the actual upper layer face')
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.15)
        curves=[]
        for L,color in ((8,'#17668a'),(10,'#b44927'),(12,'#218b79')):
            curves+=ax.plot(data[L]['time_s']/3600,data[L]['H_m']*100,color=color,
                           label=f'stratified, L = {L} m')
        curves+=ax.plot(uniform['time_s']/3600,uniform['H_m']*100,color='#687985',
                       ls=':',lw=1.8,label='uniform, L = 10 m')
        ax.set(xlim=(0,8),ylim=(26.5,30.5),xlabel='Time [h]',ylabel='Water level [cm]',
               title='Pool water level')
        ax.set_xticks(np.arange(0,9))
        ax.set_yticks(np.arange(26.5,30.51,.5))
        legend=ax.legend(loc='lower left',fontsize=9.5)
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        box=legend.get_window_extent(renderer)
        for line in curves:
            assert not line.get_path().transformed(ax.transData).intersects_bbox(box,filled=False)
        for artist in (ax.title,ax.xaxis.label,ax.yaxis.label):
            bounds=artist.get_window_extent(renderer)
            assert fig.bbox.contains(*bounds.get_points()[0]) and fig.bbox.contains(*bounds.get_points()[1])

        try:
            for extension in ('png','svg'):
                fig.savefig(output/f'pool_level.{extension}',dpi=300,facecolor='white')
        finally:
            plt.close(fig)
