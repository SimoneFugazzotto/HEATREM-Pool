"""Approved pool-temperature comparison; drawing never launches simulations."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

STYLE = {
    'font.family':'DejaVu Sans','mathtext.fontset':'stix','font.size':10.5,
    'text.color':'#253441','axes.labelcolor':'#253441','axes.titlecolor':'#253441',
    'axes.edgecolor':'#687985','xtick.color':'#687985','ytick.color':'#687985',
    'xtick.labelcolor':'#253441','ytick.labelcolor':'#253441',
    'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.9,
    'axes.grid':True,'grid.color':'#dfe6ea','grid.linewidth':.8,
    'axes.titlesize':11,'axes.titleweight':'bold','axes.titlelocation':'center',
    'lines.linewidth':2.,'legend.frameon':False,
}

def from_csv(path,output,spec):
    d=np.genfromtxt(path,delimiter=',',names=True,ndmin=1)
    return draw(d,output,spec)

def from_runs(runs,output,spec):
    strat,uniform=runs['stratified'],runs['uniform']
    if not np.array_equal(strat['time_s'],uniform['time_s']):
        raise ValueError('Stratified and uniform runs must have identical saved times')
    fields=('time_h','T_surface_layer_C','T_mean_pool_C','T_bottom_layer_C','T_uniform_pool_C')
    d=np.rec.fromarrays((strat['time_s']/3600,strat['T_s_C'],strat['T_p_C'],
                         strat['T_bottom_C'],uniform['T_p_C']),names=fields)
    return draw(d,output,spec)

def draw(d,output,spec):
    fields=('time_h','T_surface_layer_C','T_mean_pool_C','T_bottom_layer_C','T_uniform_pool_C')
    if any(name not in d.dtype.names for name in fields):
        raise ValueError('Missing pool-temperature data columns')
    if not all(np.isfinite(d[name]).all() for name in fields):
        raise ValueError('Nonfinite pool-temperature values')
    if len(d)<2 or np.any(np.diff(d['time_h'])<=0):
        raise ValueError('Saved times must increase strictly')
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.245)
        for field,color,style,label in [
            ('T_surface_layer_C','#17668a','-','Surface layer = tube layer (mixed)'),
            ('T_mean_pool_C','#b98752','--','Mass-weighted mean'),
            ('T_bottom_layer_C','#b44927','-','Bottom layer (0–12.5 mm)'),
            ('T_uniform_pool_C','#687985',':','Uniform pool'),
        ]:
            ax.plot(d['time_h'],d[field],color=color,ls=style,label=label,lw=1.8 if style==':' else 2.)
        ax.set(xlim=(0,8),ylim=(15,85),xlabel='Time [h]',ylabel='Pool water temperature [°C]',
               title=f"Pool temperatures, L = {spec['plot']['length_m']:g} m")
        ax.set_xticks(np.arange(0,9))
        handles,labels=ax.get_legend_handles_labels()
        # Matplotlib fills legend columns vertically: this order gives the desired rows.
        order=[0,2,1,3]
        legend=fig.legend([handles[i] for i in order],[labels[i] for i in order],
            loc='lower center',bbox_to_anchor=(.55,.035),ncol=2,fontsize=9.5,
            handlelength=2.4,columnspacing=1.7,handletextpad=.7,labelspacing=.65)
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        assert not ax.get_window_extent(renderer).overlaps(legend.get_window_extent(renderer))
        assert not ax.xaxis.label.get_window_extent(renderer).overlaps(legend.get_window_extent(renderer))

        try:
            for extension in ('png','svg'):
                fig.savefig(output/f"{spec.get('output_stem','pool_temperatures')}.{extension}",dpi=300,facecolor='white')
        finally:
            plt.close(fig)
    return output/'pool_temperatures.png'
