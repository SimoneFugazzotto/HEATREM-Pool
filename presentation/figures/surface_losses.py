"""Surface powers and pool/circuit/wall heating bands from complete main CSVs."""
from pathlib import Path
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from .pool_temperatures import STYLE

def from_runs(runs,output,spec):
    run=runs['stratified']
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    heater_kw=spec['plot']['heater_power_kW']
    time=run['time_s']/3600
    # Cooling of the remaining liquid differs from total outgoing vapor enthalpy.
    evaporation=(run['Q_v_W']-run['m_dot_ev_kg_s']*run['h_layers_Jkg'][-1])/1000
    convection=run['Q_conv_W']/1000
    radiation=run['Q_rad_W']/1000
    coil=run['Q_p_W']/1000

    for values in (time,evaporation,convection,radiation,coil):
        if not np.isfinite(values).all():raise ValueError('Nonfinite surface-power data')
    with plt.rc_context(STYLE):
        fig,ax=plt.subplots(figsize=(6.8,5.4))
        fig.subplots_adjust(left=.115,right=.985,top=.925,bottom=.245)
        ax.stackplot(time,evaporation,convection,radiation,
                     colors=['#17668a','#b98752','#b44927'],alpha=.85,
                     labels=['Evaporation','Convection','Radiation'])
        ax.plot(time,coil,color='#253441',lw=1.6,label=r'Coil to pool $\dot Q_p$')
        losses=evaporation+convection+radiation
        ax.fill_between(time,losses,coil,where=coil>=losses,interpolate=True,
                        facecolor=matplotlib.colors.to_rgba('#7fb0c6',.20),
                        edgecolor='#7fb0c6',hatch='///',linewidth=0,label='Pool heating',zorder=1.5)
        ax.fill_between(time,coil,heater_kw,where=heater_kw>=coil,interpolate=True,
                        facecolor=matplotlib.colors.to_rgba('#687985',.14),
                        edgecolor='#687985',hatch='\\\\\\',linewidth=0,
                        label='Circuit and wall heating',zorder=1.5)
        ax.axhline(heater_kw,color='#687985',lw=.8,ls='--',zorder=2)
        ax.text(7.95,heater_kw+.55,f'Heater power, {heater_kw:g} kW',
                color='#687985',fontsize=8.5,ha='right',va='bottom')
        ax.set(xlim=(0,8),ylim=(0,60),xlabel='Time [h]',ylabel='Power [kW]',
               title=f"Surface losses vs. coil heat, L = {spec['plot']['length_m']:g} m")
        ax.set_xticks(np.arange(0,9))
        handles,labels=ax.get_legend_handles_labels()
        order=[0,4,1,5,2,3]
        legend=fig.legend([handles[i] for i in order],[labels[i] for i in order],
                          loc='lower center',bbox_to_anchor=(.55,.025),ncol=3,fontsize=9.5,
                          handlelength=2.4,columnspacing=1.7,handletextpad=.7,labelspacing=.65)
        fig.canvas.draw()
        renderer=fig.canvas.get_renderer()
        box=legend.get_window_extent(renderer)
        assert not box.overlaps(ax.get_window_extent(renderer))
        assert not box.overlaps(ax.xaxis.label.get_window_extent(renderer))
        assert fig.bbox.contains(*box.get_points()[0]) and fig.bbox.contains(*box.get_points()[1])

        try:
            for extension in ('png','svg'):
                fig.savefig(output/f"{spec.get('output_stem','surface_losses')}.{extension}",
                            dpi=300,facecolor='white')
        finally:
            plt.close(fig)
