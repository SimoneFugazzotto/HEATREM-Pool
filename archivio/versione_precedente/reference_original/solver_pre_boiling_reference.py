"""Modello ridotto dinamico di energia del secondario equivalente + piscina 0D.

Discretizzazione FV upwind: m_ref_i * d h_i/dt = mdot (h_up-h_i) + Qheater_i-Qpool_i.
L'uso di m_ref costante rappresenta una ASSUNZIONE quasi-incomprimibile.
NON e' un modello comprimibile a pressione imposta che soddisfa simultaneamente EOS e continuita.
Niente parete con inerzia: resistenze termiche e Tw(x,t) sono algebraiche.
"""
from __future__ import annotations
import numpy as np
import math
from dataclasses import dataclass
from scipy.integrate import solve_ivp
from config import validate
from thermo import Table
from pool import Pool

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


def _array_ht(state,mdot,di):
    re=4*mdot/(np.pi*di*state['mu'])
    pr=state['cp']*state['mu']/state['k']
    with np.errstate(invalid='ignore',divide='ignore'):
        fg=(0.79*np.log(np.maximum(re,1001.0))-1.64)**-2
        nu_t=(fg/8)*(re-1000)*pr/(1+12.7*np.sqrt(fg/8)*(np.power(pr,2/3)-1))
    nu_l=np.full_like(re,3.66)
    z=np.clip((re-2300)/1700,0,1)
    z=z*z*(3-2*z)
    nu=np.where(re<=2300,nu_l,np.where(re>=4000,nu_t,nu_l*(1-z)+nu_t*z))
    return nu*state['k']/di,re,pr


class LoopSimulator:
    def __init__(self,c,length_m,water):
        validate(c)
        self.c=c;self.length_m=float(length_m);self.water=water
        sec_p=c.pressione_secondario_bar_abs*1e5
        self.sec_table=Table.construct(water,sec_p,0.05, min(350,water.saturation_temperature_C(sec_p)-0.36),c.passo_tabella_proprieta_C)
        self.pool_table=Table.construct(water,c.pressione_atm_Pa,0.05,99.5,c.passo_tabella_proprieta_C)
        self.pool=Pool(c,self.length_m,water,self.pool_table)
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
        self.r_wall_m_W=math.log(c.diametro_esterno_m/c.diametro_interno_m)/(2*math.pi*c.k_parete_W_mK)
        self._last=None

    def _properties_at_h(self,h):
        t=self.sec_table.at_h(h)
        return t,self.sec_table.at_t(t)

    def coil_exchange(self,t_coil,Tpool,Mpool):
        """Ritorna q_cell [W], Tw_i, Tw_o, q' e diagnostic indicators.
        Wall inertia neglected, liquid natural convection on a single horizontal cylinder.
        """
        c=self.c
        inner=self.sec_table.at_t(t_coil)
        hi,re,pr=_array_ht(inner,c.portata_kg_s,c.diametro_interno_m)
        R_in=1/(math.pi*c.diametro_interno_m*hi)
        # Churchill-Chu all'esterno; stessa correlazione della Fase B
        absDT=np.abs(t_coil-Tpool)
        Rw=self.r_wall_m_W
        ho=np.full_like(t_coil,500.0)
        qold=np.zeros_like(t_coil)
        for _ in range(c.n_iter_scambio):
            R_o=1/(math.pi*c.diametro_esterno_m*ho)
            q=(t_coil-Tpool)/(R_in+Rw+R_o)
            Tw_o=Tpool+q*R_o
            Tfilm=(Tpool+Tw_o)/2
            ext=self.pool_table.at_t(Tfilm)
            nu=ext['mu']/ext['rho'];alpha=ext['k']/(ext['rho']*ext['cp'])
            Ra=9.80665*np.maximum(ext['beta'],0)*np.abs(Tw_o-Tpool)*c.diametro_esterno_m**3/(nu*alpha)
            Pr=ext['cp']*ext['mu']/ext['k']
            Nu=(.60+.387*np.maximum(Ra,0)**(1/6)/(1+(.559/Pr)**(9/16))**(8/27))**2
            ho_next=Nu*ext['k']/c.diametro_esterno_m
            ho=.5*ho+.5*ho_next
        R_o=1/(math.pi*c.diametro_esterno_m*ho)
        q=(t_coil-Tpool)/(R_in+Rw+R_o)
        tw_o=Tpool+q*R_o
        tw_i=tw_o+q*Rw
        # convergence residual: conductance external from final wall temperature
        tf=(Tpool+tw_o)/2
        props=self.pool_table.at_t(tf)
        nu=props['mu']/props['rho'];alpha=props['k']/(props['rho']*props['cp'])
        Ra=9.80665*np.maximum(props['beta'],0)*np.abs(tw_o-Tpool)*c.diametro_esterno_m**3/(nu*alpha)
        Pr=props['cp']*props['mu']/props['k']
        Nu=(.60+.387*Ra**(1/6)/(1+(.559/Pr)**(9/16))**(8/27))**2
        ho_phys=Nu*props['k']/c.diametro_esterno_m
        mismatch=np.max(abs(ho-ho_phys)/np.maximum(ho_phys,1.0))
        dp_level=max(0.0,self.pool.level(Mpool,Tpool)-(c.luce_fondo_m+c.diametro_esterno_m))
        rho_pool=float(self.pool_table.at_t(Tpool)['rho'])
        tsat_top=self.water.saturation_temperature_C(c.pressione_atm_Pa+rho_pool*9.80665*dp_level)
        return (q*self.cell_lengths[self.coil_idx],tw_i,tw_o,q,
                {'re':re,'pr':pr,'Ra':Ra,'ho':ho,'hi':hi,'mismatch':float(mismatch),
                 'film_exceeded':bool(np.any(tf>self.pool_table.t[-1]+1e-9)),
                 'wall_margin_min':float(np.min(tsat_top-tw_o)),
                 't_sat_wall':tsat_top,'transition':bool(np.any((re>2300)&(re<4000))),
                 'cc_limit':bool(np.any((Ra<1e-5)|(Ra>1e12)))})

    def evaluate(self,y):
        h=y[:self.N];Tpool=float(self.pool_table.at_h(y[self.N]));Mpool=float(y[self.N+1])
        t,inner=self._properties_at_h(h)
        qc,twi,two,ql,diag=self.coil_exchange(t[self.coil_idx],Tpool,Mpool)
        qcell=np.zeros(self.N);qcell[self.coil_idx]=qc
        return t,qcell,twi,two,ql,diag

    def rhs(self,t,y):
        h=y[:self.N];Tpool=float(self.pool_table.at_h(y[self.N]));Mpool=float(y[self.N+1])
        _,qcell,_,_,_,_=self.evaluate(y)
        hprev=np.roll(h,1)
        Qheater=self.c.potenza_riscaldatore_kw*1000*self.q_heater_distribution
        dh=(self.c.portata_kg_s*(hprev-h)+Qheater-qcell)/self.m_cell_ref
        dh_pool,dM,me,me_hv,qenv=self.pool.derivatives_h(y[self.N],max(Mpool,1e-3),float(sum(qcell)))
        # states: h(N), h_pool, Mpool, m_evap_acc, E_evap_acc, E_environment_acc
        return np.concatenate((dh,[dh_pool,dM,me,me_hv,qenv]))

    def events(self):
        c=self.c;pool=self.pool;table=self.pool_table
        events=[];names=[]
        def add(name,fun,direction):
            fun.terminal=True;fun.direction=direction
            events.append(fun);names.append(name)
        if c.stop_parete_sopra_tsat:
            def wall_event(t,y):
                return self.evaluate(y)[-1]['wall_margin_min']
            add('PARETE_SUPERA_SATURAZIONE: ONB NON MODELLATO',wall_event,-1)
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
        y0=np.concatenate((np.full(self.N,h0),[self.pool_table.h_from_t(self.pool.T0),self.pool.M0,0.0,0.0,0.0]))
        events,names=self.events()
        output_times=np.arange(0,c.durata_ore*3600,c.output_ogni_s)
        output_times=np.append(output_times,c.durata_ore*3600)
        atols=np.concatenate((np.full(self.N,c.atol_entalpia_Jkg),[c.atol_entalpia_Jkg,1e-4,1e-7,1e-1,1e-1]))
        sol=solve_ivp(self.rhs,(0,c.durata_ore*3600),y0,method='BDF',
                      dense_output=True,events=events,rtol=c.rtol,atol=atols,max_step=c.max_passo_s)
        if not sol.success:raise RuntimeError('Integrazione fallita: '+sol.message)
        end=float(sol.t[-1])
        out=np.append(output_times[output_times<end-1e-8],end)
        dat=sol.sol(out)
        h=dat[:self.N,:]
        Tpipe=self.sec_table.at_h(h)
        pt=self.pool_table.at_h(dat[self.N]);pm=dat[self.N+1];mev=dat[self.N+2]
        qpool=[];twmax=[];twimax=[];marg=[];Tcoil=[];TWcoil=[];Qcoil=[]
        flags=['ASSUNZIONE_RHO_INVENTARIO_COSTANTE',
               'PORTATA_IMPOSTA_NON_CALCOLATA_NATURAL_CIRCULATION',
               'PRESSIONE_COSTANTE_IDEALE_NO_MASSA_PRESSURIZZATORE',
               'SCAMBIO_ESTERNO_CILINDRO_ISOLATO_NO_PASSATE',
               'PARETE_CAPACITA_TERMICA_TRASCURATA']
        if c.potenza_riscaldatore_kw>50.0:
            flags.append('RISCALDATORE_SUPERA_50KW_NOMINALI_DATASHEET')
        for j,t in enumerate(out):
            y=dat[:,j]
            _,qc,wi,wo,q_lin,d=self.evaluate(y)
            qpool.append(float(sum(qc)));twmax.append(float(max(wo)));twimax.append(float(max(wi)))
            marg.append(d['wall_margin_min'])
            Tcoil.append(Tpipe[self.coil_idx,j]);TWcoil.append(wo);Qcoil.append(q_lin)
            if d['film_exceeded'] and 'ESTRAPOLAZIONE_FILM_SATURO' not in flags:
                flags.append('ESTRAPOLAZIONE_FILM_SATURO')
            if d['transition'] and 'INTERPOLAZIONE_REGIME_TRANSITORIO_RE' not in flags:
                flags.append('INTERPOLAZIONE_REGIME_TRANSITORIO_RE')
            if d['cc_limit'] and 'CHURCHILL_CHU_FUORI_RANGE_Ra' not in flags:
                flags.append('CHURCHILL_CHU_FUORI_RANGE_Ra')
            if d['mismatch']>c.toll_scambio_relativa and 'ITERAZIONE_HTC_NON_CONVERGENTE' not in flags:
                flags.append('ITERAZIONE_HTC_NON_CONVERGENTE')
            if d['wall_margin_min']<=0 and 'PARETE_SOPRA_TSAT_ESTRAPOLAZIONE_MONOFASE' not in flags:
                flags.append('PARETE_SOPRA_TSAT_ESTRAPOLAZIONE_MONOFASE')
            if np.any(h[:,j]>=self.sec_table.h[-1]) and 'STATO_INTERNO_FUORI_MONOFASE' not in flags:
                flags.append('STATO_INTERNO_FUORI_MONOFASE')
            if pt[j]>94.2 and c.usa_evaporazione_shah and 'SHAH_FUORI_VALIDITA' not in flags:
                flags.append('SHAH_FUORI_VALIDITA')
            if self.pool.level(pm[j],pt[j])>c.piscina_altezza_m+1e-8 and 'SFIORO_NON_MODELLATO' not in flags:
                flags.append('SFIORO_NON_MODELLATO')
        Epipe=np.dot(self.m_cell_ref,h-h[:,[0]])
        Epool=pm*dat[self.N]-self.pool.M0*self.pool_table.h_from_t(self.pool.T0)
        Ein=c.potenza_riscaldatore_kw*1000*out
        Eevap=dat[self.N+3];Eenv=dat[self.N+4]
        residual=Epipe+Epool-Ein+Eevap+Eenv
        event_name='DURATA_COMPLETATA'
        for name,ts in zip(names,sol.t_events):
            if len(ts):event_name=name;break
        info={'n_celle_totali':self.N,'lunghezza_mandata_m':c.lunghezza_mandata_m,
              'lunghezza_ritorno_m':c.lunghezza_ritorno_m,
              'volume_secondario_m3':float(sum(self.cell_lengths)*np.pi*c.diametro_interno_m**2/4),
              'massa_riferimento_secondario_kg':self.m_total_ref,
              'massa_piscina_iniziale_kg':self.pool.M0,
              'lunghezza_totale_secondario_m':float(sum(self.cell_lengths)),
              'rho_storage_reference_kg_m3':self.rho_ref,
              'indice_ingresso_coil':self.hot_n-1,
              'indice_uscita_coil':self.hot_n+self.coil_n-1}
        return SimResult(self.length_m,out,h,Tpipe,np.asarray(pt),np.asarray(pm),
                         np.array([self.pool.level(m,temp) for m,temp in zip(pm,pt)]),
                         np.asarray(mev),np.asarray(qpool),np.full(len(out),c.potenza_riscaldatore_kw*1000),
                         np.asarray(twmax),np.asarray(twimax),np.asarray(marg),self.coil_x,
                         np.asarray(Tcoil).T,np.asarray(TWcoil).T,np.asarray(Qcoil).T,
                         np.asarray(residual),np.asarray(Eevap),event_name,flags,info,end)
