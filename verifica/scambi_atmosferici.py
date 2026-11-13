"""Verifiche fisiche e numeriche: python verifica/scambi_atmosferici.py.

Non modifica config.py. Salva input, CSV e rapporto per entrambe le scelte.
Le prove controllano l'implementazione, non sostituiscono misure sulla vasca.
"""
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

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
import config
from correlations import (vapore, evaporazione, proprieta_aria_umida, densita_aria_umida,
                          tabella_aria, scambi_atmosfera, combina_convezione, fattore_ackermann)
from solver import simula, controlla_input
from main import esporta

OUT = RADICE/'results'/'verifica_scambi_atmosferici'


def parametri(**modifiche):
    dati = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    # Questo confronto isola gli scambi atmosferici dal nuovo modello a strati.
    dati['modello_piscina'] = 'uniforme'
    return SimpleNamespace(**(dati | modifiche))


class Correlazioni(unittest.TestCase):
    """Valori limite, segni, riferimento precedente e soluzione del film."""

    @classmethod
    def setUpClass(cls):
        cls.c = parametri()
        cls.pa = cls.c.umidita_relativa*vapore(cls.c.aria_t_C)[1]
        cls.table = tabella_aria(cls.c, cls.pa)

    def test_massimo_e_combinazione(self):
        self.assertEqual(combina_convezione(7, 0, 'massimo'), 7)
        self.assertAlmostEqual(combina_convezione(7, 0, 'combinata'), 7)
        self.assertAlmostEqual(combina_convezione(7, 7, 'combinata')/7, 2**(1/3.5))
        for hn, hf in [(2, 8), (7, 7), (12, 1)]:
            hm = combina_convezione(hn, hf, 'massimo')
            hc = combina_convezione(hn, hf, 'combinata')
            self.assertLessEqual(hm, hc)
            self.assertLessEqual(hc/hm, 2**(1/3.5)+1e-14)

    def test_ackermann_da_equazione_differenziale(self):
        # Film stazionario: theta'' = phi*theta', theta(0)=1, theta(1)=0.
        # Risolvo due problemi iniziali e ricavo la pendenza che soddisfa il bordo.
        for phi in [0, 1e-8, 0.1, 1, 5]:
            def rhs(x, y):
                return [y[1], phi*y[1]]
            a = solve_ivp(rhs, (0, 1), [1, 0], rtol=1e-11, atol=1e-12)
            b = solve_ivp(rhs, (0, 1), [1, -1], rtol=1e-11, atol=1e-12)
            pendenza = a.y[0, -1]/(b.y[0, -1]-a.y[0, -1])
            self.assertAlmostEqual(fattore_ackermann(phi), -pendenza, places=9)
        self.assertEqual(fattore_ackermann(0), 1)
        self.assertEqual(fattore_ackermann(1000), 0)
        self.assertEqual(fattore_ackermann(math.inf), 0)

    def test_shah_conservato(self):
        # Carico la copia conservata del ramo GitHub senza toccarne il codice.
        path = RADICE/'archivio'/'semplice_prima_riordino'/'correlations.py'
        spec = importlib.util.spec_from_file_location('correlazioni_precedenti', path)
        old = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = old
        spec.loader.exec_module(old)
        for T in [7.1, 20, 60, 80, 94.2]:
            for u in [0, 1, 3, 8.5]:
                c = parametri(vento_a_03m_m_s=u, aria_t_C=5)
                pa = 0.5*vapore(5)[1]
                np.testing.assert_array_equal(evaporazione(T, c, 8, pa),
                                              old.evaporazione(T, c, 8, pa))

    def test_proprieta_miscele_e_densita(self):
        from iapws.humidAir import Air
        a = Air(T=300, P=0.101325)
        p = proprieta_aria_umida(26.85, 101325, 0)
        self.assertAlmostEqual(p['mu'], a.mu)
        self.assertAlmostEqual(p['k'], a.k)
        self.assertAlmostEqual(p['cp'], a.cp*1000)
        self.assertAlmostEqual(densita_aria_umida(26.85, 101325, 0), 101325/(287.05*300))
        self.assertLess(densita_aria_umida(26.85, 101325, 2000),
                        densita_aria_umida(26.85, 101325, 0))
        p = proprieta_aria_umida(50, 101325, 25000)
        self.assertTrue(all(math.isfinite(v) and v > 0 for v in p.values()))

    def test_segni_e_irraggiamento(self):
        c = parametri(aria_t_C=30, temperatura_radiativa_C=30)
        pa = 0.1*vapore(30)[1]
        table = tabella_aria(c, pa)
        for T, segno in [(20, -1), (30, 0), (80, 1)]:
            e = evaporazione(T, c, 8, pa)[0]
            a = scambi_atmosfera(T, c, 8, pa, e, table)
            self.assertEqual(np.sign(a['Q_convezione']), segno)
            self.assertEqual(np.sign(a['Q_irraggiamento']), segno)
        a = scambi_atmosfera(80, self.c, 8, self.pa, 0, self.table)
        self.assertAlmostEqual(a['Q_irraggiamento'], 3557.325702293903, places=6)
        self.assertEqual(a['fattore_ackermann'], 1)
        self.assertEqual(a['h_forzata'], 0)

    def test_lunghezze_e_transizione_vento(self):
        c = parametri(vento_a_03m_m_s=1)
        a = scambi_atmosfera(80, c, 8, self.pa, 0, self.table)
        c.lunghezza_superficie_vento_m = 2
        b = scambi_atmosfera(80, c, 8, self.pa, 0, self.table)
        self.assertAlmostEqual(b['h_forzata']/a['h_forzata'], math.sqrt(2))
        self.assertEqual(a['h_naturale'], b['h_naturale'])
        nu = float(np.interp(80, self.table['t'], self.table['mu'])) \
             /float(np.interp(80, self.table['t'], self.table['rho']))
        valori = []
        for re in [5e5*(1-1e-8), 5e5*(1+1e-8)]:
            c.vento_a_03m_m_s = re*nu/c.lunghezza_superficie_vento_m
            valori.append(scambi_atmosfera(80, c, 8, self.pa, 0, self.table)['h_forzata'])
        self.assertLess(abs(valori[1]/valori[0]-1), 0.002)

    def test_input_errati(self):
        for modifica in [dict(modello_convezione_mista='altro'), dict(emissivita_acqua=1.1),
                         dict(temperatura_radiativa_C=-274), dict(lunghezza_superficie_vento_m=0),
                         dict(vento_a_03m_m_s=float('nan'))]:
            with self.assertRaises(ValueError):
                controlla_input(parametri(**modifica), 8)


def controlla_bilanci(r, c):
    """Conservazione di massa, energia e quadratura indipendente delle potenze."""
    np.testing.assert_allclose(r['massa_piscina_kg']+r['evaporata_kg'],
                               r['massa_piscina_kg'][0], rtol=0, atol=1e-7)
    energia_riferimento = max(1e6, c.potenza_riscaldatore_kw*1000*r['tempo_s'][-1])
    assert np.max(abs(r['residuo_J'])) < 1e-5*energia_riferimento
    assert np.all(np.diff(r['evaporata_kg']) >= -1e-8)
    assert np.all((r['fattore_ackermann'] >= 0) & (r['fattore_ackermann'] <= 1))
    assert np.all(r['h_superficie_W_m2K'] <= r['h0_superficie_W_m2K']+1e-12)
    for energia, potenza in [('E_convezione_J', 'Q_convezione_W'),
                             ('E_irraggiamento_J', 'Q_irraggiamento_W'),
                             ('E_evaporazione_J', 'Q_evaporazione_W')]:
        integrale = trapezoid(r[potenza], r['tempo_s'])
        assert abs(integrale-r[energia][-1]) < max(10, abs(r[energia][-1])*0.002)


def confronto_criteri():
    """Rileggo i CSV verificati: confronto finale a pari lunghezza e vento."""
    L = config.lunghezze_serpentina_m[0]
    righe = ['', '## Confronto dei criteri a pari serpentina', '',
             f'L = {L:g} m. Differenze definite come combinata meno massimo.', '',
             '| Vento [m/s] | T combinata [C] | T massimo [C] | Evaporata combinata [kg] | Evaporata massimo [kg] | Delta massa [kg] |',
             '|---|---|---|---|---|---|']
    tag = f'L{L:g}m'.replace('.', 'p')
    for u in [0, 1, 3]:
        finali = []
        for modello in ['combinata', 'massimo']:
            cartella = (f'{modello}_vento{u}ms' if u != 3 else
                        ('vento3' if modello == 'combinata' else 'vento3_massimo'))
            with (OUT/cartella/'csv'/f'transitorio_{tag}.csv').open(encoding='utf-8-sig') as f:
                finali.append(list(csv.DictReader(f, delimiter=';'))[-1])
        a, b = finali
        ma, mb = float(a['evaporata_kg']), float(b['evaporata_kg'])
        righe.append(f'| {u} | {float(a["T_piscina_C"]):.6f} | {float(b["T_piscina_C"]):.6f} | '
                     f'{ma:.6f} | {mb:.6f} | {ma-mb:.6f} |')
    return righe


def transitori():
    OUT.mkdir(parents=True, exist_ok=True)
    righe, risultati = [], {}
    start = time.perf_counter()
    # Matrice completa: entrambe le opzioni, tutte le serpentine, calma e vento.
    for u in [0, 1]:
        for modello in ['combinata', 'massimo']:
            for L in config.lunghezze_serpentina_m:
                c = parametri(modello_convezione_mista=modello, vento_a_03m_m_s=u)
                print(f'Verifica {modello}, vento {u:g} m/s, L={L:g} m...', flush=True)
                r = simula(L, c)
                controlla_bilanci(r, c)
                assert r['evento'] == 'DURATA_COMPLETATA'
                cartella = OUT/f'{modello}_vento{u:g}ms'
                esporta(r, cartella/'csv')
                (cartella/'input.json').write_text(json.dumps(vars(c), indent=2), encoding='utf-8')
                risultati[u, modello, L] = r
                righe.append(dict(vento_m_s=u, modello=modello, L_m=L,
                                  T_finale_C=float(r['T_piscina_C'][-1]),
                                  evaporata_kg=float(r['evaporata_kg'][-1]),
                                  Qconv_finale_W=float(r['Q_convezione_W'][-1]),
                                  Qrad_finale_W=float(r['Q_irraggiamento_W'][-1]),
                                  residuo_massimo_J=float(np.max(abs(r['residuo_J'])))))
                print('  PASSATO:', righe[-1], flush=True)
    # In calma le due scelte coincidono: nessun contributo forzato.
    for L in config.lunghezze_serpentina_m:
        a, b = risultati[0, 'combinata', L], risultati[0, 'massimo', L]
        np.testing.assert_allclose(a['T_piscina_C'], b['T_piscina_C'], atol=0.002, rtol=0)
        np.testing.assert_allclose(a['evaporata_kg'], b['evaporata_kg'], atol=0.005, rtol=0)
    L = config.lunghezze_serpentina_m[0]
    # Convergenza temporale e proprieta: tolleranze piu strette, passo dimezzato.
    c = parametri(vento_a_03m_m_s=1, modello_convezione_mista='combinata', rtol=config.rtol/10,
                  max_passo_s=config.max_passo_s/2,
                  passo_tabella_proprieta_C=config.passo_tabella_proprieta_C/2,
                  atol_entalpia_Jkg=config.atol_entalpia_Jkg/10,
                  atol_parete_K=config.atol_parete_K/10)
    print('Verifica raffinamento temporale e tabelle...', flush=True)
    fine = simula(L, c)
    controlla_bilanci(fine, c)
    esporta(fine, OUT/'raffinamento'/'csv')
    base = risultati[1, 'combinata', L]
    delta_T = float(np.max(abs(fine['T_piscina_C']-base['T_piscina_C'])))
    delta_m = float(np.max(abs(fine['evaporata_kg']-base['evaporata_kg'])))
    assert delta_T < 0.02 and delta_m < 0.05
    # Vento piu forte: prova dei regimi e dei nuovi arresti in raffreddamento.
    print('Verifica vento 3 m/s e raffreddamento senza riscaldatore...', flush=True)
    for nome, c in [
        ('vento3', parametri(vento_a_03m_m_s=3, modello_convezione_mista='combinata')),
        ('vento3_massimo', parametri(vento_a_03m_m_s=3, modello_convezione_mista='massimo')),
        ('limite_inferiore', parametri(durata_ore=8, piscina_t0_C=7.2, aria_t_C=5,
                                     umidita_relativa=0.1, vento_a_03m_m_s=3,
                                     potenza_riscaldatore_kw=0, temperatura_iniziale_secondario_C=7.2,
                                     temperatura_radiativa_C=5)),
        ('condensa', parametri(piscina_t0_C=20, aria_t_C=30, umidita_relativa=0.5,
                              vento_a_03m_m_s=3, potenza_riscaldatore_kw=0,
                              temperatura_iniziale_secondario_C=20, temperatura_radiativa_C=-100))]:
        r = simula(L, c)
        controlla_bilanci(r, c)
        esporta(r, OUT/nome/'csv')
        (OUT/nome/'input.json').write_text(json.dumps(vars(c), indent=2), encoding='utf-8')
        if nome == 'limite_inferiore':
            assert r['evento'] == 'SHAH_7_1_C: LIMITE VALIDITA'
        elif nome == 'condensa':
            assert r['evento'] == 'CONDENSA_SUPERFICIALE: NON_MODELLATA'
        else:
            assert r['evento'] == 'DURATA_COMPLETATA'
        print('  PASSATO:', nome, r['evento'], flush=True)
    (OUT/'riepilogo.json').write_text(json.dumps(righe, indent=2), encoding='utf-8')
    testo = ['# Verifica degli scambi atmosferici', '',
             'Verifiche delle correlazioni e transitori IAPWS/LSODA: PASSATI.', '',
             '| Vento [m/s] | Scelta | L [m] | T finale [C] | Evaporata [kg] | Max residuo [J] |',
             '|---|---|---|---|---|---|']
    for r in righe:
        testo.append(f'| {r["vento_m_s"]:g} | {r["modello"]} | {r["L_m"]:g} | '
                     f'{r["T_finale_C"]:.6f} | {r["evaporata_kg"]:.6f} | {r["residuo_massimo_J"]:.6g} |')
    testo += ['', f'Raffinamento: max differenza T piscina {delta_T:.6g} C; massa evaporata {delta_m:.6g} kg.',
              'Soglie fissate prima della prova: 0.02 C e 0.05 kg.',
              'Bilancio energetico: residuo < 1e-5 dell\'energia di riferimento; massa < 1e-7 kg.',
              'Quadratura indipendente delle potenze: accordo entro 0.2% (minimo 10 J).',
              'Provati anche vento 3 m/s con entrambi i criteri e arresti a 7.1 C e inizio condensazione.', '',
              'Il raffinamento riguarda tempo e tabelle; non e una nuova verifica spaziale della serpentina.',
              'La verifica numerica non e validazione sperimentale del modello combinato.',
              f'Durata delle prove transitorie: {time.perf_counter()-start:.1f} s.', '',
              'Riproduzione: `.venv/Scripts/python.exe verifica/scambi_atmosferici.py`.']
    testo += confronto_criteri()
    (Path(__file__).parent/'SCAMBI_ATMOSFERICI_ESITO.md').write_text('\n'.join(testo)+'\n', encoding='utf-8')


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Correlazioni)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if '--solo-correlazioni' not in sys.argv:
        transitori()
