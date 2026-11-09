"""Controlli quantitativi indipendenti per parete dinamica v1.2.
Il FakeWater non rappresenta acqua reale; questi test sono numerici.
"""
from dataclasses import replace
import math
import numpy as np
import pytest
from config import CFG,validate
from solver import LoopSimulator
from tests.fake_water import FakeWater


def sim(**overrides):
    args=dict(n_celle_mandata=4,n_celle_serpentina=8,n_celle_ritorno=4,
              durata_ore=0.04,output_ogni_s=20,max_passo_s=5,
              usa_evaporazione_shah=False)
    args.update(overrides)
    return LoopSimulator(replace(CFG,**args),10.,FakeWater())


def initial_state(s):
    c=s.c
    return np.concatenate((np.full(s.N,s.sec_table.h_from_t(c.temperatura_iniziale_secondario_C)),
                           [s.pool_table.h_from_t(c.piscina_t0_C),s.pool.M0,0.,0.,0.],
                           np.full(s.coil_n,s.Twall0),np.full(s.coil_n,s.Twall0)))


def test_two_node_wall_mass_exact_geometry():
    s=sim()
    c=s.c
    m_expected=(math.pi/4*(c.diametro_esterno_m**2-c.diametro_interno_m**2)
                *10*c.densita_parete_kg_m3)
    assert sum(s.wall_cell_mass)==pytest.approx(m_expected,rel=1e-13)
    assert 2*sum(s.wall_capacity_half)==pytest.approx(m_expected*c.cp_parete_J_kgK,rel=1e-13)
    assert s.wall_capacity_half.shape==(s.coil_n,)
    assert s.Twall0 == c.piscina_t0_C


def test_radiated_and_conducted_power_distinct_dynamic_rhs():
    s=sim()
    y=initial_state(s)
    y[s.wall_i_slice]=80.
    y[s.wall_o_slice]=55.
    y[:s.N]=s.sec_table.h_from_t(90.)
    rhs=s.rhs(0.,y)
    _,qout,_,_,_,d=s.evaluate(y)
    # dEi/dt and dEo/dt follow both heat balances independently.
    assert np.allclose(rhs[s.wall_i_slice]*s.wall_capacity_half,
                       d['Q_in_W']-d['Q_cond_W'],rtol=1e-13,atol=1e-10)
    assert np.allclose(rhs[s.wall_o_slice]*s.wall_capacity_half,
                       d['Q_cond_W']-d['Q_out_W'],rtol=1e-13,atol=1e-10)
    assert sum(qout)==pytest.approx(sum(d['Q_out_W']))
    # Conduction must cancel exactly from the integrated metal energy balance.
    dEw=np.sum(rhs[s.wall_i_slice]*s.wall_capacity_half+
               rhs[s.wall_o_slice]*s.wall_capacity_half)
    assert dEw==pytest.approx(sum(d['Q_in_W']-d['Q_out_W']),abs=1e-9)
    # Important: q_in and q_out need not equal during transient.
    assert abs(sum(d['Q_in_W'])-sum(d['Q_out_W']))>1.


def test_initial_uniform_equilibrium_and_energy_conservation():
    s=sim(temperatura_iniziale_secondario_C=30.,piscina_t0_C=30.,
          potenza_riscaldatore_kw=0.)
    r=s.run()
    assert max(abs(r.energy_residual_J))<1e-6
    assert np.max(abs(r.wall_stored_energy_J))<1e-6
    assert np.max(abs(r.wall_accumulation_rate_W))<1e-5
    assert np.max(abs(r.q_pool_W))<1e-5


def test_onb_discontinuous_flux_no_algebraic_root_needed():
    s=sim(temperatura_iniziale_secondario_C=270.,piscina_t0_C=75.)
    T=75.; p=101325+1200
    onset=s.boiling.onset_T(T,p,s.boiling.sat(p))
    wi=np.full(s.coil_n,onset+5.)
    for delta in (-1e-3,0.,1e-3):
        wo=np.full(s.coil_n,onset+delta)
        qo,_,_,_,d=s.coil_exchange(np.full(s.coil_n,270.),T,s.pool.M0,wi,wo)
        assert np.all(np.isfinite(qo))
        assert np.all(np.isfinite(d['Q_in_W']))
        assert np.all(np.isfinite(d['Q_cond_W']))
    # An explicit jump across ONB remains, because no artificial blend was inserted.
    q_before=float(s.boiling.flux(onset-1e-5,T,p)[0])
    q_after=float(s.boiling.flux(onset,T,p)[0])
    assert q_after>q_before


def test_cold_wall_then_onb_crossed_with_conservation():
    s=sim(durata_ore=.50,potenza_riscaldatore_kw=0.,
          piscina_t0_C=75.,temperatura_iniziale_secondario_C=270.,
          output_ogni_s=20.)
    r=s.run()
    assert r.event_name=='DURATA_COMPLETATA'
    assert r.onb_fraction[0]==0.
    assert max(r.onb_fraction)>0
    assert max(abs(r.energy_residual_J))<5.
    assert np.isfinite(r.wall_stored_energy_J).all()
    assert 'DUE_NODI_PARETE_CON_INERZIA_SENZA_CONDUZIONE_ASSIALE' in r.flags
    assert all('BOILING_CONV_BLEND' not in x for x in r.flags)


def test_net_heater_energy_is_wall_plus_fluid_plus_pool():
    s=sim(durata_ore=.20,temperatura_iniziale_secondario_C=30.,
          piscina_t0_C=20.,potenza_riscaldatore_kw=50.)
    r=s.run()
    assert r.wall_stored_energy_J[-1] > 0
    assert max(abs(r.energy_residual_J)) < 5.0
    assert max(abs(r.energy_residual_J)) / (r.q_heater_W[0]*r.t_final_s)<1e-5
    # Fluid-to-wall and wall-to-pool heat powers initially need not coincide.
    assert np.max(np.abs(r.q_fluid_to_wall_W-r.q_pool_W))>1.0


def test_coil_wall_parameters_are_checked():
    with pytest.raises(ValueError,match='Capacita'):
        validate(replace(CFG,cp_parete_J_kgK=0.))
    with pytest.raises(ValueError,match='Capacita'):
        validate(replace(CFG,densita_parete_kg_m3=-2.))
