"""CSV, grafici e riepiloghi. Output sempre chiaro su troncamento/validita."""
from __future__ import annotations
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def export_run(r,out):
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    tag=f'L{r.length_m:g}m'.replace('.','p')
    path=out/f'transitorio_{tag}.csv'
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['tempo_s','tempo_h','T_piscina_C','livello_cm','massa_piscina_kg',
                         'evaporata_cumulata_kg','Q_riscaldatore_kW','Q_serpentina_kW','Q_fluido_verso_parete_kW','accumulo_parete_kW','E_accumulata_parete_MJ',
                         'T_parete_ext_max_C','T_parete_int_max_C','margine_Tsat_Tw_min_K',
                         'T_ingresso_serpentina_C','T_uscita_serpentina_C',
                         'E_evap_acc_MJ','residuo_energia_J',
                         'lunghezza_ONB_m','frazione_tubo_ONB','T_ONB_prevista_C',
                         'potenza_extra_da_boiling_kW','rapporto_CHF_saturo_proxy',
                         'stato_simulazione'])
        for j,t in enumerate(r.t_s):
            writer.writerow([float(t),float(t/3600),float(r.pool_T[j]),float(100*r.pool_level_m[j]),
                             float(r.pool_M[j]),float(r.evap_mass[j]),
                             float(r.q_heater_W[j]/1000),float(r.q_pool_W[j]/1000),
                             float(r.q_fluid_to_wall_W[j]/1000),float(r.wall_accumulation_rate_W[j]/1000),
                             float(r.wall_stored_energy_J[j]/1e6),
                             float(r.tw_o_max_C[j]),float(r.tw_i_max_C[j]),
                             float(r.wall_sat_margin_min_K[j]),
                             float(r.t_pipe[r.geometry_info['indice_ingresso_coil'],j]),
                             float(r.t_pipe[r.geometry_info['indice_uscita_coil'],j]),
                             float(r.cumulative_evap_energy_J[j]/1e6),float(r.energy_residual_J[j]),
                             float(r.onb_length_m[j]),float(r.onb_fraction[j]),
                             float(r.t_onb_C[j]),float(r.extra_heat_W[j]/1000),
                             float(r.max_chf_ratio[j]),r.event_name])
    with (out/f'profilo_finale_{tag}.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['x_m','T_fluido_C','T_parete_esterna_C','T_parete_interna_C','q_lineare_W_m',
                    'regime_0_convezione_1_subcool','q_incrementale_boiling_W_m'])
        for x,t,two,twi,q,rg,qex in zip(r.x_coil_m,r.coil_T_C[:,-1],r.coil_Tw_o_C[:,-1],r.coil_Tw_i_C[:,-1],
                                    r.coil_q_W_m[:,-1],r.coil_regime[:,-1],
                                    r.coil_boiling_extra_W_m[:,-1]):
            w.writerow([x,t,two,twi,q,int(rg),qex])
    return path


def plots(runs,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    cases=[('pool_T','Temperatura piscina [°C]','temperatura_piscina.png',1),
           ('q_pool_W','Potenza ceduta piscina [kW]','potenza_serpentina.png',1e-3),
           ('q_fluid_to_wall_W','Potenza fluido -> parete [kW]','potenza_fluido_parete.png',1e-3),
           ('wall_accumulation_rate_W','Accumulo istantaneo parete [kW]','accumulo_parete_kW.png',1e-3),
           ('wall_stored_energy_J','Energia netta accumulata parete [MJ]','energia_parete_MJ.png',1e-6),
           ('evap_mass','Massa evaporata cumulata [kg]','massa_evaporata.png',1),
           ('pool_level_m','Livello piscina [cm]','livello_piscina.png',100),
           ('tw_o_max_C','Massima temperatura parete esterna [°C]','parete_esterna_max.png',1),
           ('wall_sat_margin_min_K','T_sat locale - T_parete esterna [K]','margine_saturazione.png',1),
           ('energy_residual_J','Residuo energia [J]','residuo_energia.png',1),
           ('onb_length_m','Lunghezza con ONB stimato [m]','lunghezza_ONB.png',1),
           ('onb_fraction','Frazione tubo con ONB stimato [-]','frazione_ONB.png',1),
           ('t_onb_C','Temperatura di innesco ONB prevista [°C]','temperatura_ONB.png',1),
           ('extra_heat_W','Incremento scambio attribuito al boiling [kW], NON vapore perso',
            'potenza_incrementale_boiling.png',1e-3),
           ('max_chf_ratio','Max q/q_CHF saturo (proxy non validato) [-]','frazione_CHF.png',1)]
    for key,ylabel,name,fac in cases:
        fig,ax=plt.subplots(figsize=(9,5))
        for r in runs:
            dat=getattr(r,key)*fac
            ax.plot(r.t_s/3600,dat,label=f'L={r.length_m:g}m ({"STOP" if r.event_name!="DURATA_COMPLETATA" else "8h"})')
            if r.event_name!='DURATA_COMPLETATA':ax.plot(r.t_s[-1]/3600,dat[-1],'x',ms=8)
        ax.set(xlabel='Tempo [h]',ylabel=ylabel)
        ax.grid(True,alpha=.25);ax.legend()
        fig.tight_layout();fig.savefig(out/name,dpi=165);plt.close(fig)
    for r in runs:
        # Evolution at ends of the coil, in the stored-volume upwind model.
        j_in=int(r.geometry_info['indice_ingresso_coil'])
        j_out=int(r.geometry_info['indice_uscita_coil'])
        fig,ax=plt.subplots(figsize=(9,5))
        ax.plot(r.t_s/3600,r.t_pipe[j_in],label='Ingresso serpentina (fine mandata)')
        ax.plot(r.t_s/3600,r.t_pipe[j_out],label='Uscita serpentina (ultima cella)')
        ax.plot(r.t_s/3600,r.pool_T,label='Piscina')
        ax.set(xlabel='Tempo [h]',ylabel='Temperatura [°C]')
        ax.legend();ax.grid(True,alpha=.25);fig.tight_layout()
        fig.savefig(out/f'ingresso_uscita_L{r.length_m:g}m.png',dpi=165);plt.close(fig)
        # x-t heatmaps, expressly not CFD (pool is uniform).
        for values,label,filename in [(r.coil_T_C,'Temperatura fluido [°C]','heatmap_fluido'),
                                      (r.coil_Tw_o_C,'Temperatura parete esterna [°C]','heatmap_parete'),
                                      (r.coil_q_W_m/1000,'Calore ceduto al metro [kW/m]','heatmap_scambio'),
                                      (r.coil_regime,'Regime: 0 NC, 1 boiling sottoraffreddato','heatmap_regime'),
                                      (r.coil_boiling_extra_W_m/1000,'Incremento scambio da boiling [kW/m]','heatmap_incremento_boiling')]:
            fig,ax=plt.subplots(figsize=(10,4.5))
            im=ax.pcolormesh(r.x_coil_m,r.t_s/3600,values.T,shading='auto')
            fig.colorbar(im,ax=ax,label=label)
            ax.set(xlabel='Ascissa serpentina [m]',ylabel='Tempo [h]',title=label+' — modello 1D')
            fig.tight_layout();fig.savefig(out/f'{filename}_L{r.length_m:g}m.png',dpi=165);plt.close(fig)
        fig,ax=plt.subplots(figsize=(9,5))
        k=[0,len(r.t_s)//2,len(r.t_s)-1]
        for j in sorted(set(k)):
            ax.plot(r.x_coil_m,r.coil_T_C[:,j],label=f'Fluido {r.t_s[j]/3600:.2f}h')
            ax.plot(r.x_coil_m,r.coil_Tw_o_C[:,j],ls=':',label=f'Parete {r.t_s[j]/3600:.2f}h')
        ax.axhline(r.pool_T[-1],ls='--',color='gray',label='Piscina finale')
        ax.set(xlabel='Ascissa serpentina [m]',ylabel='Temperatura [°C]')
        ax.grid(True,alpha=.25);ax.legend(ncol=2,fontsize=8)
        fig.tight_layout();fig.savefig(out/f'profili_L{r.length_m:g}m.png',dpi=165);plt.close(fig)


def summary(runs,out):
    path=Path(out)/'riepilogo_transitori.csv'
    rows=[]
    for r in runs:
        E_in=r.q_heater_W[0]*r.t_final_s
        maxres=float(np.max(abs(r.energy_residual_J)))
        row={'L_serpentina_m':r.length_m,'fine_h':r.t_final_s/3600,'evento':r.event_name,
             'T_pool_finale_C':r.pool_T[-1],'livello_finale_cm':100*r.pool_level_m[-1],
             'evaporata_kg':r.evap_mass[-1], 'Q_pool_finale_kW':r.q_pool_W[-1]/1000,
             'T_w_ext_max_C':max(r.tw_o_max_C),
             'min_margine_Tsat_Tw_K':min(r.wall_sat_margin_min_K),
             'massimo_residuo_energetico_J':maxres,
             'energia_parete_finale_MJ':float(r.wall_stored_energy_J[-1]/1e6),
             'capacita_termica_parete_J_K':r.geometry_info['capacita_termica_parete_J_K'],
             'massimo_residuo_rispetto_a_energia_entrante':maxres/max(E_in,1),
             'warning':' | '.join(r.flags),
             'vol_secondario_litri':r.geometry_info['volume_secondario_m3']*1000,
             'primo_ONB_h':float(r.t_s[np.flatnonzero(r.onb_length_m>0)[0]]/3600)
                        if np.any(r.onb_length_m>0) else '',
             'lunghezza_ONB_finale_m':float(r.onb_length_m[-1]),
             'frazione_ONB_finale':float(r.onb_fraction[-1]),
             'potenza_extra_da_boiling_finale_kW':float(r.extra_heat_W[-1]/1000),
             'max_q_su_CHF_saturo':float(np.max(r.max_chf_ratio))}
        rows.append(row)
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
    return path
