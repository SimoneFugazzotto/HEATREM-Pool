"""Modello ridotto dinamico di energia del secondario equivalente + piscina 0D.

Discretizzazione FV upwind: m_ref_i * d h_i/dt = mdot (h_up-h_i) + Qheater_i-Qpool_i.
L'uso di m_ref costante rappresenta una ASSUNZIONE quasi-incomprimibile.
NON e' un modello comprimibile a pressione imposta che soddisfa simultaneamente EOS e continuita.
Due nodi termici per cella serpentina (superfici interna/esterna).
Equazioni conservative C_i*dTwi/dt=Qfluido-Qcond, C_o*dTwo/dt=Qcond-Qpiscina.
La parete ha inerzia e conduzione; NON e' imposta Qfluido=Qpiscina localmente.
"""
from __future__ import annotations
import numpy as np
import math
from dataclasses import dataclass
from scipy.integrate import solve_ivp
from config import validate
from thermo import Table
from pool import Pool
from boiling import ExternalBoiling

@dataclass
class SimResult:
    length_m: float
    t_s: np.ndarray
    h_pipe: np.ndarray
    t_pipe: np.ndarray
    pool_T: np.ndarray
    pool_M: np.ndarray
    pool_level_m: np.ndarray
    evap_mass: np.ndarray
    q_pool_W: np.ndarray
    q_heater_W: np.ndarray
    tw_o_max_C: np.ndarray
    tw_i_max_C: np.ndarray
    wall_sat_margin_min_K: np.ndarray
    x_coil_m: np.ndarray
    coil_T_C: np.ndarray
    coil_Tw_o_C: np.ndarray
    coil_q_W_m: np.ndarray
    energy_residual_J: np.ndarray
    cumulative_evap_energy_J: np.ndarray
    event_name: str
    flags: list[str]
    geometry_info: dict
    t_final_s: float
    onb_length_m: np.ndarray
    onb_fraction: np.ndarray
    t_onb_C: np.ndarray
    extra_heat_W: np.ndarray
    max_chf_ratio: np.ndarray
    coil_regime: np.ndarray
    coil_boiling_extra_W_m: np.ndarray
    wall_stored_energy_J: np.ndarray
    q_fluid_to_wall_W: np.ndarray
    wall_accumulation_rate_W: np.ndarray
    coil_Tw_i_C: np.ndarray


def _array_ht(state,mdot,di):
    from correlations import gnielinski_2013_nusselt
    re=4*mdot/(np.pi*di*state['mu'])
    pr=state['cp']*state['mu']/state['k']
    nu=gnielinski_2013_nusselt(re,pr,3.66)
    return nu*state['k']/di,re,pr


class LoopSimulator:
    def __init__(self,c,length_m,water):
        validate(c)
        self.c=c;self.length_m=float(length_m);self.water=water
        sec_p=c.pressione_secondario_bar_abs*1e5
        self.sec_table=Table.construct(water,sec_p,0.05, min(350,water.saturation_temperature_C(sec_p)-0.36),c.passo_tabella_proprieta_C)
        self.pool_table=Table.construct(water,c.pressione_atm_Pa,0.05,
                                        water.saturation_temperature_C(c.pressione_atm_Pa)-0.1,
                                        c.passo_tabella_proprieta_C)
        self.pool=Pool(c,self.length_m,water,self.pool_table)
        self.boiling=ExternalBoiling(c,self.pool_table,water)
        if not (self.sec_table.t[0] < c.temperatura_iniziale_secondario_C < self.sec_table.t[-1]-0.05):
            raise ValueError('Temperatura iniziale secondario fuori dominio liquido IAPWS tabulato')
        if not (self.pool_table.t[0] < c.piscina_t0_C < self.pool_table.t[-1]):
            raise ValueError('Temperatura iniziale piscina fuori dominio liquido IAPWS tabulato')
        if c.usa_evaporazione_shah:
            if not 7.1<=c.piscina_t0_C<94.2:
                raise ValueError('Temperatura iniziale fuori campo Shah 2023 (7.1..94.2 C)')
            self.pool.evaporation(c.piscina_t0_C)  # catch condensation/nonvalid vapour pressure
        self.hot_n=c.n_celle_mandata;self.coil_n=c.n_celle_serpentina;self.cold_n=c.n_celle_ritorno
        nh,nc,nr=self.hot_n,self.coil_n,self.cold_n
        self.N=nh+nc+nr
        lens=np.concatenate((np.full(nh,c.lunghezza_mandata_m/nh),
                             np.full(nc,self.length_m/nc),
                             np.full(nr,c.lunghezza_ritorno_m/nr)))
        self.cell_lengths=lens
        self.coil_idx=slice(nh,nh+nc)
        self.coil_x=(np.arange(nc)+.5)*self.length_m/nc
        vol=np.pi*c.diametro_interno_m**2/4*lens
        rho_ref=water.state(c.massa_immagazzinata_rho_riferimento_C,sec_p).rho
        self.rho_ref=float(rho_ref)
        self.m_cell_ref=vol*self.rho_ref
        self.m_total_ref=float(sum(self.m_cell_ref))
        self.q_heater_distribution=np.zeros(self.N)
        # Riscaldatore EQUIVALENTE distribuito sui primi metri della mandata
        cumulative=np.cumsum(lens[:nh]); cumulative_before=np.concatenate(([0],cumulative[:-1]))
        heater_weights=np.maximum(0,np.minimum(cumulative,c.lunghezza_riscaldata_m)-cumulative_before)
        if heater_weights.sum()<=0:raise ValueError('Nessuna cella riscaldata')
        self.q_heater_distribution[:nh]=heater_weights/heater_weights.sum()
        # Due nodi concentrati alle superfici: tutta la resistenza radiale tra i nodi.
        # La massa totale dell'anello metallico è divisa in due metà uguali,
        # quindi non si altera la capacità termica complessiva.
        self.r_wall_m_W=math.log(c.diametro_esterno_m/c.diametro_interno_m)/(2*math.pi*c.k_parete_W_mK)
        metal_area=math.pi/4*(c.diametro_esterno_m**2-c.diametro_interno_m**2)
        self.wall_cell_mass=c.densita_parete_kg_m3*metal_area*self.cell_lengths[self.coil_idx]
        self.wall_capacity_half=0.5*self.wall_cell_mass*c.cp_parete_J_kgK
        self.wall_i_slice=slice(self.N+5,self.N+5+nc)
        self.wall_o_slice=slice(self.N+5+nc,self.N+5+2*nc)
        self.Twall0=(c.piscina_t0_C if c.temperatura_iniziale_parete_C is None
                     else c.temperatura_iniziale_parete_C)
        self._last=None
        self.rhs_trials_outside_property_table=0

    def _properties_at_h(self,h,solver_trial=False):
        t=self.sec_table.at_h(h,solver_trial=solver_trial)
        return t,self.sec_table.at_t(t)

    def coil_exchange(self,t_coil,Tpool,Mpool,wall_inner_C,wall_outer_C):
        """Scambio istantaneo sulle DUE facce della parete, senza root ONB.

        Le capacità termiche delle superfici sono stati ODE separati.
        q_fluid = hi*pi*Di*(Tfluid-Twi); q_cond=(Twi-Two)/Rwall;
        q_pool = pi*Do*q_ext(Two). In transitorio i tre valori differiscono.
        In regime stazionario diventano uguali e riproducono la resistenza
        totale. Non è introdotto alcun blend artificiale dei flussi ONB.
        """
        c=self.c
        t_coil=np.asarray(t_coil,dtype=float)
        twi=np.asarray(wall_inner_C,dtype=float)
        two=np.asarray(wall_outer_C,dtype=float)
        inner=self.sec_table.at_t(t_coil)
        hi,re,pr=_array_ht(inner,c.portata_kg_s,c.diametro_interno_m)
        rho_pool=float(self.pool_table.at_t(Tpool)['rho'])
        z_top=c.luce_fondo_m+c.diametro_esterno_m
        depth=max(self.pool.level(Mpool,Tpool)-z_top,0.0)
        p_outer=c.pressione_atm_Pa+rho_pool*9.80665*depth
        sat=self.boiling.sat(p_outer)
        onset=self.boiling.onset_T(Tpool,p_outer,sat) if c.usa_boiling_esterno else math.inf
        flux,boil=self.boiling.flux(two,Tpool,p_outer,diagnostic=True,onset_override=onset)
        qi_linear=hi*math.pi*c.diametro_interno_m*(t_coil-twi)
        qc_linear=(twi-two)/self.r_wall_m_W
        qo_linear=np.asarray(flux)*math.pi*c.diametro_esterno_m
        lengths=self.cell_lengths[self.coil_idx]
        active=boil['regime']>0
        boil_extra_linear=boil['q_extra_W_m2']*math.pi*c.diametro_esterno_m
        d={'re':re,'pr':pr,'Ra':boil['Ra'],'ho':boil['nu_convection_h_W_m2K'],
           'hi':hi,'film_exceeded':boil['film_clipped'],
           'wall_margin_min':float(np.min(sat.temperature_C-two)),
           't_sat_wall':sat.temperature_C,'t_onb':float(onset),
           'transition':bool(np.any((re>2300)&(re<4000))),
           'cc_limit':bool(np.any((boil['Ra']<1e-5)|(boil['Ra']>1e12))),
           'boiling_length_m':float(np.sum(lengths[active])),
           'boiling_fraction':float(np.sum(lengths[active])/self.length_m),
           'boiling_extra_W':float(np.dot(boil_extra_linear,lengths)),
           'boiling_extra_line_W_m':boil_extra_linear,
           'regime':boil['regime'],
           'chf_ratio':float(boil['qratio_to_chf']),
           'chf_sat_proxy':float(boil['chf_saturated_proxy_W_m2']),
           'Q_in_W':qi_linear*lengths,
           'Q_cond_W':qc_linear*lengths,
           'Q_out_W':qo_linear*lengths}
        return qo_linear*lengths,twi,two,qo_linear,d

    def evaluate(self,y,solver_trial=False):
        h=y[:self.N]
        Tpool=float(self.pool_table.at_h(y[self.N],solver_trial=solver_trial))
        Mpool=float(y[self.N+1])
        t,inner=self._properties_at_h(h,solver_trial=solver_trial)
        qc,twi,two,ql,diag=self.coil_exchange(
            t[self.coil_idx],Tpool,Mpool,y[self.wall_i_slice],y[self.wall_o_slice])
        qcell=np.zeros(self.N);qcell[self.coil_idx]=qc
        return t,qcell,twi,two,ql,diag

    def rhs(self,t,y):
        h=y[:self.N]
        if (np.any(h<self.sec_table.h[0]) or np.any(h>self.sec_table.h[-1]) or
            y[self.N]<self.pool_table.h[0] or y[self.N]>self.pool_table.h[-1]):
            self.rhs_trials_outside_property_table+=1
        Mpool=float(y[self.N+1])
        _,qcell,_,_,_,d=self.evaluate(y,solver_trial=True)
        hprev=np.roll(h,1)
        Qheater=self.c.potenza_riscaldatore_kw*1000*self.q_heater_distribution
        # Il fluido perde Qi, NON Qo; differenza accumulata nel metallo.
        Qfluid=np.zeros(self.N);Qfluid[self.coil_idx]=d['Q_in_W']
        dh=(self.c.portata_kg_s*(hprev-h)+Qheater-Qfluid)/self.m_cell_ref
        dh_pool,dM,me,me_hv,qenv=self.pool.derivatives_h(
            y[self.N],max(Mpool,1e-3),float(sum(qcell)),solver_trial=True)
        # Resistore conduttivo tra i due nodi, senza capacità fittizia.
        dTi=(d['Q_in_W']-d['Q_cond_W'])/self.wall_capacity_half
        dTo=(d['Q_cond_W']-d['Q_out_W'])/self.wall_capacity_half
        return np.concatenate((dh,[dh_pool,dM,me,me_hv,qenv],dTi,dTo))

    def events(self):
        c=self.c;pool=self.pool;table=self.pool_table
        events=[];names=[]
        def add(name,fun,direction):
            fun.terminal=True;fun.direction=direction
            events.append(fun);names.append(name)
        if c.stop_parete_sopra_tsat and not c.usa_boiling_esterno:
            def wall_event(t,y):
                return self.evaluate(y)[-1]['wall_margin_min']
            add('PARETE_SUPERA_SATURAZIONE: ONB NON MODELLATO',wall_event,-1)
        # Solo controllo: l'ebollizione bulk saturo NON e' implementata.
        # Limite fisico richiesto; nessuna correlazione di boiling saturo.
        def bulk_sat_event(t,y):
            T=float(table.at_h(y[self.N],solver_trial=True))
            margin=c.margine_pool_sat_K
            return self.water.saturation_temperature_C(c.pressione_atm_Pa)-margin-T
        add('PISCINA_VERSO_BOILING_SATURO: NON_IMPLEMENTATO',bulk_sat_event,-1)
        if c.stop_bifase_interno:
            def inner_event(t,y):
                return self.sec_table.h_near_saturation()-max(y[:self.N])
            add('FLUIDO_INTERNO_PROSSIMO_SATURAZIONE',inner_event,-1)
        if c.stop_limite_shah and c.usa_evaporazione_shah:
            def shah_event(t,y):return self.pool_table.h_from_t(94.2)-y[self.N]
            add('SHAH_94_2_C: LIMITE VALIDITA',shah_event,-1)
        if c.stop_superamento_bordo:
            def overflow_event(t,y):return c.piscina_altezza_m-pool.level(y[self.N+1],self.pool_table.at_h(y[self.N]))
            add('BORDO_PISCINA: SFIORO NON MODELLATO',overflow_event,-1)
        def uncover(t,y):return pool.level(y[self.N+1],self.pool_table.at_h(y[self.N]))-pool.tube_top
        add('SCOPERTURA_TUBO',uncover,-1)
        return events,names

    def run(self):
        c=self.c
        h0=float(self.sec_table.h_from_t(c.temperatura_iniziale_secondario_C))
        y0=np.concatenate((np.full(self.N,h0),
           [self.pool_table.h_from_t(self.pool.T0),self.pool.M0,0.0,0.0,0.0],
           np.full(self.coil_n,self.Twall0),np.full(self.coil_n,self.Twall0)))
        events,names=self.events()
        output_times=np.arange(0,c.durata_ore*3600,c.output_ogni_s)
        output_times=np.append(output_times,c.durata_ore*3600)
        atols=np.concatenate((np.full(self.N,c.atol_entalpia_Jkg),
              [c.atol_entalpia_Jkg,1e-4,1e-7,1e-1,1e-1],
              np.full(2*self.coil_n,c.atol_parete_K)))
        # LSODA evita il falso avanzamento BDF osservato al salto ONB.
        # Le leggi di scambio e la commutazione netta restano invariate.
        sol=solve_ivp(self.rhs,(0,c.durata_ore*3600),y0,method='LSODA',
                      dense_output=True,events=events,rtol=c.rtol,atol=atols,max_step=c.max_passo_s)
        if not sol.success:raise RuntimeError('Integrazione fallita: '+sol.message)
        end=float(sol.t[-1]);out=np.append(output_times[output_times<end-1e-8],end)
        dat=sol.sol(out);h=dat[:self.N,:]
        Tpipe=self.sec_table.at_h(h)
        pt=self.pool_table.at_h(dat[self.N]);pm=dat[self.N+1];mev=dat[self.N+2]
        qpool=[];qfl=[];wallrate=[];twmax=[];twimax=[];marg=[];Tcoil=[];TWcoil=[];TWIcoil=[];Qcoil=[]
        onblen=[];onbfrac=[];onbT=[];qextra=[];chfratio=[];regions=[];extras=[]
        flags=['ASSUNZIONE_RHO_INVENTARIO_COSTANTE',
               'PORTATA_IMPOSTA_NON_CALCOLATA_NATURAL_CIRCULATION',
               'PRESSIONE_COSTANTE_IDEALE_NO_MASSA_PRESSURIZZATORE',
               'SCAMBIO_ESTERNO_CILINDRO_ISOLATO_NO_PASSATE',
               'DUE_NODI_PARETE_CON_INERZIA_SENZA_CONDUZIONE_ASSIALE',
               'BOLLE_POTENZIALMENTE_GENERATE_NON_TRASPORTATE_NELLA_PISCINA',
               'EVAPORAZIONE_SOLO_SUPERFICIE_SHAH_NON_AGITATA',
               'CORRELAZIONI_BOILING_NON_VALIDATE_SU_SERPENTINA_REALE',
               'ONB_DIPENDE_DA_RUGOSITA_CAVITA_E_CONDIZIONI_SUPERFICIE',
               'CHF_ZUBER_SOLO_PROXY_NON_VALIDATO_DIAGNOSTICA']
        if c.potenza_riscaldatore_kw>50.0:flags.append('RISCALDATORE_SUPERA_50KW_NOMINALI_DATASHEET')
        for j,tm in enumerate(out):
            y=dat[:,j]
            _,qc,wi,wo,q_lin,d=self.evaluate(y)
            qpool.append(float(sum(qc)))
            qfl.append(float(np.sum(d['Q_in_W'])))
            wallrate.append(float(np.sum(d['Q_in_W']-d['Q_out_W'])))
            twmax.append(float(max(wo)));twimax.append(float(max(wi)))
            marg.append(d['wall_margin_min'])
            Tcoil.append(Tpipe[self.coil_idx,j]);TWcoil.append(wo);TWIcoil.append(wi);Qcoil.append(q_lin)
            onblen.append(d['boiling_length_m']);onbfrac.append(d['boiling_fraction'])
            onbT.append(d['t_onb']);qextra.append(d['boiling_extra_W'])
            chfratio.append(d['chf_ratio']);regions.append(d['regime']);extras.append(d['boiling_extra_line_W_m'])
            if d['film_exceeded']:raise ValueError('Film esterno fuori dominio: clipping non permesso')
            if d['transition'] and 'TRANSIZIONE_RE_GNIELINSKI_2013' not in flags:
                flags.append('TRANSIZIONE_RE_GNIELINSKI_2013')
            if d['cc_limit'] and 'CHURCHILL_CHU_FUORI_RANGE_Ra' not in flags:
                flags.append('CHURCHILL_CHU_FUORI_RANGE_Ra')
            if not c.usa_boiling_esterno and d['wall_margin_min']<=0 and 'PARETE_SOPRA_TSAT_ESTRAPOLAZIONE_MONOFASE' not in flags:
                flags.append('PARETE_SOPRA_TSAT_ESTRAPOLAZIONE_MONOFASE')
            if d['chf_ratio']>=1 and 'CHF_PROXY_SUPERATO' not in flags:flags.append('CHF_PROXY_SUPERATO')
            if np.any(h[:,j]>=self.sec_table.h[-1]) and 'STATO_INTERNO_FUORI_MONOFASE' not in flags:
                flags.append('STATO_INTERNO_FUORI_MONOFASE')
            if pt[j]>94.2 and c.usa_evaporazione_shah and 'SHAH_FUORI_VALIDITA' not in flags:
                flags.append('SHAH_FUORI_VALIDITA')
            if self.pool.level(pm[j],pt[j])>c.piscina_altezza_m+1e-8 and 'SFIORO_NON_MODELLATO' not in flags:
                flags.append('SFIORO_NON_MODELLATO')
        Epipe=np.dot(self.m_cell_ref,h-h[:,[0]])
        Epool=pm*dat[self.N]-self.pool.M0*self.pool_table.h_from_t(self.pool.T0)
        Ti=dat[self.wall_i_slice];To=dat[self.wall_o_slice]
        Ewall=(self.wall_capacity_half@((Ti-Ti[:,[0]])+(To-To[:,[0]])))
        Ein=c.potenza_riscaldatore_kw*1000*out
        Eevap=dat[self.N+3];Eenv=dat[self.N+4]
        residual=Epipe+Ewall+Epool-Ein+Eevap+Eenv
        event_name='DURATA_COMPLETATA'
        for name,ts in zip(names,sol.t_events):
            if len(ts):event_name=name;break
        info={'n_celle_totali':self.N,'lunghezza_mandata_m':c.lunghezza_mandata_m,
              'lunghezza_ritorno_m':c.lunghezza_ritorno_m,
              'volume_secondario_m3':float(sum(self.cell_lengths)*np.pi*c.diametro_interno_m**2/4),
              'massa_riferimento_secondario_kg':self.m_total_ref,
              'massa_parete_serpentina_kg':float(np.sum(self.wall_cell_mass)),
              'capacita_termica_parete_J_K':float(2*np.sum(self.wall_capacity_half)),
              'massa_piscina_iniziale_kg':self.pool.M0,
              'lunghezza_totale_secondario_m':float(sum(self.cell_lengths)),
              'rho_storage_reference_kg_m3':self.rho_ref,
              'numero_valutazioni_provvisorie_BDF_fuori_tabella':self.rhs_trials_outside_property_table,
              'indice_ingresso_coil':self.hot_n-1,
              'indice_uscita_coil':self.hot_n+self.coil_n-1}
        return SimResult(self.length_m,out,h,Tpipe,np.asarray(pt),np.asarray(pm),
                 np.array([self.pool.level(m,temp) for m,temp in zip(pm,pt)]),
                 np.asarray(mev),np.asarray(qpool),np.full(len(out),c.potenza_riscaldatore_kw*1000),
                 np.asarray(twmax),np.asarray(twimax),np.asarray(marg),self.coil_x,
                 np.asarray(Tcoil).T,np.asarray(TWcoil).T,np.asarray(Qcoil).T,
                 np.asarray(residual),np.asarray(Eevap),event_name,flags,info,end,
                 np.asarray(onblen),np.asarray(onbfrac),np.asarray(onbT),
                 np.asarray(qextra),np.asarray(chfratio),np.asarray(regions).T,
                 np.asarray(extras).T, np.asarray(Ewall),np.asarray(qfl),np.asarray(wallrate),
                 np.asarray(TWIcoil).T)
