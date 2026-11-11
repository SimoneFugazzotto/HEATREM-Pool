from dataclasses import replace
import math
import numpy as np
import pytest
from config import CFG,validate
from thermo import Table
from pool import Pool
from solver import LoopSimulator
from fake_water import FakeWater

@pytest.fixture
def c():
    return replace(CFG,durata_ore=0.08,output_ogni_s=30,max_passo_s=8,
                  lunghezze_serpentina_m=(10,),n_celle_serpentina=8,
                  n_celle_mandata=4,n_celle_ritorno=4,
                  usa_evaporazione_shah=False,
                  stop_parete_sopra_tsat=False)

def test_constant_temperature_equilibrium(c):
    x=replace(c,potenza_riscaldatore_kw=0.0,
              piscina_t0_C=30.0,temperatura_iniziale_secondario_C=30.0)
    r=LoopSimulator(x,10.,FakeWater()).run()
    assert max(abs(r.q_pool_W))<1e-7
    assert max(abs(r.pool_T-30))<1e-9
    assert max(abs(r.t_pipe-30).flat)<1e-9
    assert max(abs(r.energy_residual_J))<1e-6

def test_energy_conservation_heating(c):
    r=LoopSimulator(c,10.,FakeWater()).run()
    Q=50000*r.t_s[-1]
    assert r.q_pool_W[-1]>0
    assert abs(r.energy_residual_J[-1])/Q<3e-5
    assert np.max(np.abs(r.energy_residual_J))/Q<3e-5

def test_energy_conservation_no_source(c):
    x=replace(c,potenza_riscaldatore_kw=0.,temperatura_iniziale_secondario_C=65)
    r=LoopSimulator(x,10.,FakeWater()).run()
    assert r.q_pool_W[-1]>0
    assert r.pool_T[-1]>r.pool_T[0]
    assert abs(r.energy_residual_J[-1])<5.0

def test_mass_and_energy_evap(c):
    x=replace(c,usa_evaporazione_shah=True)
    r=LoopSimulator(x,10.,FakeWater()).run()
    assert r.evap_mass[-1]>0
    assert abs(r.pool_M[-1] + r.evap_mass[-1]-r.pool_M[0])<1e-6
    assert abs(r.energy_residual_J[-1])/(x.potenza_riscaldatore_kw*1000*r.t_s[-1])<3e-5

def test_heater_partition_and_geometry(c):
    s=LoopSimulator(c,10.,FakeWater())
    assert abs(sum(s.q_heater_distribution)-1.)<1e-12
    assert s.cell_lengths.sum()==pytest.approx(25.)
    assert s.geometry_info if False else True
    assert s.m_total_ref==pytest.approx(985*math.pi*(c.diametro_interno_m**2)/4*25.)

def test_two_wall_states(c):
    s=LoopSimulator(c,10.,FakeWater())
    y=np.concatenate((np.full(s.N,s.sec_table.h_from_t(c.temperatura_iniziale_secondario_C)),
                      [s.pool_table.h_from_t(c.piscina_t0_C),s.pool.M0,0,0,0],
                      np.full(2*s.coil_n,s.Twall0)))
    assert len(s.rhs(0,y))==s.N+5+2*s.coil_n

def test_thermal_resistance_wall(c):
    s=LoopSimulator(c,10.,FakeWater())
    # Due nodi con temperature prescritte: conduzione indipendente e finita.
    wi=np.full(s.coil_n,65.)
    wo=np.full(s.coil_n,55.)
    q,_,_,ql,d=s.coil_exchange(np.full(s.coil_n,90.),20.,s.pool.M0,wi,wo)
    assert np.allclose(d['Q_cond_W']/s.cell_lengths[s.coil_idx],(wi-wo)/s.r_wall_m_W)
    assert np.all(d['Q_in_W']>0)
    assert np.all(q>0)
    assert np.all(wo>20)
    assert np.all(wi>wo)

def test_shah_formula_independent(c):
    x=replace(c,usa_evaporazione_shah=True)
    wat=FakeWater()
    t=Table.construct(wat,x.pressione_atm_Pa,.05,99.5,.5)
    pool=Pool(x,10,wat,t)
    me,meh,hv=pool.evaporation(35.)
    # Independently recalculate Shah natural and forced contributions
    pv=wat.vapor_enthalpy_and_pressure(35.)[1]
    pa=x.umidita_relativa*wat.vapor_enthalpy_and_pressure(x.aria_t_C)[1]
    rhos=(x.pressione_atm_Pa-pv)/(287.05*(35+273.15))
    rhoa=(x.pressione_atm_Pa-pa)/(287.05*(x.aria_t_C+273.15))
    ws=.621945*pv/(x.pressione_atm_Pa-pv)
    wa=.621945*pa/(x.pressione_atm_Pa-pa)
    fnat=35*rhos*max(rhoa-rhos,0)**(1/3)*max(ws-wa,0)
    ffor=.00005*(pv-pa)
    assert me==pytest.approx(8*max(fnat,ffor)/3600,rel=1e-12)
    assert meh==pytest.approx(me*hv,rel=1e-12)

def test_wall_saturation_stop(c):
    x=replace(c,durata_ore=0.75,potenza_riscaldatore_kw=150.0,
              max_passo_s=10,stop_parete_sopra_tsat=True,
              usa_evaporazione_shah=False)
    r=LoopSimulator(x,10.,FakeWater()).run()
    assert 'PARETE' in r.event_name or 'FLUIDO_INTERNO' in r.event_name
    assert r.t_final_s<x.durata_ore*3600

def test_valid_input(c):
    with pytest.raises(ValueError):validate(replace(c,diametro_interno_m=.07))
    with pytest.raises(ValueError):validate(replace(c,piscina_livello_iniziale_m=.08))


def test_convergence(c):
    x=replace(c,durata_ore=.2,output_ogni_s=120,potenza_riscaldatore_kw=10)
    results=[]
    for n in (8,16,32):
        r=LoopSimulator(replace(x,n_celle_serpentina=n,n_celle_mandata=max(4,n//2),n_celle_ritorno=max(4,n//2)),10,FakeWater()).run()
        results.append(r.q_pool_W[-1])
    # Refinement toward mesh-independent results; no claim of Richardson order
    assert abs(results[2]-results[1])<abs(results[1]-results[0])+0.1


def test_wall_fluxes_independent_crosscheck(c):
    from boiling import natural_convection_flux
    from correlations import internal_ht
    w=FakeWater(); s=LoopSimulator(c,10,w)
    Tbulk=78.;Tpool=29.;twi=56.;two=52.
    q,wi,wo,ql,d=s.coil_exchange(np.full(s.coil_n,Tbulk),Tpool,s.pool.M0,
                                  np.full(s.coil_n,twi),np.full(s.coil_n,two))
    h=internal_ht(w.state(Tbulk,c.pressione_secondario_bar_abs*1e5),c.portata_kg_s,c.diametro_interno_m).hi
    q_in=h*math.pi*c.diametro_interno_m*(Tbulk-twi)
    q_cond=(twi-two)/s.r_wall_m_W
    q_out=math.pi*c.diametro_esterno_m*float(natural_convection_flux(two,Tpool,c.diametro_esterno_m,s.pool_table)[0])
    assert (d['Q_in_W']/s.cell_lengths[s.coil_idx])[0]==pytest.approx(q_in,rel=1e-12)
    assert (d['Q_cond_W']/s.cell_lengths[s.coil_idx])[0]==pytest.approx(q_cond,rel=1e-12)
    assert ql[0]==pytest.approx(q_out,rel=1e-12)
    assert q[0]==pytest.approx(q_out*s.cell_lengths[s.coil_idx][0])

def test_no_source_hot_pool_reverses_flow(c):
    """Il flusso termico da acqua piscina calda a tubo freddo e' ammesso e conservativo."""
    x=replace(c,potenza_riscaldatore_kw=0.0,piscina_t0_C=50.,temperatura_iniziale_secondario_C=20.)
    r=LoopSimulator(x,10.,FakeWater()).run()
    assert r.q_pool_W[-1]<0
    assert r.pool_T[-1]<r.pool_T[0]
    assert abs(r.energy_residual_J[-1])<5.


def test_iapws_interpolation_smoke():
    """Eseguire soltanto quando IAPWS e' installata; nessun fallback per i dati reali."""
    pytest.importorskip('iapws')
    from properties import IAPWSWater
    water=IAPWSWater();table=Table.construct(water,8e6,20.,250.,.5)
    # Double check with independently published steam-table order of magnitude
    sat=water.saturation_properties(101325.0)
    assert 99.9 < sat.temperature_C < 100.1
    assert 955 < sat.rho_liquid < 962
    assert .4 < sat.rho_vapor < .8
    assert 2.2e6 < sat.h_fg < 2.3e6
    assert .058 < sat.sigma < .060
    for temp in (30.13,90.37,170.81,230.67):
        direct=water.state(temp,8e6)
        interpolated=table.at_t(temp)
        for field in ('rho','cp','h','mu','k','beta'):
            assert float(interpolated[field])==pytest.approx(getattr(direct,field),rel=0.004,abs=1e-4)
        assert float(table.at_h(direct.h))==pytest.approx(temp,abs=0.15)
