"""Outer-wall profile at 8 h, using complete shared normal-main CSV exports."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from .pool_temperatures import STYLE


def from_runs(runs,output,spec):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    lengths=spec['plot']['lengths_m']
    reference=runs[f'L{spec["plot"]["reference_length_m"]:g}']
    for length in lengths:
        if abs(runs[f'L{length:g}']['time_s'][-1]-8*3600)>1e-6:
            raise ValueError('Final saved profiles must be at 8 h')
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.15)
        curves=[]
        for length,color in zip(lengths,spec['plot']['colors']):
            profile=runs[f'L{length:g}']['final_coil_profile']
            x=profile['x_m']/length
            T=profile['T_w_o_C']
            active=profile['branch_0_convection_1_subcooled'].astype(bool)
            if not np.isfinite(T).all():raise ValueError('Nonfinite wall temperature')
            curves+=ax.plot(x,T,color=color,label=f'L = {length:g} m')
            ax.plot(x[active],T[active],'o',color=color,ms=3.5)
        onb=float(reference['T_ONB_C'][-1]);tb=float(reference['T_b_C'][-1])
        ax.axhline(onb,color='#b44927',lw=1,ls='--')
        ax.text(.98,onb+.4,r'$T_{\mathrm{ONB}}$',color='#b44927',ha='right',va='bottom',fontsize=11)
        ax.axhline(tb,color='#17668a',lw=1,ls=':')
        ax.text(.98,tb+.4,r'$T_b$ — tube-layer water',color='#17668a',ha='right',va='bottom',fontsize=9.5)
        ax.set(xlim=(0,1),ylim=(75,116),xlabel=r'Normalised coil coordinate $x/L$ [–]',
               ylabel=r'Outer wall $T_{w,o}$ at 8 h [°C]',
               title='Outer-wall profile at 8 h (dots: ONB active)')
        legend=ax.legend(loc='upper right',fontsize=9.5,ncol=3,handlelength=1.4,columnspacing=.9)
        fig.canvas.draw()
        box=legend.get_window_extent(fig.canvas.get_renderer())
        assert not any(line.get_path().transformed(ax.transData).intersects_bbox(box,filled=False) for line in curves)
        try:
            for extension in ('png','svg'):
                fig.savefig(output/f'outer_wall_profile.{extension}',dpi=300,facecolor='white')
        finally:
            plt.close(fig)
