"""Check shared cases, approved-data drawing, cache integrity and early stops."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
from _common import (load_deck,selected_figures,resolve_cases,case_identity,
                     case_folder,reusable,load_saved_case)
from run import run_case,FIELDS
import build
from figures._refinement import first_order_errors,observed_order,common_times


class VerificationMaterial(unittest.TestCase):
    def test_two_figures_share_exactly_one_baseline_case(self):
        deck=load_deck()
        time=deck['figures']['time_step_refinement']['runs']
        grid=deck['figures']['grid_refinement']['runs']
        self.assertEqual(time['dt30'],grid['medium'])
        cases=resolve_cases({name:deck['figures'][name] for name in ('time_step_refinement','grid_refinement')})
        self.assertEqual(len(cases),6)
        ids={case['id'] for case in cases.values()}
        self.assertEqual(len(ids),6)
        base=cases['verification_base']
        self.assertEqual(base['id'],case_identity(base['input'],base['length_m'],base['source']))
        altered=base['input']|{'L_m_m':base['input']['L_m_m']+1}
        self.assertNotEqual(base['id'],case_identity(altered,base['length_m'],base['source']))

    def test_all_approved_data_and_assets_match_hashes(self):
        for figure in load_deck()['figures'].values():
            if figure.get('approved_cases'):
                from _csv_results import load_approved_case
                for relative in figure['approved_cases'].values():
                    loaded=load_approved_case(HERE/'data'/relative)
                    self.assertIn('E_v_J',loaded)
                    self.assertIn('M_layers_kg',loaded)
            else:
                data=HERE/'data'/figure['approved_data']
                self.assertEqual(hashlib.sha256(data.read_bytes()).hexdigest(),figure['approved_data_sha256'])
            for asset in figure['approved_assets'].values():
                self.assertEqual(hashlib.sha256((HERE/'assets'/asset['path']).read_bytes()).hexdigest(),asset['sha256'])
        time=np.genfromtxt(HERE/'data/verification/time_step_runs.csv',delimiter=',',names=True)
        grid=np.genfromtxt(HERE/'data/verification/grid_runs.csv',delimiter=',',names=True)
        np.testing.assert_array_equal(time['time_s'],grid['time_s'])
        np.testing.assert_allclose(time['Ts_dt30_C'],grid['Ts_medium_C'],rtol=0,atol=1e-9)
        np.testing.assert_allclose(time['Mev_dt30_kg'],grid['Mev_medium_kg'],rtol=0,atol=1e-9)

    def test_default_build_never_resolves_or_runs_simulations(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(build,'resolve_cases',side_effect=AssertionError('simulation path used')),patch.object(build,'load_saved_case',side_effect=AssertionError('run data used')):
            build.main(['--output-root',temp])
            for name in ['time_step_refinement','grid_refinement','pool_temperatures','vertical_profiles','pool_temperatures_L8','pool_temperatures_L12','vertical_profiles_L8','vertical_profiles_L12','coil_temperatures','outer_wall_profile','water_evaporation','surface_losses','surface_losses_L8','surface_losses_L12','pool_level','onb_extent','surface_loss_correlations','wall_to_pool_heat_flux']:
                for ext in ['png','svg']:
                    self.assertTrue((Path(temp)/'figures/heatrem/approved'/f'{name}.{ext}').is_file())

    def test_early_physical_stop_is_not_reused(self):
        figures=selected_figures(load_deck(),'time_step_refinement')
        case=resolve_cases(figures,1/60,30)['verification_base']
        fake={key:np.zeros(3) for key in FIELDS if key!='T_bottom_C'}
        fake.update(time_s=np.array([0.,30.,60.]),T_layers_C=np.zeros((6,3)),event='SHAH_94_2_C',warnings=[])
        with tempfile.TemporaryDirectory() as temp,patch('solver.simulate',return_value=fake):
            with self.assertRaisesRegex(ValueError,'Early physical stop'):
                run_case(case,Path(temp))
            folder=case_folder(temp,case)
            self.assertFalse(reusable(folder,case))
            self.assertEqual(json.loads((folder/'metadata.json').read_text())['status'],'failed')
            with self.assertRaisesRegex(ValueError,'no compatible completed run'):
                load_saved_case(temp,case)
            with self.assertRaisesRegex(ValueError,'incomplete or altered run'):
                run_case(case,Path(temp))

    def test_cache_detects_result_tampering(self):
        figures=selected_figures(load_deck(),'time_step_refinement')
        case=resolve_cases(figures,1/60,30)['verification_base']
        with tempfile.TemporaryDirectory() as temp:
            folder=case_folder(temp,case);folder.mkdir(parents=True)
            csv=folder/'runs.csv';csv.write_text('time_s\n0\n')
            (folder/'metadata.json').write_text(json.dumps(dict(status='complete',case_id=case['id'],csv_sha256=hashlib.sha256(csv.read_bytes()).hexdigest())))
            self.assertTrue(reusable(folder,case))
            csv.write_text('time_s\n60\n')
            self.assertFalse(reusable(folder,case))

    def test_error_model_has_independent_order_diagnostic(self):
        steps=np.array([30.,15.,7.5]);coefficient=np.array([.2,-.1,0.])
        values=np.array([5.,7.,9.])+steps[:,None]*coefficient
        c,error,residual=first_order_errors(values,steps)
        np.testing.assert_allclose(c,coefficient,atol=1e-14)
        np.testing.assert_allclose(error,steps[:,None]*abs(coefficient),atol=1e-14)
        np.testing.assert_allclose(residual,0,atol=1e-14)
        np.testing.assert_allclose(observed_order(values)[:2],1)
        self.assertTrue(np.isnan(observed_order(values)[2]))
        self.assertTrue(np.isnan(observed_order(np.array([[3.],[1.],[2.]]))[0]))
        with self.assertRaisesRegex(ValueError,'identical saved times'):
            common_times({'a':{'time_s':np.array([0,60])},'b':{'time_s':np.array([0,120])}})



    def test_thermal_figures_share_stratified_case_for_each_length(self):
        deck=load_deck()
        for length,suffix in [(8,'_L8'),(10,''),(12,'_L12')]:
            pool=deck['figures']['pool_temperatures'+suffix]
            profile=deck['figures']['vertical_profiles'+suffix]
            self.assertEqual(pool['runs']['stratified'],profile['runs']['stratified'])
            cases=resolve_cases({'pool':pool,'profiles':profile})
            self.assertEqual(len(cases),2)
            self.assertEqual({case['length_m'] for case in cases.values()},{float(length)})
            self.assertEqual({case['input']['pool_model'] for case in cases.values()},{'stratified','uniform'})

    def test_profiles_require_verified_full_state_cache(self):
        cases=resolve_cases(selected_figures(load_deck(),'vertical_profiles'))
        case=next(iter(cases.values()))
        with tempfile.TemporaryDirectory() as temp:
            folder=case_folder(temp,case);folder.mkdir(parents=True)
            csv=folder/'runs.csv';csv.write_text('time_s\n0\n')
            metadata=dict(status='complete',case_id=case['id'],csv_sha256=hashlib.sha256(csv.read_bytes()).hexdigest())
            (folder/'metadata.json').write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError,'verified full-state'):
                load_saved_case(temp,case,full=True)
            full=folder/'full_results.npz'
            np.savez_compressed(full,time_s=np.array([0.]),T_layers_C=np.array([[20.]]),z_faces_m=np.array([[0.],[.3]]))
            metadata['full_sha256']=hashlib.sha256(full.read_bytes()).hexdigest()
            (folder/'metadata.json').write_text(json.dumps(metadata))
            self.assertEqual(load_saved_case(temp,case,full=True)['T_layers_C'].shape,(1,1))
            full.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'verified full-state'):
                load_saved_case(temp,case,full=True)


    def test_complete_csvs_recover_slide_energy_and_mass_claims(self):
        from _csv_results import load_approved_case
        strat=load_approved_case(HERE/'data/cases/thermal_stratified_L10')
        uniform=load_approved_case(HERE/'data/cases/thermal_uniform_L10')
        self.assertAlmostEqual((strat['E_v_J'][-1]-uniform['E_v_J'][-1])/1e6,30.899015878231765,places=8)
        mass=strat['M_layers_kg'][:,0]
        self.assertAlmostEqual(mass[4:].sum()/mass.sum(),.831326271703,places=10)
        self.assertEqual(strat['z_faces_m'].shape,(7,241))
        self.assertEqual(len(strat['final_coil_profile']),40)

if __name__=='__main__':unittest.main(verbosity=2)
