"""Physical and numerical checks: python verifica/atmospheric_exchange.py.

Preserve config.py. Save inputs, CSVs and reports for both policies.
These checks verify implementation; they do not replace pool measurements."""
from pathlib import Path
from types import SimpleNamespace
import importlib.util
import csv
import json
import math
import sys
import time
import unittest
import numpy as np
from scipy.integrate import solve_ivp, trapezoid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config
from correlations import (EVAPORATION_MODELS, vapor, evaporation, moist_air_properties, moist_air_density,
                          air_property_table, atmospheric_heat_transfer, combine_convection, F_A,
                          correlation_checks)
from solver import simulate, validate_input
from main import export

OUT = ROOT/'results'/'atmospheric_verification'


def parameters(**changes):
    data = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    # Isolate atmospheric exchange from the stratified-pool extension.
    data['pool_model'] = 'uniform'
    return SimpleNamespace(**(data | changes))


class Correlations(unittest.TestCase):
    """Boundary values, signs, previous reference and gas-film solution."""

    @classmethod
    def setUpClass(cls):
        cls.c = parameters()
        cls.pa = cls.c.relative_humidity*vapor(cls.c.T_a_C)[1]
        cls.table = air_property_table(cls.c, cls.pa)

    def test_maximum_and_combined(self):
        self.assertEqual(combine_convection(7, 0, 'maximum'), 7)
        self.assertAlmostEqual(combine_convection(7, 0, 'combined'), 7)
        self.assertAlmostEqual(combine_convection(7, 7, 'combined')/7, 2**(1/3.5))
        for hn, hf in [(2, 8), (7, 7), (12, 1)]:
            hm = combine_convection(hn, hf, 'maximum')
            hc = combine_convection(hn, hf, 'combined')
            self.assertLessEqual(hm, hc)
            self.assertLessEqual(hc/hm, 2**(1/3.5)+1e-14)

    def test_ackermann_from_differential_equation(self):
        # Steady film: theta'' = phi*theta', theta(0)=1, theta(1)=0.
        # Solve two initial-value problems to find the slope satisfying the boundary.
        for phi in [0, 1e-8, 0.1, 1, 5]:
            def rhs(x, y):
                return [y[1], phi*y[1]]
            a = solve_ivp(rhs, (0, 1), [1, 0], rtol=1e-11, atol=1e-12)
            b = solve_ivp(rhs, (0, 1), [1, -1], rtol=1e-11, atol=1e-12)
            slope = a.y[0, -1]/(b.y[0, -1]-a.y[0, -1])
            self.assertAlmostEqual(F_A(phi), -slope, places=9)
        self.assertEqual(F_A(0), 1)
        self.assertEqual(F_A(1000), 0)
        self.assertEqual(F_A(math.inf), 0)

    def test_shah_unchanged(self):
        # Load the archived GitHub reference without editing its source.
        path = ROOT/'archivio'/'semplice_prima_riordino'/'correlations.py'
        spec = importlib.util.spec_from_file_location('correlazioni_precedenti', path)
        old = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = old
        spec.loader.exec_module(old)
        for T in [7.1, 20, 60, 80, 94.2]:
            for u in [0, 1, 3, 8.5]:
                c = parameters(u_m_s=u, T_a_C=5, evaporation_model='shah')
                pa = 0.5*vapor(5)[1]
                np.testing.assert_array_equal(evaporation(T, c, 8, pa),
                                              old.evaporazione(T, SimpleNamespace(aria_t_C=c.T_a_C,
                                                  pressione_atm_Pa=c.p_a_Pa,
                                                  vento_a_03m_m_s=c.u_m_s), 8, pa))

    def test_evaporation_selection(self):
        def evaluate(model, wind):
            c = parameters(evaporation_model=model, u_m_s=wind)
            return evaporation(20, c, 8, self.pa)

        self.assertEqual(evaluate('sr-q', 0), evaluate('shah', 0))
        self.assertNotEqual(evaluate('sr-q', 0), evaluate('sr', 0))
        self.assertEqual(evaluate('sr-q', 1e-6), evaluate('sr', 1e-6))
        legacy = parameters(u_m_s=1)
        del legacy.evaporation_model
        self.assertEqual(evaporation(20, legacy, 8, self.pa), evaluate('shah', 1))
        for model in EVAPORATION_MODELS:
            mass, power, enthalpy = evaluate(model, 1)
            self.assertGreater(mass, 0)
            self.assertEqual(power, mass*enthalpy)

    def test_ryan_harleman_adams_match_workbook(self):
        # Data/HEATREM_Evaporazione_Campagne.xlsx, sheet "Regime HEATREM": 2 x 4 m, T_w 60 C,
        # T_a 20 C, RH 50 %, 101325 Pa; E in kg/(m2 h) for wind at 0.3 m of 0, 1 and 3 m/s.
        expected = {0: (2.68802, 2.68802), 1: (3.89143, 3.83806), 3: (6.29827, 8.64712)}
        pa = 0.5*vapor(20)[1]
        for wind, values in expected.items():
            for model, e in zip(('ryan-harleman', 'adams'), values):
                c = parameters(evaporation_model=model, u_m_s=wind, T_a_C=20)
                flux = evaporation(60, c, 8, pa)[0]/8*3600
                self.assertAlmostEqual(flux, e, delta=2e-5*e, msg=f'{model}, u = {wind} m/s')
            c = parameters(evaporation_model=model)
            self.assertEqual(evaporation(20, c, 8, vapor(20)[1])[:2], (0, 0))

    def test_mixture_properties_and_density(self):
        from iapws.humidAir import Air
        a = Air(T=300, P=0.101325)
        p = moist_air_properties(26.85, 101325, 0)
        self.assertAlmostEqual(p['mu'], a.mu)
        self.assertAlmostEqual(p['k'], a.k)
        self.assertAlmostEqual(p['cp'], a.cp*1000)
        self.assertAlmostEqual(moist_air_density(26.85, 101325, 0), 101325/(287.05*300))
        self.assertLess(moist_air_density(26.85, 101325, 2000),
                        moist_air_density(26.85, 101325, 0))
        p = moist_air_properties(50, 101325, 25000)
        self.assertTrue(all(math.isfinite(v) and v > 0 for v in p.values()))

    def test_signs_and_radiation(self):
        c = parameters(T_a_C=30, T_r_C=30)
        pa = 0.1*vapor(30)[1]
        table = air_property_table(c, pa)
        for T, sign in [(20, -1), (30, 0), (80, 1)]:
            e = evaporation(T, c, 8, pa)[0]
            a = atmospheric_heat_transfer(T, c, 8, pa, e, table)
            self.assertEqual(np.sign(a['Q_conv']), sign)
            self.assertEqual(np.sign(a['Q_rad']), sign)
        a = atmospheric_heat_transfer(80, self.c, 8, self.pa, 0, self.table)
        self.assertAlmostEqual(a['Q_rad'], 3557.325702293903, places=6)
        self.assertEqual(a['F_A'], 1)
        self.assertEqual(a['h_f'], 0)

    def test_lengths_and_wind_transition(self):
        c = parameters(u_m_s=1)
        a = atmospheric_heat_transfer(80, c, 8, self.pa, 0, self.table)
        c.L_f_m = 2
        b = atmospheric_heat_transfer(80, c, 8, self.pa, 0, self.table)
        self.assertAlmostEqual(b['h_f']/a['h_f'], math.sqrt(2))
        self.assertEqual(a['h_n'], b['h_n'])
        nu = float(np.interp(80, self.table['t'], self.table['mu'])) \
             /float(np.interp(80, self.table['t'], self.table['rho']))
        values = []
        for re in [5e5*(1-1e-8), 5e5*(1+1e-8)]:
            c.u_m_s = re*nu/c.L_f_m
            values.append(atmospheric_heat_transfer(80, c, 8, self.pa, 0, self.table)['h_f'])
        self.assertLess(abs(values[1]/values[0]-1), 0.002)

    def test_invalid_input(self):
        for change in [dict(mixed_convection_model='other'), dict(evaporation_model='other'), dict(epsilon=1.1),
                         dict(T_r_C=-274), dict(L_f_m=0),
                         dict(u_m_s=float('nan')), dict(correlation_validity='skip')]:
            with self.assertRaises(ValueError):
                validate_input(parameters(**change), 8)

    def test_validity_policy_on_accepted_steps(self):
        for model in ('uniform', 'stratified'):
            with self.subTest(model=model):
                c = parameters(pool_model=model, duration_h=0.025, output_interval_s=90,
                               N_m=3, N_s=4, N_r=3, property_table_step_C=2,
                               T_p0_C=7.12, T_c0_C=7.12, T_a_C=7, T_r_C=-100,
                               relative_humidity=0.1, u_m_s=3, Q_H_kW=0,
                               correlation_validity='warn')
                warned = simulate(8, c)
                self.assertEqual(warned['event'], 'DURATION_COMPLETED')
                self.assertLess(warned['T_s_C'][-1], 7.1)
                self.assertEqual(sum('Shah surface water temperature' in w for w in warned['warnings']), 1)
                self.assertTrue(any('extrapolating' in w for w in warned['warnings']))

                c.correlation_validity = 'stop'
                stopped = simulate(8, c)
                self.assertIn('CORRELATION_VALIDITY_LIMIT: Shah surface water temperature', stopped['event'])
                self.assertTrue(0 < stopped['time_s'][-1] < 90)
                self.assertAlmostEqual(stopped['T_s_C'][-1], 7.1, places=6)
                self.assertFalse(any('extrapolating' in w for w in stopped['warnings']))

                c.u_m_s = 9
                del c.correlation_validity
                with self.assertRaisesRegex(ValueError, r'CORRELATION_VALIDITY_LIMIT: Shah wind speed.*t=0 s'):
                    simulate(8, c)

    def test_validity_of_active_convection_branches(self):
        atmosphere = dict(Ra=1e4, natural_Ra_range=(1e4, 1e11), Re=5e5, Pr=61)
        re = np.array([2300., 4000., 5e6])
        pr = np.array([0.3, 0.5, 2000.])
        ra = np.array([0., 1e-6, 1e12])
        self.assertTrue(all(check.margin >= 0 for check in correlation_checks(94.2, re, pr, ra, atmosphere)))

        re[-1] += 1
        pr[1] -= 0.01
        ra[1] /= 10
        atmosphere.update(Ra=9999., Re=5e5+1)
        violations = {check.quantity for check in correlation_checks(94.2, re, pr, ra, atmosphere)
                      if check.margin < 0}
        self.assertEqual(violations, {'Gnielinski Re (maximum cell)', 'Gnielinski Pr (minimum cell)',
                                      'Churchill–Chu Ra (minimum cell)', 'Natural surface convection Ra',
                                      'Forced surface convection Pr'})


def check_balances(r, c):
    """Mass/energy conservation and independent power quadrature."""
    np.testing.assert_allclose(r['M_p_kg']+r['M_ev_kg'],
                               r['M_p_kg'][0], rtol=0, atol=1e-7)
    reference_energy = max(1e6, c.Q_H_kW*1000*r['time_s'][-1])
    assert np.max(abs(r['R_E_J'])) < 1e-5*reference_energy
    assert np.all(np.diff(r['M_ev_kg']) >= -1e-8)
    assert np.all((r['F_A'] >= 0) & (r['F_A'] <= 1))
    assert np.all(r['h_eff_W_m2K'] <= r['h0_W_m2K']+1e-12)
    for energy, power in [('E_conv_J', 'Q_conv_W'),
                             ('E_rad_J', 'Q_rad_W'),
                             ('E_v_J', 'Q_v_W')]:
        integral = trapezoid(r[power], r['time_s'])
        assert abs(integral-r[energy][-1]) < max(10, abs(r[energy][-1])*0.002)


def compare_policies():
    """Read verified CSVs; compare final states at identical coil length and wind."""
    L = config.coil_lengths_m[0]
    rows = ['', '## Policy comparison at identical coil length', '',
             f'L = {L:g} m. Differences are combined minus maximum.', '',
             '| Wind [m/s] | T combined [C] | T maximum [C] | Evaporated combined [kg] | Evaporated maximum [kg] | Delta mass [kg] |',
             '|---|---|---|---|---|---|']
    tag = f'L{L:g}m'.replace('.', 'p')
    for u in [0, 1, 3]:
        final = []
        for model in ['combined', 'maximum']:
            folder = (f'{model}_wind{u}ms' if u != 3 else
                        ('wind3' if model == 'combined' else 'wind3_maximum'))
            with (OUT/folder/'csv'/f'transient_{tag}.csv').open(encoding='utf-8-sig') as f:
                final.append(list(csv.DictReader(f, delimiter=';'))[-1])
        a, b = final
        ma, mb = float(a['M_ev_kg']), float(b['M_ev_kg'])
        rows.append(f'| {u} | {float(a["T_p_C"]):.6f} | {float(b["T_p_C"]):.6f} | '
                     f'{ma:.6f} | {mb:.6f} | {ma-mb:.6f} |')
    return rows


def transients():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, results = [], {}
    start = time.perf_counter()
    # Full matrix: both policies, every coil length, calm air and wind.
    for u in [0, 1]:
        for model in ['combined', 'maximum']:
            for L in config.coil_lengths_m:
                c = parameters(mixed_convection_model=model, u_m_s=u)
                print(f'Checking {model}, wind {u:g} m/s, L={L:g} m...', flush=True)
                r = simulate(L, c)
                check_balances(r, c)
                assert r['event'] == 'DURATION_COMPLETED'
                folder = OUT/f'{model}_wind{u:g}ms'
                export(r, folder/'csv')
                (folder/'input.json').write_text(json.dumps(vars(c), indent=2), encoding='utf-8')
                results[u, model, L] = r
                rows.append(dict(u_m_s=u, model=model, L_m=L,
                                  T_final_C=float(r['T_p_C'][-1]),
                                  M_ev_kg=float(r['M_ev_kg'][-1]),
                                  Q_conv_final_W=float(r['Q_conv_W'][-1]),
                                  Q_rad_final_W=float(r['Q_rad_W'][-1]),
                                  max_energy_residual_J=float(np.max(abs(r['R_E_J'])))))
                print('  PASSED:', rows[-1], flush=True)
    # In calm air both policies coincide: forced convection is zero.
    for L in config.coil_lengths_m:
        a, b = results[0, 'combined', L], results[0, 'maximum', L]
        np.testing.assert_allclose(a['T_p_C'], b['T_p_C'], atol=0.002, rtol=0)
        np.testing.assert_allclose(a['M_ev_kg'], b['M_ev_kg'], atol=0.005, rtol=0)
    L = config.coil_lengths_m[0]
    # Time/property convergence: tighter tolerances and half the step.
    c = parameters(u_m_s=1, mixed_convection_model='combined', rtol=config.rtol/10,
                  dt_max_s=config.dt_max_s/2,
                  property_table_step_C=config.property_table_step_C/2,
                  atol_h_Jkg=config.atol_h_Jkg/10,
                  atol_Tw_K=config.atol_Tw_K/10)
    print('Checking time-step and property-table refinement...', flush=True)
    end = simulate(L, c)
    check_balances(end, c)
    export(end, OUT/'refinement'/'csv')
    base = results[1, 'combined', L]
    delta_T = float(np.max(abs(end['T_p_C']-base['T_p_C'])))
    delta_m = float(np.max(abs(end['M_ev_kg']-base['M_ev_kg'])))
    assert delta_T < 0.02 and delta_m < 0.05
    # Stronger wind: check branches and physical stops during cooling.
    print('Checking 3 m/s wind and cooling without a heater...', flush=True)
    for name, c in [
        ('wind3', parameters(u_m_s=3, mixed_convection_model='combined')),
        ('wind3_maximum', parameters(u_m_s=3, mixed_convection_model='maximum')),
        ('lower_limit', parameters(duration_h=8, T_p0_C=7.2, T_a_C=7,
                                     relative_humidity=0.1, u_m_s=3,
                                     Q_H_kW=0, T_c0_C=7.2,
                                     T_r_C=-10, correlation_validity='stop')),
        ('condensation', parameters(T_p0_C=20, T_a_C=30, relative_humidity=0.5,
                              u_m_s=3, Q_H_kW=0,
                              T_c0_C=20, T_r_C=-100, correlation_validity='stop'))]:
        r = simulate(L, c)
        check_balances(r, c)
        export(r, OUT/name/'csv')
        (OUT/name/'input.json').write_text(json.dumps(vars(c), indent=2), encoding='utf-8')
        if name == 'lower_limit':
            assert r['event'].startswith('CORRELATION_VALIDITY_LIMIT: Shah surface water temperature')
        elif name == 'condensation':
            assert r['event'].startswith('CORRELATION_VALIDITY_LIMIT: Surface condensation')
        else:
            assert r['event'] == 'DURATION_COMPLETED'
        print('  PASSED:', name, r['event'], flush=True)
    (OUT/'summary.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    text = ['# Atmospheric-exchange verification', '',
             'Correlation and IAPWS/LSODA transient checks: PASSED.', '',
             '| Wind [m/s] | Policy | L [m] | Final T [C] | Evaporated [kg] | Max R_E [J] |',
             '|---|---|---|---|---|---|']
    for r in rows:
        text.append(f'| {r["u_m_s"]:g} | {r["model"]} | {r["L_m"]:g} | '
                     f'{r["T_final_C"]:.6f} | {r["M_ev_kg"]:.6f} | {r["max_energy_residual_J"]:.6g} |')
    text += ['', f'Refinement: max pool-temperature difference {delta_T:.6g} C; evaporated mass {delta_m:.6g} kg.',
              'Thresholds fixed before the test: 0.02 C and 0.05 kg.',
              'Energy residual <1e-5 of reference energy; mass residual <1e-7 kg.',
              'Independent power quadrature: agreement within 0.2% (minimum 10 J).',
              'Also checked 3 m/s wind with both policies and stops at 7.1 C and condensation onset.', '',
              'Refinement covers time and property tables; it is not a new coil spatial-resolution check.',
              'Numerical verification is not experimental validation of the combined model.',
              f'Transient-check duration: {time.perf_counter()-start:.1f} s.', '',
              'Reproduce: `.venv/Scripts/python.exe verifica/atmospheric_exchange.py`.']
    text += compare_policies()
    (Path(__file__).parent/'SCAMBI_ATMOSFERICI_ESITO.md').write_text('\n'.join(text)+'\n', encoding='utf-8')


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Correlations)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if '--correlations-only' not in sys.argv:
        transients()
