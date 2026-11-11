"""Verifiche fisiche/math del modello ONB-Boiling con parametri separati.
FakeWater solo per test software, NON risultati reali di HEATREM.
"""
import math
from dataclasses import replace
import numpy as np
import pytest
from scipy.optimize import brentq
from config import CFG
from boiling import (surface_tension_iapws,bergles_rohsenow_superheat_K,
                     rohsenow_saturated_heatflux,zuber_saturated_chf_W_m2,
                     natural_convection_flux,ExternalBoiling)
from solver import LoopSimulator
from tests.fake_water import FakeWater


@pytest.fixture
def setup():
    c=replace(CFG,lunghezze_serpentina_m=(10,),n_celle_serpentina=8,
              n_celle_mandata=4,n_celle_ritorno=4,durata_ore=.08,
              max_passo_s=10,output_ogni_s=60,usa_evaporazione_shah=False,
)
    w=FakeWater()
    s=LoopSimulator(c,10,w)
    return c,w,s


def test_surface_tension_IAPWS_reference_values():
    # IAPWS Release R1-76(2014), table 1 e formula - valori in N/m.
    assert surface_tension_iapws(20)==pytest.approx(.07274,abs=2e-5)
    assert surface_tension_iapws(100)==pytest.approx(.05891,abs=3e-5)
    assert surface_tension_iapws(0.01)==pytest.approx(.07565,abs=2e-5)


def test_rohsenow_inverse_identity_and_units(setup):
    c,w,s=setup
    sat=w.saturation_properties(101325)
    delta=6.0
    q=float(rohsenow_saturated_heatflux(sat.temperature_C+delta,sat,c.csf_rohsenow,c.rohsenow_n))
    Pr=sat.cp_liquid*sat.mu_liquid/sat.k_liquid
    lhs=sat.cp_liquid*delta/(sat.h_fg*Pr**c.rohsenow_n)
    rhs=c.csf_rohsenow*(q/(sat.mu_liquid*sat.h_fg) *
                        math.sqrt(sat.sigma/(9.80665*(sat.rho_liquid-sat.rho_vapor))))**(1/3)
    assert lhs==pytest.approx(rhs,rel=2e-14)
    assert q>0
    assert float(rohsenow_saturated_heatflux(sat.temperature_C,sat))==0
    assert float(rohsenow_saturated_heatflux(sat.temperature_C+12,sat,c.csf_rohsenow,c.rohsenow_n))==pytest.approx(8*q,rel=1e-12)


def test_onb_pressure_equation_dimensions_and_root(setup):
    c,w,s=setup
    temp=60.;pressure=101325+1500
    b=s.boiling
    sat=b.sat(pressure)
    Tw=b.onset_T(temp,pressure,sat)
    qnc,_,_,_=natural_convection_flux(Tw,temp,c.diametro_esterno_m,s.pool_table)
    independent=0.556*(556.3*float(qnc)/pressure**1.156)**(0.3538*pressure**0.0234)
    assert (Tw-sat.temperature_C)==pytest.approx(independent,rel=1e-6)
    assert 0<Tw-sat.temperature_C<25
    assert float(bergles_rohsenow_superheat_K(qnc,pressure))==pytest.approx(independent,rel=1e-12)


def test_continuity_and_monotonicity_near_onb(setup):
    c,w,s=setup;b=s.boiling
    Tpool=60.;p=101325+1200
    onset=b.onset_T(Tpool,p,b.sat(p))
    ql,_=b.flux(onset-1e-4,Tpool,p)
    qr,_=b.flux(onset+1e-4,Tpool,p)
    # Soglia diretta: nessuna continuita' artificiale imposta.
    assert float(qr)>=float(ql)
    assert np.isfinite(float(qr-ql))
    temps=np.linspace(onset-2,onset+18,400)
    qs,_=b.flux(temps,Tpool,p)
    assert np.all(np.diff(qs)>=-1e-6)
    conv,_,_,_=natural_convection_flux(temps,Tpool,c.diametro_esterno_m,s.pool_table)
    assert np.all(qs >= conv-1e-9)
    assert np.allclose(qs[temps<onset],conv[temps<onset],rtol=1e-10)


def test_zero_extra_boiling_below_onb(setup):
    c,w,s=setup
    q,d=s.boiling.flux(np.array([30.,60.,90.]),20.,101325,diagnostic=True)
    assert np.all(d['regime']==0)
    assert np.all(d['q_extra_W_m2']==0)


def test_boiling_external_flux_matches_independent_formula(setup):
    c,w,s=setup
    Tpool=62.;Tfluid=275.;two=108.;twi=113.
    q,wi,wo,ql,diag=s.coil_exchange(np.full(s.coil_n,Tfluid),Tpool,s.pool.M0,
                                     np.full(s.coil_n,twi),np.full(s.coil_n,two))
    depth=max(s.pool.level(s.pool.M0,Tpool)-c.luce_fondo_m-c.diametro_esterno_m,0.)
    p=c.pressione_atm_Pa+float(s.pool_table.at_t(Tpool)['rho'])*9.80665*depth
    expected=float(s.boiling.flux(two,Tpool,p)[0])*math.pi*c.diametro_esterno_m
    assert q[0]==pytest.approx(expected*s.cell_lengths[s.coil_idx][0],rel=1e-12)
    assert ql[0]==pytest.approx(expected,rel=1e-12)
    assert wi[0]==twi and wo[0]==two
    assert diag['boiling_fraction']>0

def test_chf_is_reference_only_and_positive(setup):
    c,w,s=setup
    sat=w.saturation_properties(101325)
    chf=zuber_saturated_chf_W_m2(sat)
    assert 500_000 < chf < 3_000_000


def test_active_boiling_changes_exchange_not_vapor_inventory(setup):
    c,w,s=setup
    Tpool=60.;fluid=np.full(s.coil_n,275.)
    twi=np.full(s.coil_n,120.);two=np.full(s.coil_n,108.)
    q_b,_,_,_,db=s.coil_exchange(fluid,Tpool,s.pool.M0,twi,two)
    cm=replace(c,usa_boiling_esterno=False)
    sm=LoopSimulator(cm,10,w)
    q_m,_,_,_,_=sm.coil_exchange(fluid,Tpool,sm.pool.M0,twi,two)
    assert np.sum(q_b)>np.sum(q_m)
    assert db['boiling_extra_W']>0
    assert 0<db['boiling_fraction']<=1
    assert sm.pool.evaporation(Tpool)==s.pool.evaporation(Tpool)

def test_mass_energy_conservation_after_boiling_onset(setup):
    c,w,s=setup
    c=replace(c,temperatura_iniziale_secondario_C=275.,
              piscina_t0_C=60.,temperatura_iniziale_parete_C=110.,
              potenza_riscaldatore_kw=0.,durata_ore=.03)
    r=LoopSimulator(c,10,w).run()
    assert np.max(r.onb_fraction)>0
    assert max(abs(r.energy_residual_J))<3.0
    assert np.allclose(r.evap_mass,0.0)
    assert np.all(np.isfinite(r.coil_Tw_o_C))


def test_mode_disabled_reproduces_previous_scheme(setup):
    c,w,s=setup
    cm=replace(c,usa_boiling_esterno=False)
    r=LoopSimulator(cm,10,w).run()
    assert np.all(r.onb_fraction==0)
    assert np.all(r.extra_heat_W==0)
    assert np.all(r.coil_regime==0)


def test_onb_fixed_mode_makes_threshold_explicit(setup):
    c,w,s=setup
    cf=replace(c,modello_onb='surriscaldamento_fisso',onb_surriscaldamento_fisso_K=7.0)
    sb=LoopSimulator(cf,10,w)
    sat=sb.boiling.sat(101325)
    assert sb.boiling.onset_T(60.,101325,sat)==pytest.approx(sat.temperature_C+7)


def test_prhr_squared_combination_reproduced_when_fully_active(setup):
    c,w,s=setup
    b=s.boiling
    tpool=60.;p=101325+1200.;tw=110.
    sat=b.sat(p)
    onset=b.onset_T(tpool,p,sat)
    assert tw>onset
    qnc,ho,_,_=natural_convection_flux(tw,tpool,c.diametro_esterno_m,s.pool_table)
    qnb=rohsenow_saturated_heatflux(tw,sat,c.csf_rohsenow,c.rohsenow_n)
    qsat_nc=float(ho)*(tw-sat.temperature_C)
    original_2022=math.sqrt(float(qnc)**2+(float(qnb)-qsat_nc)**2)
    q,_=b.flux(tw,tpool,p)
    assert float(q)==pytest.approx(original_2022,rel=1e-12)


def test_rohsenow_Csf_sensitivity_cubic(setup):
    c,w,s=setup
    sat=w.saturation_properties(101325)
    q1=float(rohsenow_saturated_heatflux(110,sat,.013,1.))
    q2=float(rohsenow_saturated_heatflux(110,sat,.026,1.))
    assert q1/q2==pytest.approx(8.,rel=2e-14)


def test_boiling_model_does_not_create_fluid_mass(setup):
    c,w,s=setup
    c=replace(c,temperatura_iniziale_secondario_C=275.,piscina_t0_C=60.,
              temperatura_iniziale_parete_C=110.,
              usa_evaporazione_shah=True,durata_ore=.01)
    r=LoopSimulator(c,10,w).run()
    assert max(r.extra_heat_W)>0
    assert np.max(abs(r.pool_M+r.evap_mass-r.pool_M[0]))<1e-6
    q_required=(r.q_heater_W[0]*r.t_s[-1]);err=max(abs(r.energy_residual_J))
    assert err<max(3.0,q_required*1e-5)


def test_exports_new_boiling_fields(tmp_path,setup):
    from analysis import export_run,plots,summary
    c,w,s=setup
    c=replace(c,temperatura_iniziale_secondario_C=275.,piscina_t0_C=60.,
              temperatura_iniziale_parete_C=110.,
              durata_ore=.01,output_ogni_s=10,max_passo_s=5)
    r=LoopSimulator(c,10,w).run()
    p=export_run(r,tmp_path);plots([r],tmp_path);summary([r],tmp_path)
    assert p.exists()
    assert (tmp_path/'heatmap_regime_L10m.png').is_file()
    assert (tmp_path/'heatmap_incremento_boiling_L10m.png').is_file()
    assert (tmp_path/'lunghezza_ONB.png').is_file()
    assert (tmp_path/'riepilogo_transitori.csv').is_file()
    import csv
    with p.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter=';'))
    assert len(rows)==len(r.t_s)
    assert 'potenza_extra_da_boiling_kW' in rows[0]
    assert max(float(rw['potenza_extra_da_boiling_kW']) for rw in rows)>0
