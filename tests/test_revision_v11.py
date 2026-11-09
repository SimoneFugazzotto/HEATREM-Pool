"""Controlli indipendenti delle scelte APPROVATE nella revisione v1.1.

FakeWater e' soltanto un fluido numerico artificiale: questi test verificano
le formule e l'integrazione, non validano quantitativamente HEATREM.
"""
import math
from dataclasses import replace
import numpy as np
import pytest
from config import CFG, validate
from correlations import (gnielinski_2013_nusselt, gnielinski_turbulent_nu,
                          internal_ht, friction_darcy)
from solver import LoopSimulator
from thermo import Table
from boiling import natural_convection_flux, rohsenow_saturated_heatflux
from tests.fake_water import FakeWater


def mock_sim(**extra):
    opts=dict(durata_ore=.035,n_celle_serpentina=8,
              n_celle_mandata=4,n_celle_ritorno=4,
              usa_evaporazione_shah=False,output_ogni_s=25.,max_passo_s=8.)
    opts.update(extra)
    c=replace(CFG,**opts)
    return LoopSimulator(c,10.,FakeWater())


def test_gnielinski_2013_independent_linear_endpoints():
    for pr in (0.7,2.1,6.0,20.0):
        nu_4000=float(gnielinski_turbulent_nu(4000.,pr))
        for re in (2300.,2600.,3000.,3450.,3999.,4000.):
            gamma=(re-2300)/(4000-2300)
            expected=3.66*(1-gamma)+nu_4000*gamma
            assert float(gnielinski_2013_nusselt(re,pr)) == pytest.approx(expected,rel=2e-14)


def test_gnielinski_2013_continuity_and_bounds():
    re=np.array([2200.,2299.999,2300.,2300.001,3000.,3999.999,4000.,4000.001,5000.])
    nu=gnielinski_2013_nusselt(re,np.full(len(re),5.0))
    assert nu[0] == pytest.approx(3.66)
    assert abs(nu[3]-nu[2])<0.001
    assert abs(nu[7]-nu[6])<0.001
    assert np.all(np.diff(nu)>=0)
    assert nu[-1]==pytest.approx(float(gnielinski_turbulent_nu(5000,5)))


def test_transition_friction_not_fabricated():
    with pytest.raises(ValueError,match='transizione'):
        friction_darcy(3000,0.0,.0525)
    water=FakeWater()
    state=water.state(30.,8e6)
    # Chosen mass flow to put Re in 2300..4000
    m_dot=3000*math.pi*.0525*state.mu/4
    ht=internal_ht(state,m_dot,.0525)
    assert ht.regime=='transition_gnielinski_2013'
    assert math.isnan(ht.friction_factor)
    assert math.isfinite(ht.hi)


def test_strict_property_tables_and_BDF_trial_policy():
    table=Table.construct(FakeWater(),8e6,10,200,1.)
    with pytest.raises(ValueError,match='Temperatura fuori'):
        table.at_t(210.)
    with pytest.raises(ValueError,match='Entalpia fuori'):
        table.at_h(table.h[-1]+10.)
    assert float(table.at_h(table.h[-1]+10.,solver_trial=True)) == pytest.approx(table.t[-1])
    assert float(table.at_h(table.h[0]-10.,solver_trial=True)) == pytest.approx(table.t[0])


def test_external_convection_film_beyond_table_rejected():
    s=mock_sim()
    with pytest.raises(ValueError,match='Temperatura fuori'):
        natural_convection_flux(151.,50.,s.c.diametro_esterno_m,s.pool_table)


def test_prhr_switch_has_no_1K_smoothstep_and_no_sat_regime():
    s=mock_sim()
    b=s.boiling
    tpool=60.;p=102500.
    ts=b.sat(p).temperature_C
    onset=b.onset_T(tpool,p,b.sat(p))
    assert onset>ts
    left=float(b.flux(onset-1e-7,tpool,p)[0])
    right=float(b.flux(onset,tpool,p)[0])
    nc,ho,_,_=natural_convection_flux(onset,tpool,s.c.diametro_esterno_m,s.pool_table)
    nb=float(rohsenow_saturated_heatflux(onset,b.sat(p),s.c.csf_rohsenow,s.c.rohsenow_n))
    expected=math.hypot(float(nc),nb-float(ho)*(onset-ts))
    assert right==pytest.approx(expected,rel=1e-12)
    assert left==pytest.approx(float(nc),rel=1e-5)
    assert not hasattr(s.c,'ampiezza_attivazione_K')
    assert not hasattr(s.c,'arresta_se_chf_riferimento')
    flux,diagnostic=b.flux(np.array([onset-1.,onset+.2]),tpool,p,diagnostic=True)
    assert set(np.unique(diagnostic['regime']))<={0,1}


def test_saturated_bulk_not_implemented_and_event_mandatory():
    s=mock_sim()
    events,names=s.events()
    assert any('SATURO' in x for x in names)
    with pytest.raises(ValueError,match='BOILING_SATURO_NON_IMPLEMENTATO'):
        s.boiling.flux(110.,100.,101325.)
    assert not hasattr(s.c,'arresta_se_piscina_quasi_satura')
    from dataclasses import replace as dc_replace
    with pytest.raises(ValueError, match='Margine'):
        validate(dc_replace(s.c,margine_pool_sat_K=.1))


def test_chf_is_only_diagnostic_no_event():
    s=mock_sim()
    _,names=s.events()
    assert not any('CHF' in name for name in names)
    _,d=s.boiling.flux(110.,60.,102325.,diagnostic=True)
    assert d['chf_saturated_proxy_W_m2']>0
    assert d['qratio_to_chf']>=0


def test_energy_balance_transient_before_after_onb():
    c=replace(CFG,durata_ore=.15, n_celle_serpentina=10,
              n_celle_mandata=5,n_celle_ritorno=5,
              usa_evaporazione_shah=False,output_ogni_s=30.,max_passo_s=15,
              piscina_t0_C=60.,temperatura_iniziale_secondario_C=275.,temperatura_iniziale_parete_C=110.,potenza_riscaldatore_kw=0.)
    r=LoopSimulator(c,10.,FakeWater()).run()
    assert max(r.onb_fraction)>0
    assert all(np.isfinite(r.energy_residual_J))
    assert max(abs(r.energy_residual_J)) < 15
    assert 'BOILING_CONV_BLEND_REGOLARIZZAZIONE_NON_SPERIMENTALE' not in r.flags


def test_shah_outside_domain_only_allowed_for_solver_trial():
    s=mock_sim(usa_evaporazione_shah=True)
    with pytest.raises(ValueError,match='SHAH_FUORI_DOMINIO'):
        s.pool.evaporation(95.)
    m,_,_=s.pool.evaporation(95.,solver_trial=True)
    assert m>=0
