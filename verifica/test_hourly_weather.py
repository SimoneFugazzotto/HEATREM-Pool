"""Verify weather loading and pressure changes at stratified step boundaries."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np

import config
from correlations import liquid_water
from solver import AMBIENT_FIELDS, simulate
from weather import CSV_COLUMNS, read_hourly_weather


def parameters(**changes):
    baseline = {name: value for name, value in vars(config).items() if not name.startswith('_')}
    baseline.update(duration_h=1.02, output_interval_s=120., dt_max_s=120., dt_strat_max_s=120.,
                    N_m=2, N_s=4, N_r=2, N_b=2, correlation_validity='warn')
    return SimpleNamespace(**(baseline | changes))


class HourlyWeatherTests(unittest.TestCase):
    def test_constant_hourly_profile_reproduces_scalar_run(self):
        c = parameters(solar_irradiance_W_m2=125.)
        fixed = simulate(10., c)
        hourly = simulate(10., c, solar_hourly_W_m2=(125., 125.),
                          ambient_hourly={name: (getattr(c, name),)*2 for name in AMBIENT_FIELDS})
        self.assertEqual(fixed['event'], 'DURATION_COMPLETED')
        self.assertEqual(hourly['event'], fixed['event'])
        for field in ('time_s', 'T_layers_C', 'H_m', 'M_ev_kg', 'E_solar_J', 'p_ext_Pa', 'R_E_J'):
            np.testing.assert_array_equal(hourly[field], fixed[field])

    def test_pressure_changes_coil_and_preserves_mass_and_energy(self):
        c = parameters()
        result = simulate(10., c, ambient_hourly={'p_a_Pa': (101325., 98300.)})
        self.assertEqual(result['event'], 'DURATION_COMPLETED')
        second = result['time_s'] >= 3600.
        np.testing.assert_array_equal(result['weather']['p_a_Pa'], np.where(second, 98300., 101325.))
        idx = np.flatnonzero(second)[0]
        self.assertGreater(result['T_ONB_C'][idx-1]-result['T_ONB_C'][idx], .5)
        self.assertTrue(np.all(result['p_ext_Pa'] > result['weather']['p_a_Pa']))
        self.assertLess(float(np.max(abs(result['R_E_J']))), 1.)
        self.assertLess(float(np.max(abs(result['R_M_kg']))), 1e-7)

    def test_pressure_drop_can_trigger_saturation_at_the_boundary(self):
        c = parameters(T_c0_C=80., T_p0_C=80., Q_H_kW=0.)
        result = simulate(10., c, ambient_hourly={'p_a_Pa': (101325., 20000.)})
        self.assertTrue(result['event'].startswith('POOL_APPROACHING_SATURATED_BOILING'))
        self.assertEqual(result['time_s'][-1], 3600.)
        self.assertEqual(result['weather']['p_a_Pa'][-1], 101325.)

    def test_humidity_step_checks_condensation_at_the_boundary(self):
        c = parameters(T_c0_C=20., Q_H_kW=0., output_interval_s=137.)
        result = simulate(10., c, ambient_hourly={'T_a_C': (20., 35.),
                                                  'relative_humidity': (.50, 1.)})
        self.assertTrue(result['event'].startswith('SURFACE_CONDENSATION'))
        self.assertEqual(result['time_s'][-1], 3600.)

    def test_csv_loads_consecutive_hours_across_the_repeated_civil_hour(self):
        stamps = ('2026-10-25T02:00:00+02:00', '2026-10-25T02:00:00+01:00',
                  '2026-10-25T03:00:00+01:00')
        with TemporaryDirectory() as folder:
            path = Path(folder)/'weather.csv'
            values = dict.fromkeys(CSV_COLUMNS.values(), 1.)
            values['p_a_Pa'] = 98500.
            with path.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=['civil_start', *values])
                writer.writeheader()
                for stamp in stamps:
                    writer.writerow(dict(civil_start=stamp, **values))
            weather = read_hourly_weather(path, stamps[0], 1.05)
            self.assertEqual([hour['civil_start'] for hour in weather], list(stamps[:2]))
            self.assertEqual(weather[1]['p_a_Pa'], 98500.)
            self.assertEqual(weather[1]['T_r_C'], 1.)
            with self.assertRaisesRegex(ValueError, 'expected 2 weather rows, found 1'):
                read_hourly_weather(path, stamps[2], 2.)
            with self.assertRaisesRegex(ValueError, 'missing weather columns: rain_mm_h'):
                read_hourly_weather(path, stamps[0], 1., include_rain=True)

            with path.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=['civil_start', *values, 'rain_mm_h'])
                writer.writeheader()
                writer.writerow(dict(civil_start=stamps[0], **values, rain_mm_h=2.6))
            self.assertEqual(read_hourly_weather(path, stamps[0], 1.)[0]['rain_mm_h'], 2.6)

    def test_constant_rain_adds_liquid_mass_and_enthalpy(self):
        for model in ('stratified', 'uniform'):
            with self.subTest(model=model):
                c = parameters(pool_model=model, duration_h=.05, rain_enabled=True,
                               rain_mm_h=2., rain_temperature_C=10.)
                result = simulate(10., c)
                self.assertEqual(result['event'], 'DURATION_COMPLETED')
                mass = c.b_m*c.l_m*c.rain_mm_h*result['time_s']/3600.
                np.testing.assert_allclose(result['M_rain_kg'], mass, atol=1e-8)
                enthalpy = liquid_water(c.rain_temperature_C, c.p_a_Pa).h
                np.testing.assert_allclose(result['E_rain_J'], enthalpy*mass, atol=1e-6)
                self.assertLess(float(np.max(abs(result['R_M_kg']))), 1e-7)
                self.assertLess(float(np.max(abs(result['R_E_J']))), 1.)

    def test_rain_toggle_preserves_forcing_and_integrates_wet_hour(self):
        disabled = parameters(output_interval_s=137., rain_enabled=False)
        enabled = parameters(output_interval_s=137., rain_enabled=True)
        rate = (0., 2.)
        solar = (0., 200.)
        dry = simulate(10., disabled, rain_hourly_mm_h=rate, solar_hourly_W_m2=solar)
        dry_reference = simulate(10., disabled, solar_hourly_W_m2=solar)
        np.testing.assert_array_equal(dry['M_p_kg'], dry_reference['M_p_kg'])
        np.testing.assert_array_equal(dry['M_rain_kg'], 0.)
        wet = simulate(10., enabled, rain_hourly_mm_h=rate, solar_hourly_W_m2=solar)
        self.assertEqual(wet['event'], 'DURATION_COMPLETED')
        expected = 16.*np.maximum(wet['time_s']-3600., 0.)/3600.
        np.testing.assert_allclose(wet['M_rain_kg'], expected, atol=1e-9)
        np.testing.assert_allclose(wet['E_solar_J'], dry['E_solar_J'])
        self.assertLess(float(np.max(abs(wet['R_E_J']))), 1.)
        self.assertLess(float(np.max(abs(wet['R_M_kg']))), 1e-7)


if __name__ == '__main__':
    unittest.main()
