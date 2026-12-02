"""Ordinary simulation plots: adaptive axes, current cases only, no extra runs."""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from heatrem_style import BLUE, HEAT, TEAL, METAL, GRAY, INK, length_colors


def _save(fig, folder, name):
    try:
        fig.savefig(Path(folder)/f'{name}.png', dpi=160, facecolor='white')
    finally:
        plt.close(fig)


def _figure(title, ylabel, xlabel='Time [h]'):
    fig, ax = plt.subplots(figsize=(8, 5.6))
    fig.subplots_adjust(left=.13, right=.96, top=.90, bottom=.28)
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    return fig, ax


def _legend(fig, ax, columns=3, handles=None):
    if handles is None:
        handles, labels = ax.get_legend_handles_labels()
    else:
        labels = [h.get_label() for h in handles]
    if handles:
        fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(.54,.035),
                   ncol=min(columns,len(handles)), fontsize=9, columnspacing=1.5)


def _line(ax, r, values, color, **kwargs):
    line, = ax.plot(r['time_s']/3600, values, color=color, **kwargs)
    if r['event'] != 'DURATION_COMPLETED':
        ax.plot(r['time_s'][-1]/3600, values[-1], 'x', ms=8, color=color)
    return line


def _pool_curves(ax,r):
    if r['pool_model']=='uniform':
        ax.plot(r['time_s']/3600,r['T_p_C'],color=BLUE,label='Uniform pool')
        return
    mixed=np.allclose(r['T_s_C'],r['T_b_C'],rtol=0,atol=1e-6)
    curves=[(r['T_s_C'],BLUE,'-', 'Surface layer = tube layer (mixed)' if mixed else 'Surface layer'),
            (r['T_layers_C'][0],HEAT,'-','Bottom layer'),
            (r['T_p_C'],METAL,'--','Mass-weighted mean')]
    if not mixed:curves.append((r['T_b_C'],TEAL,'-.','Tube layer'))
    for values,color,style,label in curves:
        _line(ax,r,values,color,ls=style,label=label)


def _profiles(ax,r):
    times=r['time_s']
    targets=np.linspace(times[0],times[-1],6)[1:]
    indices=np.unique([np.argmin(abs(times-t)) for t in targets])
    for j,color in zip(indices,plt.get_cmap('Blues')(np.linspace(.35,.9,len(indices)))):
        temperatures=r['T_layers_C'][:,j]
        faces=r['z_faces_m'][:,j]*100
        ax.plot(np.repeat(temperatures,2),np.repeat(faces,2)[1:-1],
                color=color,label=f'{times[j]/3600:g} h')
        ax.plot(temperatures[-1],faces[-1],'o',ms=3,color=color)
    if r['pool_model']=='stratified':
        i=r['tube_layer_index']
        lo,hi=r['z_faces_m'][i:i+2,0]*100
        ax.axhspan(lo,hi,color=METAL,alpha=.16,zorder=0)
        ax.text(.02,(lo+hi)/2,'tube layer',transform=ax.get_yaxis_transform(),
                color=METAL,fontsize=8,va='center')
    ax.set_ylim(bottom=0)


def draw_ambient(run, folder, area_m2, *, weather_rows=None):
    """Draw the ambient inputs and cumulative rain in a single run's time frame."""
    time_h = np.asarray(run['time_s'])/3600.
    weather = run['weather']
    if weather_rows:
        visible = max(1, min(len(weather_rows), int(np.ceil(time_h[-1]))))
        rows = weather_rows[:visible]
        forcing_h = np.append(np.arange(visible), time_h[-1])

        def held(key):
            return np.array([row[key] for row in rows] + [rows[-1][key]])

        weather = {key: held(key) for key in weather}
        solar = held('solar_irradiance_W_m2')
    else:
        forcing_h = time_h
        solar = np.asarray(run['Q_solar_incident_W'])/area_m2

    incoming_longwave = 5.670374419e-8*(weather['T_r_C']+273.15)**4
    rain = np.asarray(run.get('rain_mm_h', np.zeros_like(time_h)))
    rain_time = time_h
    rain_label = 'Applied rainfall'
    if weather_rows and all('rain_mm_h' in row for row in rows):
        rain = held('rain_mm_h')
        rain_time = forcing_h
        rain_label = 'Weather rainfall'
    collected = run.get('M_rain_kg', np.zeros_like(time_h))
    groups = (
        ('air_conditions', 'Air conditions', 2, (
            ('Air temperature', '°C', forcing_h, weather['T_a_C'], HEAT, True, None),
            ('Relative humidity', '%', forcing_h, 100*weather['relative_humidity'], TEAL, True, None),
            ('Wind over the pool', 'm/s', forcing_h, weather['u_m_s'], BLUE, True, 0),
            ('Atmospheric pressure', 'hPa', forcing_h, weather['p_a_Pa']/100, METAL, True, None),
        )),
        ('radiation_conditions', 'Incident radiation', 1, (
            ('Global horizontal shortwave', 'W/m²', forcing_h, solar, METAL, True, 0),
            ('Equivalent incoming longwave', 'W/m²', forcing_h, incoming_longwave, HEAT, True, None),
        )),
        ('precipitation', 'Precipitation', 1, (
            (rain_label, 'mm/h', rain_time, rain, BLUE, True, 0),
            ('Rain collected by the pool', 'kg', time_h, collected, TEAL, False, 0),
        )),
    )
    ambient_folder = Path(folder)/'ambient conditions'
    ambient_folder.mkdir(parents=True, exist_ok=True)
    for filename, title, columns, panels in groups:
        fig, axes = plt.subplots(len(panels)//columns, columns, sharex=True,
                                 figsize=(9, 5.4), layout='constrained')
        for ax, (label, unit, times, values, color, hourly, lower) in zip(axes.flat, panels):
            ax.plot(times, values, color=color, drawstyle='steps-post' if hourly else 'default')
            ax.set(title=label, ylabel=unit, ylim=(lower, None))
            ax.ticklabel_format(axis='y', useOffset=False)
        fig.suptitle(title, fontweight='bold')
        fig.supxlabel('Time [h]')
        _save(fig, ambient_folder, filename)


def draw(runs,folder,parameters, *, weather_rows=None):
    """Draw provided results; parameters are those used for the current run."""
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    if not runs:return
    longest = max(runs, key=lambda run: run['time_s'][-1])
    if 'weather' in longest:
        draw_ambient(longest, folder, parameters.b_m*parameters.l_m, weather_rows=weather_rows)
    colors=length_colors(r['L'] for r in runs)
    histories = [
        ('T_p_C',1,'Pool water temperature [°C]','pool_temperature','Pool mean temperature'),
        ('T_s_C',1,'Water temperature [°C]','surface_temperature','Water surface temperature'),
        ('Q_p_W',.001,'Power [kW]','pool_power','Coil to pool heat rate'),
        ('Q_w_storage_W',.001,'Power [kW]','wall_storage','Wall thermal storage rate'),
        ('Q_conv_W',.001,'Power [kW]','surface_convection','Surface convection'),
        ('Q_rad_W',.001,'Power [kW]','surface_radiation','Net longwave radiation'),
        ('M_ev_kg',1,'Evaporated water [kg]','evaporated_mass','Cumulative evaporation'),
        ('H_m',100,'Water level [cm]','pool_level','Pool water level'),
        ('onb_length_m',1,'ONB active coil length [m]','onb_length','ONB active coil length'),
        ('R_E_J',1,'Energy balance residual [J]','energy_balance','Energy balance residual')]
    if any(np.any(r.get('Q_solar_incident_W', 0)) for r in runs):
        histories.append(('Q_solar_W', .001, 'Power [kW]', 'solar_absorbed',
                          'Absorbed shortwave radiation'))
    for key,scale,label,name,title in histories:
        fig,ax=_figure(title,label)
        for r in runs:_line(ax,r,r[key]*scale,colors[r['L']],label=f'L = {r["L"]:g} m')
        _legend(fig,ax);_save(fig,folder,name)

    fig,ax=_figure('ONB active coil fraction','ONB active fraction of coil [%]')
    for r in runs:_line(ax,r,100*r['onb_length_m']/r['L'],colors[r['L']],label=f'L = {r["L"]:g} m')
    ax.set_ylim(bottom=0);_legend(fig,ax);_save(fig,folder,'onb_fraction')

    fig,ax=_figure('Coil inlet and outlet temperatures','Temperature [°C]')
    handles=[]
    for r in runs:
        color=colors[r['L']]
        for key,ls in [('inlet_C','-'),('outlet_C','--')]:_line(ax,r,r[key],color,ls=ls)
        handles.append(Line2D([],[],color=color,label=f'L = {r["L"]:g} m'))
    handles.extend([Line2D([],[],color=INK,label='Coil inlet'),Line2D([],[],color=INK,ls='--',label='Coil outlet')])
    _legend(fig,ax,handles=handles);_save(fig,folder,'coil_temperatures')

    fig,rate=_figure('Water evaporation','Evaporation rate [kg/h]')
    fig.subplots_adjust(right=.87)
    mass=rate.twinx();mass.grid(False);mass.spines['right'].set_visible(True)
    mass.set_ylabel('Evaporated water [kg]')
    handles=[]
    for r in runs:
        color=colors[r['L']]
        _line(rate,r,3600*r['m_dot_ev_kg_s'],color)
        _line(mass,r,r['M_ev_kg'],color,ls='--')
        handles.append(Line2D([],[],color=color,label=f'L = {r["L"]:g} m'))
    handles.extend([Line2D([],[],color=GRAY,label='Evaporation rate'),Line2D([],[],color=GRAY,ls='--',label='Cumulative evaporation')])
    rate.set_ylim(bottom=0);mass.set_ylim(bottom=0)
    _legend(fig,rate,handles=handles);_save(fig,folder,'water_evaporation')

    for r in runs:
        L=r['L'];tag=f'L{L:g}m'
        fig,ax=_figure(f'Pool temperatures, L = {L:g} m','Pool water temperature [°C]')
        _pool_curves(ax,r);_legend(fig,ax,2);_save(fig,folder,f'pool_temperatures_{tag}')
        fig,ax=_figure(f'Vertical profiles, L = {L:g} m','Elevation above floor [cm]','Temperature [°C]')
        _profiles(ax,r);_legend(fig,ax);_save(fig,folder,f'vertical_profiles_{tag}')

        # Keep the existing combined diagnostic filenames for ordinary users.
        fig,axes=plt.subplots(1,2,figsize=(12,5.3))
        for key,label,color,ls in [('inlet_C','Coil inlet',HEAT,'-'),('outlet_C','Coil outlet',METAL,'--'),('T_b_C','Tube-layer water',BLUE,'-')]:
            _line(axes[0],r,r[key],color,ls=ls,label=label)
        for key,label,color,ls in [('T_coil_C','Fluid',BLUE,'-'),('T_w_i_C','Inner wall',METAL,'--'),('T_w_o_C','Outer wall',HEAT,'-')]:
            axes[1].plot(r['x_m'],r[key][:,-1],color=color,ls=ls,label=label)
        axes[0].set(title='Coil inlet and outlet',xlabel='Time [h]',ylabel='Temperature [°C]')
        axes[1].set(title=f'Coil profile at {r["time_s"][-1]/3600:g} h',xlabel='Coil coordinate [m]',ylabel='Temperature [°C]')
        for ax in axes:ax.legend(loc='upper center',bbox_to_anchor=(.5,-.20),ncol=2,fontsize=9)
        fig.suptitle(f'Coil temperatures, L = {L:g} m',fontsize=11,fontweight='bold')
        fig.subplots_adjust(left=.07,right=.98,top=.84,bottom=.29,wspace=.25)
        _save(fig,folder,f'coil_{tag}')
        fig,axes=plt.subplots(1,2,figsize=(12,5.3))
        _pool_curves(axes[0],r);_profiles(axes[1],r)
        axes[0].set(title='Pool temperatures',xlabel='Time [h]',ylabel='Water temperature [°C]')
        axes[1].set(title='Vertical profiles',xlabel='Temperature [°C]',ylabel='Elevation above floor [cm]')
        for ax in axes:ax.legend(loc='upper center',bbox_to_anchor=(.5,-.20),ncol=2 if ax is axes[0] else 3,fontsize=8)
        fig.suptitle(f'Pool thermal evolution, L = {L:g} m',fontsize=11,fontweight='bold')
        fig.subplots_adjust(left=.07,right=.98,top=.84,bottom=.29,wspace=.25)
        _save(fig,folder,f'layers_{tag}')

        fig,ax=_figure(f'Outer wall profile at {r["time_s"][-1]/3600:g} h, L = {L:g} m','Temperature [°C]','Coil coordinate [m]')
        x=r['x_m'];wall=r['T_w_o_C'][:,-1];active=r['onb_active'][:,-1].astype(bool)
        ax.plot(x,wall,color=HEAT,label='Outer wall')
        ax.plot(x[active],wall[active],'o',color=HEAT,ms=4,label='ONB active')
        ax.axhline(r['T_b_C'][-1],color=BLUE,ls=':',label='Tube-layer water')
        ax.axhline(r['T_ONB_C'][-1],color=GRAY,ls='--',label=r'$T_{\mathrm{ONB}}$')
        _legend(fig,ax,2);_save(fig,folder,f'outer_wall_profile_{tag}')

        solar = np.asarray(r.get('Q_solar_W', np.zeros_like(r['time_s'])))/1000
        sunny = bool(np.any(solar))
        title = 'Pool energy flows' if sunny else 'Surface losses vs. coil heat'
        fig,ax=_figure(f'{title}, L = {L:g} m','Power [kW]')
        t=r['time_s']/3600
        evaporation=(r['Q_v_W']-r['m_dot_ev_kg_s']*r['h_layers_Jkg'][-1])/1000
        convection=r['Q_conv_W']/1000;radiation=r['Q_rad_W']/1000
        coil=r['Q_p_W']/1000;heater=parameters.Q_H_kW
        ax.stackplot(t,evaporation,convection,radiation,colors=[BLUE,METAL,HEAT],alpha=.85,labels=['Evaporation','Convection','Longwave radiation'])
        ax.plot(t,coil,color=INK,label='Coil to pool')
        pool_input = coil + solar
        if sunny:
            ax.plot(t, solar, color=TEAL, label='Absorbed solar')
            ax.plot(t, pool_input, color=INK, ls='--', label='Total pool input')
        losses=evaporation+convection+radiation
        ax.fill_between(t,losses,pool_input,where=pool_input>=losses,interpolate=True,facecolor='#7fb0c633',edgecolor='#7fb0c6',hatch='///',linewidth=0,label='Pool heating')
        ax.fill_between(t,coil,heater,where=heater>=coil,interpolate=True,facecolor='#68798524',edgecolor=GRAY,hatch='\\\\\\',linewidth=0,label='Circuit and wall heating')
        ax.axhline(heater,color=GRAY,ls='--',lw=.8)
        ax.text(.99,1.025,f'Heater power, {heater:g} kW',transform=ax.transAxes,ha='right',fontsize=8,color=GRAY)
        _legend(fig,ax,3)
        ax.set_ylim(bottom=min(0,float(np.min(losses)),float(np.min(coil))))
        _save(fig,folder,f'surface_losses_{tag}')
