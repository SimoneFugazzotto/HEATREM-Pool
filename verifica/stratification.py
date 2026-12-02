"""Reproducible stratified-model checks without editing config.py.

python verifica/stratification.py --quick runs analytical and structural cases.
Without --quick also run physical transients, 0D comparisons and refinements.
Numerical benchmarks are not experimental pool validation."""
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import time
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
import pool
from pool import prepare_pool, geometry, transport, implicit_step
from correlations import Table, saturation_temperature
from solver import simulate, validate_input
from main import export


def parameters(**changes):
    data = {k:v for k,v in vars(config).items() if not k.startswith('_')}
    return SimpleNamespace(**(data | changes))


class ConstantProperties:
    """Analytical fluid: constant rho and conductivity; variable cp in one test."""
    def __init__(self, b=0.):
        self.b = b

    def h_from_t(self, T):
        T = np.asarray(T)
        return 4000*T+self.b*T*T

    def at_h(self, h, solver_trial=False):
        h = np.asarray(h)
        return h/4000 if self.b == 0 else 2*h/(4000+np.sqrt(4000**2+4*self.b*h))

    def at_t(self, T):
        T = np.asarray(T)
        return dict(rho=np.full_like(T,1000.), k=np.full_like(T,.6), cp=4000+2*self.b*T)


def analytical_case(temperature, b=0.):
    c = parameters(N_b=1, N_u=2,
                  m_dot_kg_s=0., pool_model='stratified')
    table = ConstantProperties(b)
    p = prepare_pool(c, 8., table)
    h = table.h_from_t(np.array(temperature, dtype=float))
    mass = 1000*(8*.30-p['tube_volume'])
    y = np.concatenate(([0.],h,[mass,0.,0.,0.,0.]))
    indices = dict(layers=slice(1,5), mass=5, cumulative=slice(6,10), walls=slice(10,10))
    return c, p, y, indices


def analytical_powers(p, indices, inlet=None, UA=0., me=0., hv=2.6e6, loss=0.):
    def sources(y):
        T=p['table'].at_h(y[indices['layers']])
        q=np.zeros(p['n'])
        if inlet is not None:
            q[p['tube_index']] = UA*(inlet-T[p['tube_index']])
        q[-1] -= loss+me*hv
        return dict(circuit=np.zeros(1), walls=np.zeros(0), pool=q,
                    m_dot_ev=me, cumulative=np.array([me,me*hv,loss,0.]))
    return sources


class Conservation(unittest.TestCase):
    def test_paper_infinite_conductivity_limit(self):
        # Independent solution: node balances plus mixing multipliers.
        # Three common upper temperatures implement the infinite-conductivity limit.
        c,p,old,ix=analytical_case([20,20,20,20])
        dt,UA,Tin,loss=120.,150.,60.,100.
        sources=analytical_powers(p,ix,Tin,UA,loss=loss)
        next_state,info=implicit_step(old,dt,sources,p,ix,np.ones(1),np.zeros(0))
        g=geometry(old[ix['layers']],old[ix['mass']],p)
        C=g['masses']*4000
        d=np.diff(g['z_faces'])/2
        G=8*.6/(d[:-1]+d[1:])
        A=np.zeros((6,6));rhs=np.zeros(6)
        A[:4,:4]=np.diag(C/dt);rhs[:4]=C/dt*20
        for j in range(3):
            A[j,j]+=G[j];A[j+1,j+1]+=G[j]
            A[j,j+1]-=G[j];A[j+1,j]-=G[j]
        A[1,1]+=UA;rhs[1]+=UA*Tin;rhs[3]-=loss
        for k,j in enumerate([1,2]):
            A[j,4+k]=1;A[j+1,4+k]=-1
            A[4+k,j]=1;A[4+k,j+1]=-1
        reference=np.linalg.solve(A,rhs)
        np.testing.assert_allclose(p['table'].at_h(next_state[ix['layers']]),reference[:4],atol=1e-8)
        np.testing.assert_allclose(info['mixing'][1:],reference[4:],atol=1e-5)

    def test_enthalpy_mixing_variable_cp(self):
        _,p,y,ix=analytical_case([60,45,30,20],b=25.)
        before=geometry(y[ix['layers']],y[ix['mass']],p)
        h_expected=np.dot(before['masses'],y[ix['layers']])/y[ix['mass']]
        q=analytical_powers(p,ix)
        next_state,_=implicit_step(y,30.,q,p,ix,np.ones(1),np.zeros(0))
        np.testing.assert_allclose(next_state[ix['layers']],h_expected,atol=1e-6)
        T_expected=float(p['table'].at_h(h_expected))
        self.assertGreater(abs(T_expected-np.average([60,45,30,20],weights=before['masses'])),.1)

    def test_stable_diffusion_without_mixing(self):
        _,p,y,ix=analytical_case([20,30,40,50])
        q=analytical_powers(p,ix)
        next_state,info=implicit_step(y,30.,q,p,ix,np.ones(1),np.zeros(0))
        self.assertEqual(len(set(info['groups'])),4)
        self.assertGreater(next_state[1],y[1])
        self.assertLess(next_state[4],y[4])
        np.testing.assert_allclose(info['mixing'],0.,atol=1e-5)

    def test_constraint_release_during_cooling(self):
        _,p,y,ix=analytical_case([20,40,40,40])
        q=analytical_powers(p,ix,inlet=10.,UA=200.)
        next_state,info=implicit_step(y,60.,q,p,ix,np.ones(1),np.zeros(0))
        self.assertLess(next_state[2],next_state[3])
        self.assertEqual(len(set(info['groups'])),4)

    def test_evaporation_mass_and_energy(self):
        _,p,y,ix=analytical_case([40,40,40,40])
        dt,me,hv=60.,.01,2.6e6
        before=geometry(y[ix['layers']],y[ix['mass']],p)
        q=analytical_powers(p,ix,me=me,hv=hv)
        next_state,info=implicit_step(y,dt,q,p,ix,np.ones(1),np.zeros(0))
        after=geometry(next_state[ix['layers']],next_state[ix['mass']],p)
        self.assertAlmostEqual(next_state[ix['mass']],y[ix['mass']]-dt*me,places=8)
        delta=np.dot(after['masses'],next_state[ix['layers']])-np.dot(before['masses'],y[ix['layers']])
        self.assertAlmostEqual(delta,-dt*me*hv,places=4)
        self.assertAlmostEqual(next_state[7],dt*me*hv,places=6)
        self.assertLess(after['H'],before['H'])
        self.assertGreater(np.max(abs(info['F'])),0)

    def test_iapws_geometry_and_opposite_fluxes(self):
        c=parameters()
        tab=Table.construct(c.p_a_Pa,.05,99.,.5)
        p=prepare_pool(c,12.,tab)
        mass=float(tab.at_t(20.)['rho'])*(8*.30-p['tube_volume'])
        h0=np.full(p['n'],tab.h_from_t(20.))
        h1=np.array([tab.h_from_t(T) for T in np.linspace(20,60,p['n'])])
        g0=geometry(h0,mass,p);g1=geometry(h1,mass-.1,p)
        self.assertAlmostEqual(g1['masses'].sum(),mass-.1,places=9)
        volume=(g1['masses']/g1['rho']).sum()
        self.assertAlmostEqual(volume+p['tube_volume'],8*g1['H'],places=12)
        q,_,_=transport(h1,g1,g0,30.,p)
        self.assertLess(abs(q.sum()),1e-8)
        self.assertAlmostEqual(g1['z_faces'][p['tube_index']],.05)
        self.assertAlmostEqual(g1['z_faces'][p['tube_index']+1],.1103)

    def test_jacobian_against_independent_finite_differences(self):
        original=pool.root
        checked=[]
        def verify(fun,x0,jac=None,**options):
            if jac is not None and not checked:
                for jump in [5.,90.]:
                    x=x0.copy()
                    x[-2*config.N_s:]+=jump
                    J=jac(x)
                    reference=np.empty_like(J)
                    for j in range(len(x)):
                        dx=1e-5
                        a=x.copy();b=x.copy();a[j]+=dx;b[j]-=dx
                        reference[:,j]=(fun(a)-fun(b))/(2*dx)
                    np.testing.assert_allclose(J,reference,rtol=.003,atol=2e-4)
                checked.append(True)
            return original(fun,x0,jac=jac,**options)
        pool.root=verify
        try:
            simulate(8.,parameters(duration_h=.005,output_interval_s=18.))
        finally:
            pool.root=original
        self.assertTrue(checked)

    def test_jacobian_with_assigned_boiling_branch(self):
        original=pool.root
        checked=[]
        def verify(fun,x0,jac=None,**options):
            if jac is not None and not checked and np.max(x0[-2*config.N_s:])>106.:
                J=jac(x0)
                reference=np.empty_like(J)
                for j in range(len(x0)):
                    a=x0.copy();b=x0.copy();a[j]+=1e-5;b[j]-=1e-5
                    reference[:,j]=(fun(a)-fun(b))/2e-5
                np.testing.assert_allclose(J,reference,rtol=.003,atol=2e-4)
                checked.append(True)
            return original(fun,x0,jac=jac,**options)
        pool.root=verify
        try:
            simulate(8.,parameters(duration_h=.1,output_interval_s=120.,T_p0_C=80.,
                               T_c0_C=150.))
        finally:
            pool.root=original
        self.assertTrue(checked)

    def test_stratification_input(self):
        for change in [dict(pool_model='other'),dict(N_b=0),
                         dict(N_u=1.5),dict(dt_strat_max_s=0)]:
            with self.assertRaises(ValueError):
                validate_input(parameters(**change),8.)

    def test_stop_between_outputs(self):
        c,p,y,ix=analytical_case([40,40,40,40])
        c.duration_h=1/60
        c.output_interval_s=60.
        c.dt_max_s=c.dt_strat_max_s=30.
        me=.01
        limit=y[ix['mass']]-.175
        def event(t,y):
            return y[ix['mass']]-limit
        q=analytical_powers(p,ix,me=me)
        r=pool.integrate_layers(q,y,p,ix,np.ones(1),np.zeros(0),[event],c)
        self.assertAlmostEqual(r.t[-1],17.5,places=4)
        self.assertGreaterEqual(event(r.t[-1],r.y[:,-1]),-1e-8)
        self.assertEqual(len(r.t_events[0]),1)
        self.assertEqual(len(r.t),2)
        self.assertAlmostEqual(r.y[6,-1],.175,places=6)

    def test_tube_uncovering_stop(self):
        c,p,y,ix=analytical_case([40,40,40,40])
        c.duration_h=1/60
        c.output_interval_s=60.
        c.dt_max_s=c.dt_strat_max_s=30.
        me=100.
        def event(t,y):
            return geometry(y[ix['layers']],y[ix['mass']],p,True)['H']-p['tube_top']
        q=analytical_powers(p,ix,me=me,hv=160000.)
        r=pool.integrate_layers(q,y,p,ix,np.ones(1),np.zeros(0),[event],c)
        self.assertAlmostEqual(r.t[-1],1000*8*(.30-p['tube_top'])/me,places=4)
        self.assertGreaterEqual(event(r.t[-1],r.y[:,-1]),0.)
        self.assertEqual(len(r.t_events[0]),1)

    def test_physical_stops_during_cooling(self):
        cases=[('CORRELATION_VALIDITY_LIMIT: Shah surface water temperature',
                dict(T_p0_C=7.2,T_a_C=7.,relative_humidity=.1,
                     T_c0_C=7.2,T_r_C=-10.,correlation_validity='stop')),
              ('CORRELATION_VALIDITY_LIMIT: Surface condensation',
               dict(T_p0_C=20.,T_a_C=30.,relative_humidity=.5,
                    T_c0_C=20.,T_r_C=-100.,correlation_validity='stop'))]
        for event,change in cases:
            r=simulate(8.,parameters(Q_H_kW=0.,u_m_s=3.,**change))
            self.assertTrue(r['event'].startswith(event))
            self.assertLess(r['time_s'][-1],8*3600)
            self.assertLess(np.max(abs(r['R_M_kg'])),1e-6)
            self.assertLess(np.max(abs(r['R_E_J'])),1.)


def transients(cases=None, outcomes_name='outcomes.json'):
    out=ROOT/'results'/'stratification_verification'
    out.mkdir(parents=True,exist_ok=True)
    if cases is None:
        cases=[('layers_L8',8.,{}),('layers_L10',10.,{}),('layers_L12',12.,{}),
          ('uniform_L8',8.,dict(pool_model='uniform')),
          ('time_half_L8',8.,dict(dt_strat_max_s=15.)),
          ('time_quarter_L8',8.,dict(dt_strat_max_s=7.5)),
          ('space_coarse_L8',8.,dict(N_b=max(1,config.N_b//2),
                                    N_u=max(1,config.N_u//2))),
          ('space_fine_L8',8.,dict(N_b=2*config.N_b,
                                  N_u=2*config.N_u)),
          ('wind_L8',8.,dict(u_m_s=3.))]
    outcomes={}
    results={}
    for name,L,changes in cases:
        c=parameters(**changes)
        print(name,flush=True)
        tic=time.perf_counter();r=simulate(L,c);seconds=time.perf_counter()-tic
        assert np.max(abs(r['R_M_kg']))<1e-5
        assert np.max(abs(r['R_E_J']))<2e-5*max(c.Q_H_kW*1000*r['time_s'][-1],1.)
        assert np.min(np.diff(r['T_layers_C'],axis=0),initial=0)>-1e-6
        export(r,out/name/'csv')
        np.savez_compressed(out/name/'results.npz',**{k:v for k,v in r.items() if isinstance(v,np.ndarray)})
        (out/name/'input.json').write_text(json.dumps(vars(c),indent=2),encoding='utf-8')
        outcomes[name]=dict(seconds=seconds,event=r['event'],time_h=r['time_s'][-1]/3600,
                         T_mean_C=float(r['T_p_C'][-1]),T_s_C=float(r['T_s_C'][-1]),
                         T_bottom_C=float(r['T_layers_C'][0,-1]),M_ev_kg=float(r['M_ev_kg'][-1]),
                         H_cm=float(r['H_m'][-1]*100),
                         max_energy_residual_J=float(np.max(abs(r['R_E_J']))),
                         max_mass_residual_kg=float(np.max(abs(r['R_M_kg']))),
                         n_evaluations=int(r['n_evaluations']))
        print(json.dumps(outcomes[name]),flush=True)
        results[name]=r
        (out/outcomes_name).write_text(json.dumps(outcomes,indent=2),encoding='utf-8')
    return outcomes,results


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Conservation)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    if not outcome.wasSuccessful():
        raise SystemExit(1)
    if '--quick' not in sys.argv:
        transients()
        from stratification_report import report
        report()
