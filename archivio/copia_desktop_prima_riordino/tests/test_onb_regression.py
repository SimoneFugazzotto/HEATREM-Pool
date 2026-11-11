"""Regressione del falso avanzamento ONB del caso IAPWS da 10 m."""
import csv
import numpy as np
import pytest
from config import CFG
from solver import LoopSimulator
from analysis import export_run


def test_iapws_10m_onb_profile_and_wall_energy(tmp_path):
    pytest.importorskip('iapws')
    from properties import IAPWSWater
    s=LoopSimulator(CFG,10.,IAPWSWater())
    r=s.run()
    assert r.event_name=='DURATA_COMPLETATA'
    # Originale: 103.43, 97.51, 102.02 C. Il minimo spurio non deve tornare.
    assert r.coil_Tw_o_C[16,-1]==pytest.approx(102.74,abs=.02)
    assert np.all(np.diff(r.coil_Tw_o_C[:,-1])<0)
    # Verifica integrale indipendente su 600 s finali, ormai quasi stazionari.
    delta=r.wall_stored_energy_J[-1]-r.wall_stored_energy_J[-6]
    integrated=np.trapezoid(r.q_fluid_to_wall_W[-6:]-r.q_pool_W[-6:],r.t_s[-6:])
    assert abs(integrated-delta)<10.
    # Ricostruisci lo stesso istante dagli stati esportati, senza cache.
    y=np.r_[r.h_pipe[:,-1],s.pool_table.h_from_t(r.pool_T[-1]),r.pool_M[-1],
            0.,0.,0.,r.coil_Tw_i_C[:,-1],r.coil_Tw_o_C[:,-1]]
    f=s.rhs(r.t_s[-1],y)
    derivative=s.wall_capacity_half@(f[s.wall_i_slice]+f[s.wall_o_slice])
    assert derivative==pytest.approx(r.wall_accumulation_rate_W[-1],abs=1e-8)
    export_run(r,tmp_path)
    with (tmp_path/'transitorio_L10m.csv').open(encoding='utf-8-sig') as file:
        rows=list(csv.DictReader(file,delimiter=';'))
    last=rows[-1]
    assert float(last['tempo_s'])==r.t_s[-1]
    assert float(last['accumulo_parete_kW'])*1000==pytest.approx(derivative,abs=1e-8)
    assert float(last['E_accumulata_parete_MJ'])*1e6==pytest.approx(r.wall_stored_energy_J[-1])
