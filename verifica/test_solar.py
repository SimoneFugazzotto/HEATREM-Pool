"""Verify shortwave partition and its coupling to the two pool solvers."""
from pathlib import Path
from types import SimpleNamespace
import csv
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from main import export, plots
from pool import shortwave_heating
from solver import simulate, validate_input


def parameters(**changes):
    values = {name: value for name, value in vars(config).items() if not name.startswith('_')}
    values.pop('solar_model', None)
    values['solar_absorptance'] = None
    return SimpleNamespace(**(values | changes))


class SolarTests(unittest.TestCase):
    def test_partition_and_floor_limit(self):
        faces = np.array([0., .05, .11, .30])
        entering = 6000.
        layer_power, floor_power = shortwave_heating(faces, entering, 0.)
        self.assertTrue(np.all(layer_power >= 0))
        self.assertGreater(layer_power[-1], floor_power/2)
        self.assertAlmostEqual(layer_power.sum()+floor_power, entering)
        with_floor, same_floor_power = shortwave_heating(faces, entering, 1.)
        self.assertEqual(floor_power, same_floor_power)
        np.testing.assert_allclose(with_floor[1:], layer_power[1:])
        self.assertAlmostEqual(with_floor[0]-layer_power[0], floor_power)
        self.assertAlmostEqual(with_floor.sum(), entering)

    def test_layer_refinement_does_not_change_absorbed_power(self):
        coarse, floor = shortwave_heating(np.array([0., .2, .3]), 4000., .4)
        fine, fine_floor = shortwave_heating(np.array([0., .1, .2, .28, .3]), 4000., .4)
        self.assertAlmostEqual(floor, fine_floor)
        np.testing.assert_allclose([fine[:2].sum(), fine[2:].sum()], coarse)

    def test_invalid_optical_parameters(self):
        for change in ({'solar_irradiance_W_m2': -1}, {'solar_irradiance_W_m2': float('inf')},
                       {'solar_albedo': 1.1}, {'solar_floor_heat_fraction': -.1},
                       {'solar_model': 'unknown'}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, '[Ss]olar'):
                validate_input(parameters(**change), 10.)

    def test_coupled_transient_and_legacy_configuration(self):
        for model in ('uniform', 'stratified'):
            with self.subTest(model=model):
                c = parameters(pool_model=model, duration_h=.05, output_interval_s=30.,
                               solar_irradiance_W_m2=0.)
                dark = simulate(10., c)
                for name in ('solar_irradiance_W_m2', 'solar_albedo', 'solar_floor_heat_fraction'):
                    delattr(c, name)
                legacy = simulate(10., c)
                for name in ('time_s', 'H_m', 'T_c_C', 'T_layers_C', 'M_ev_kg', 'R_E_J'):
                    np.testing.assert_array_equal(legacy[name], dark[name])
                np.testing.assert_array_equal(dark['E_solar_J'], 0.)

                c.solar_irradiance_W_m2 = 800.
                c.solar_albedo = .06
                c.solar_floor_heat_fraction = 1.
                sun = simulate(10., c)
                self.assertEqual(sun['event'], 'DURATION_COMPLETED')
                self.assertGreater(sun['T_p_C'][-1], dark['T_p_C'][-1])
                np.testing.assert_allclose(sun['Q_solar_W'], 6016.)
                np.testing.assert_allclose(sun['E_solar_J'], 6016.*sun['time_s'], atol=1e-6)
                np.testing.assert_allclose(sun['Q_solar_layers_W'].sum(axis=0), sun['Q_solar_W'])
                np.testing.assert_allclose(sun['Q_solar_W']+sun['Q_solar_reflected_W'], 6400.)
                self.assertLess(np.max(np.abs(sun['R_E_J'])), 100.)
                self.assertLess(np.max(np.abs(sun['R_M_kg'])), 1e-7)

    def test_solar_is_exposed_in_csv_and_plots(self):
        result = simulate(10., parameters(duration_h=.025, output_interval_s=30.,
                                           solar_irradiance_W_m2=800.))
        with TemporaryDirectory() as folder:
            output = Path(folder)
            export(result, output)
            for filename, field in (('transient_L10m.csv', 'E_solar_MJ'),
                                    ('layers_L10m.csv', 'Q_solar_W')):
                with (output/filename).open(encoding='utf-8-sig', newline='') as f:
                    row = next(csv.DictReader(f, delimiter=';'))
                    self.assertIn(field, row)
            plots([result], output)
            self.assertGreater((output/'solar_absorbed.png').stat().st_size, 0)
            self.assertGreater((output/'surface_losses_L10m.png').stat().st_size, 0)
            for name in ('air_conditions', 'radiation_conditions', 'precipitation'):
                self.assertGreater((output/'ambient conditions'/f'{name}.png').stat().st_size, 0)

    def test_hourly_solar_integrates_across_an_unaligned_boundary(self):
        c = parameters(pool_model='stratified', duration_h=1.02, output_interval_s=117.,
                       solar_floor_heat_fraction=1.)
        result = simulate(10., c, solar_hourly_W_m2=(0., 800.))
        self.assertEqual(result['event'], 'DURATION_COMPLETED')
        sunlit = result['time_s'] >= 3600.
        np.testing.assert_allclose(result['Q_solar_incident_W'], 6400.*sunlit)
        np.testing.assert_allclose(result['E_solar_J'],
                                   6016.*np.maximum(result['time_s']-3600., 0.), atol=1e-6)
        self.assertLess(np.max(np.abs(result['R_E_J'])), 100.)

    def test_constant_absorptance_uses_incident_power_in_top_layer(self):
        c = parameters(duration_h=.025, output_interval_s=30., pool_model='stratified',
                       solar_irradiance_W_m2=800., solar_absorptance=.42)
        result = simulate(10., c)
        self.assertEqual(result['event'], 'DURATION_COMPLETED')
        np.testing.assert_allclose(result['Q_solar_layers_W'][:-1], 0.)
        np.testing.assert_allclose(result['Q_solar_layers_W'][-1], 6400.*.42)
        np.testing.assert_allclose(result['Q_solar_floor_W'], 6400.*(1.-.06-.42))
        np.testing.assert_allclose(result['E_solar_J'], 6400.*.42*result['time_s'])
        self.assertLess(np.max(np.abs(result['R_E_J'])), 100.)
        for change in ({'solar_absorptance': .95}, {'solar_floor_heat_fraction': .1}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'Solar|solar'):
                validate_input(SimpleNamespace(**(vars(c) | change)), 10.)

    def test_fixed_absorptance_deposition(self):
        length = 10.
        distributions = (
            ('volumetric', 1., -1), ('hybrid', .5, -1), ('bottom', 0., 0),
        )
        for pool_model in ('stratified', 'uniform'):
            for solar_model, volume_share, receiving_layer in distributions:
                with self.subTest(pool_model=pool_model, solar_model=solar_model):
                    c = parameters(pool_model=pool_model, N_u=2, duration_h=.025,
                                   output_interval_s=30., solar_model=solar_model,
                                   solar_absorptance=.60, solar_irradiance_W_m2=400.)
                    result = simulate(length, c)
                    self.assertEqual(result['event'], 'DURATION_COMPLETED')
                    volumes_m3 = c.b_m*c.l_m*np.diff(result['z_faces_m'], axis=0)
                    tube_index = c.N_b if pool_model == 'stratified' else 0
                    volumes_m3[tube_index] -= np.pi*c.D_o_m**2/4*length
                    expected_W = 1920.*volume_share*volumes_m3/volumes_m3.sum(axis=0)
                    expected_W[receiving_layer] += 1920.*(1.-volume_share)
                    np.testing.assert_allclose(result['Q_solar_layers_W'], expected_W)
                    np.testing.assert_allclose(result['E_solar_J'], 1920.*result['time_s'])
                    np.testing.assert_allclose(result['Q_solar_W']+result['Q_solar_reflected_W']
                                               +result['Q_solar_floor_W'], 3200.)
                    self.assertLess(np.max(np.abs(result['R_E_J'])), 100.)
                    self.assertLess(np.max(np.abs(result['R_M_kg'])), 1e-7)


if __name__ == '__main__':
    unittest.main()
