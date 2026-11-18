"""Approved ONB-active coil fraction from complete saved main CSVs."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from .pool_temperatures import STYLE

def from_runs(data,output,spec):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    runs={L:data[f'L{L}'] for L in (8,10,12)}
    for L,run in runs.items():
        fraction=run['onb_length_m']/L
        if not np.isfinite(fraction).all() or not np.all((fraction>=0)&(fraction<=1)):
            raise ValueError('Invalid saved ONB-active fraction')
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.15)
        curves=[]
        for L,color in ((8,'#17668a'),(10,'#b44927'),(12,'#218b79')):
            run=runs[L]
            curves+=ax.plot(run['time_s']/3600,100*run['onb_length_m']/L,
                            color=color,label=f'L = {L} m')
        ax.set(xlim=(0,8),ylim=(0,50),xlabel='Time [h]',
               ylabel='ONB active fraction of coil [%]',title='ONB active coil length')
        ax.set_xticks(np.arange(0,9))
        ax.set_yticks(np.arange(0,51,10))
        legend=ax.legend(loc='upper left',fontsize=9.5)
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
                fig.savefig(output/f'onb_extent.{extension}',dpi=300,facecolor='white')
        finally:
            plt.close(fig)
