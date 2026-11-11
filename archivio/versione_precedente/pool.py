"""Piscina 0D derivata da v3.1: evaporazione Shah (2023) per superficie tranquilla.
Senza reintegro, tracimazione, stratificazione, boiling esterno o superficie agitata.
"""
import math
import numpy as np
from thermo import vapor_enthalpy_and_pressure

G=9.80665
SIGMA=5.670374419e-8

class Pool:
    def __init__(self, c, coil_m, water, table):
        self.c=c
        self.coil_m=coil_m
        self.water=water
        self.table=table
        self.area=c.piscina_lato_m*c.piscina_lungo_m
        self.tube_volume=math.pi*c.diametro_esterno_m**2/4*coil_m
        self.tube_top=c.luce_fondo_m+c.diametro_esterno_m
        self.M0=float(self.table.at_t(c.piscina_t0_C)['rho'])*(self.area*c.piscina_livello_iniziale_m-self.tube_volume)
        self.T0=c.piscina_t0_C
        if self.M0<=0:raise ValueError('Volume acqua piscina non valido')
        self.p_airvap=c.umidita_relativa*vapor_enthalpy_and_pressure(water,c.aria_t_C)[1]

    def level(self,M,T):
        rho=float(self.table.at_t(T)['rho'])
        return (M/rho+self.tube_volume)/self.area

    def evaporation(self,T,solver_trial=False):
        if not self.c.usa_evaporazione_shah:
            return 0.0,0.0,0.0
        # Fuori da Shah nessun risultato fisico viene restituito.
        # Un solo clip esplicito e' consentito agli stadi provvisori BDF,
        # per localizzare l'evento; non vale per punti salvati o validati.
        if not solver_trial and not (7.1<=float(T)<=94.2):
            raise ValueError('SHAH_FUORI_DOMINIO: 7.1 <= T_pool <= 94.2 C')
        T_safe=min(max(float(T),7.1),94.2) if solver_trial else float(T)
        hv,pv=vapor_enthalpy_and_pressure(self.water,T_safe)
        p_atm=self.c.pressione_atm_Pa
        if pv>=p_atm or self.p_airvap>=p_atm:
            raise ValueError('P_vap oltre P_atm per Shah')
        delta_p=pv-self.p_airvap
        if delta_p<0:
            raise ValueError('Condensa: Shah non valida')
        R=287.05
        mw=0.621945
        w0=mw*pv/(p_atm-pv)
        wa=mw*self.p_airvap/(p_atm-self.p_airvap)
        rho_da_s=(p_atm-pv)/(R*(T_safe+273.15))
        rho_da_a=(p_atm-self.p_airvap)/(R*(self.c.aria_t_C+273.15))
        d_rho=max(rho_da_a-rho_da_s,0.0)
        e_nat=35*rho_da_s*d_rho**(1/3)*max(w0-wa,0.0)
        e_forz=0.00005*max(delta_p,0.0)*(max(self.c.vento_a_03m_m_s,0.12)/0.12)**0.8
        m_e=self.area*max(e_nat,e_forz)/3600.0
        return m_e,m_e*hv,hv

    def environment_power(self,T):
        c=self.c
        qconv=c.h_aria_W_m2K*self.area*(T-c.aria_t_C) if c.usa_convezione_aria else 0.0
        qrad=(c.emissivita_acqua*SIGMA*self.area*((T+273.15)**4-(c.t_radiativa_C+273.15)**4)
              if c.usa_irraggiamento else 0.0)
        return qconv+qrad

    def derivatives_h(self,hliq,M,q_in,solver_trial=False):
        # Integrate *enthalpy* instead of temperature for exact global energy closure.
        # T is recovered with inverse IAPWS table; cp not required to divide dT/dt.
        T=float(self.table.at_h(hliq,solver_trial=solver_trial))
        me,me_hv,hv=self.evaporation(T,solver_trial=solver_trial)
        qenv=self.environment_power(T)
        dM=-me
        dh=(q_in-qenv-me*(hv-hliq))/M
        # d(M*h)/dt = Q_in-Q_env-me*h_vap, no pressure-work in this reduced model.
        return dh,dM,me,me_hv,qenv
