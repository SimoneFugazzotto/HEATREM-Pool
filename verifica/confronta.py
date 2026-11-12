"""Confronto storico del riordino, precedente agli scambi atmosferici.

Per la fisica corrente usare python verifica/scambi_atmosferici.py.

Esegue entrambe le versioni con i config attuali, senza modificare l'originale.
I processi separati evitano conflitti tra moduli con lo stesso nome.
Questo file serve solo alla verifica, non viene importato dal modello.
"""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys
import time
import numpy as np

NUOVO = Path(__file__).resolve().parents[1]
ORIGINALE = NUOVO/'archivio'/'versione_precedente'
if not (ORIGINALE/'solver.py').is_file():
    raise FileNotFoundError('Versione precedente assente da archivio/versione_precedente')
OUT = NUOVO/'results'/'confronto'

# Tolleranze di equivalenza della riscrittura, non incertezze sperimentali.
TOLLERANZE = {
    'T_piscina_C': 0.01, 'T_circuito_C': 0.05,
    'T_parete_interna_C': 0.05, 'T_parete_esterna_C': 0.05,
    'evaporata_kg': 0.05, 'massa_piscina_kg': 0.05, 'livello_m': 0.00002,
    'Q_piscina_W': 100.0, 'Q_fluido_W': 100.0,
    'E_parete_J': 500.0, 'E_evaporazione_J': 20000.0,
}


def impronta_originale():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(ORIGINALE.glob('*.py'))}


def esegui(versione, L):
    sys.path.insert(0, str(ORIGINALE if versione == 'originale' else NUOVO))
    import config
    if versione == 'originale':
        from dataclasses import asdict
        from properties import IAPWSWater
        from solver import LoopSimulator
        c = config.CFG
        # La versione semplice conserva questo preciso percorso fisico.
        assert c.usa_evaporazione_shah and c.usa_boiling_esterno
        assert not c.usa_convezione_aria and not c.usa_irraggiamento
        assert c.modello_onb == 'bergles_rohsenow'
        assert c.temperatura_iniziale_parete_C is None
        assert c.stop_bifase_interno and c.stop_limite_shah and c.stop_superamento_bordo
        parametri = asdict(c)
        r = LoopSimulator(c, L, IAPWSWater()).run()
        dati = dict(tempo_s=r.t_s, T_piscina_C=r.pool_T, T_circuito_C=r.t_pipe,
                    T_parete_interna_C=r.coil_Tw_i_C, T_parete_esterna_C=r.coil_Tw_o_C,
                    evaporata_kg=r.evap_mass, massa_piscina_kg=r.pool_M,
                    livello_m=r.pool_level_m, Q_piscina_W=r.q_pool_W,
                    Q_fluido_W=r.q_fluid_to_wall_W, Q_accumulo_W=r.wall_accumulation_rate_W,
                    E_parete_J=r.wall_stored_energy_J, E_evaporazione_J=r.cumulative_evap_energy_J,
                    residuo_J=r.energy_residual_J, lunghezza_ONB_m=r.onb_length_m,
                    regime=r.coil_regime, q_lineare_W_m=r.coil_q_W_m,
                    extra_W_m=r.coil_boiling_extra_W_m, evento=r.event_name,
                    L=L, ingresso_C=r.t_pipe[r.geometry_info['indice_ingresso_coil']],
                    uscita_C=r.t_pipe[r.geometry_info['indice_uscita_coil']])
    else:
        from solver import simula
        from main import esporta
        parametri = {k: v for k, v in vars(config).items() if not k.startswith('_')}
        dati = simula(L)
        esporta(dati)
        dati.pop('avvisi')
    np.savez_compressed(OUT/f'{versione}_L{L:g}.npz', **dati)
    (OUT/f'input_{versione}.json').write_text(json.dumps(parametri, indent=2), encoding='utf-8')
    print(f'{versione} L={L:g}: {dati["evento"]}; '
          f'Tpool={dati["T_piscina_C"][-1]:.9f} C; '
          f'max residuo={np.max(abs(dati["residuo_J"])):.6f} J', flush=True)


def confronta():
    sys.path.insert(0, str(NUOVO))
    import config
    from main import grafici
    OUT.mkdir(parents=True, exist_ok=True)
    prima = impronta_originale()
    (OUT/'impronta_originale_prima.json').write_text(json.dumps(prima, indent=2), encoding='utf-8')
    start = time.perf_counter()
    for L in config.lunghezze_serpentina_m:
        jobs = []
        for versione in ('originale', 'semplice'):
            log = (OUT/f'{versione}_L{L:g}.log').open('w', encoding='utf-8')
            p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), versione, str(L)],
                                 stdout=log, stderr=subprocess.STDOUT)
            jobs.append((p, log, versione))
        print(f'Avviato confronto L={L:g} m, durata {config.durata_ore:g} h', flush=True)
        for p, log, versione in jobs:
            code = p.wait()
            log.close()
            if code:
                raise RuntimeError(f'{versione} L={L:g} fallito: vedere results/confronto/*.log')
            print((OUT/f'{versione}_L{L:g}.log').read_text(encoding='utf-8'), end='', flush=True)
    input_old = json.loads((OUT/'input_originale.json').read_text(encoding='utf-8'))
    input_new = json.loads((OUT/'input_semplice.json').read_text(encoding='utf-8'))
    assert all(input_old[k] == v for k, v in input_new.items()), 'Input fisici/numerici diversi'
    dopo = impronta_originale()
    assert prima == dopo, 'Il sorgente originale e cambiato durante il confronto'
    righe, riepilogo, runs, successo = [], [], [], True
    for L in config.lunghezze_serpentina_m:
        with np.load(OUT/f'originale_L{L:g}.npz') as f:
            a = dict(f)
        with np.load(OUT/f'semplice_L{L:g}.npz') as f:
            b = dict(f)
        runs.append(b)
        stessi_tempi = np.array_equal(a['tempo_s'], b['tempo_s'])
        stesso_evento = str(a['evento']) == str(b['evento'])
        successo &= stessi_tempi and stesso_evento
        if not stessi_tempi:
            raise AssertionError('Tempi diversi: confronto punto per punto non applicabile')
        for key, tol in TOLLERANZE.items():
            err = float(np.max(abs(a[key]-b[key])))
            ok = err <= tol
            successo &= ok
            righe.append(dict(L_m=L, grandezza=key, max_differenza_assoluta=err,
                              tolleranza=tol, esito='OK' if ok else 'DA_ESAMINARE'))
        energia_in = config.potenza_riscaldatore_kw*1000*b['tempo_s'][-1]
        residui = [float(np.max(abs(r['residuo_J']))) for r in (a, b)]
        limite_residuo = max(1.0, energia_in*1e-5)
        successo &= max(residui) <= limite_residuo
        riepilogo.append(dict(L=L, T_old=float(a['T_piscina_C'][-1]),
                              T_new=float(b['T_piscina_C'][-1]),
                              Q_old=float(a['Q_piscina_W'][-1]), Q_new=float(b['Q_piscina_W'][-1]),
                              evap_old=float(a['evaporata_kg'][-1]), evap_new=float(b['evaporata_kg'][-1]),
                              R_old=residui[0], R_new=residui[1],
                              differenza_ONB_m=float(np.max(abs(a['lunghezza_ONB_m']-b['lunghezza_ONB_m']))),
                              celle_regime_diverso=int(np.count_nonzero(a['regime'] != b['regime'])),
                              evento=str(b['evento']), fine_h=float(b['tempo_s'][-1]/3600)))
    with (OUT/'differenze.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(righe[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(righe)
    grafici(runs)
    # Grafico sovrapposto, con la differenza in un pannello dedicato.
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for L in config.lunghezze_serpentina_m:
        with np.load(OUT/f'originale_L{L:g}.npz') as a, np.load(OUT/f'semplice_L{L:g}.npz') as b:
            line, = axes[0].plot(a['tempo_s']/3600, a['T_piscina_C'], label=f'Originale {L:g} m')
            axes[0].plot(b['tempo_s']/3600, b['T_piscina_C'], '--', color=line.get_color(), label=f'Semplice {L:g} m')
            axes[1].plot(b['tempo_s']/3600, b['T_piscina_C']-a['T_piscina_C'], label=f'{L:g} m')
    axes[0].set(ylabel='Temperatura piscina [°C]')
    axes[1].set(xlabel='Tempo [h]', ylabel='Semplice - originale [°C]')
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(NUOVO/'results'/'immagini'/'confronto_originale.png', dpi=160)
    plt.close(fig)
    report = ['# Confronto HEATREM originale / semplice', '',
              f'Esito: **{"PASSATO" if successo else "DA ESAMINARE"}**.', '',
              'Eseguite entrambe le versioni con acqua IAPWS reale, con gli stessi input',
              'dei config attuali, in processi Python separati. Nessun dato storico riutilizzato.',
              'Confrontati tutti i campioni ogni 120 s, incluso il punto finale, e tutte le celle.',
              'I parametri comuni sono stati confrontati automaticamente; le impronte SHA-256',
              'dei sorgenti originali prima/dopo coincidono. Nessun sorgente originale modificato.', '',
              f'Python {sys.version.split()[0]}; NumPy {np.__version__}.',
              f'Tempo totale corse, confronto e grafici: {time.perf_counter()-start:.1f} s.', '',
              '| L [m] | Fine [h] | T originale [°C] | T semplice [°C] | Q originale [W] | Q semplice [W] |',
              '|---|---|---|---|---|---|']
    for r in riepilogo:
        report.append(f'| {r["L"]:g} | {r["fine_h"]:g} | {r["T_old"]:.9f} | {r["T_new"]:.9f} | {r["Q_old"]:.6f} | {r["Q_new"]:.6f} |')
    report += ['', '| L [m] | Evap. originale [kg] | Evap. semplice [kg] | Max residuo orig. [J] | Max residuo semplice [J] |',
               '|---|---|---|---|---|']
    for r in riepilogo:
        report.append(f'| {r["L"]:g} | {r["evap_old"]:.9f} | {r["evap_new"]:.9f} | {r["R_old"]:.6f} | {r["R_new"]:.6f} |')
    report += ['', '## Differenze massime su tutto il transitorio', '',
               '| L [m] | Grandezza | Max differenza assoluta | Tolleranza | Esito |',
               '|---|---|---|---|---|']
    for r in righe:
        report.append(f'| {r["L_m"]:g} | {r["grandezza"]} | {r["max_differenza_assoluta"]:.6g} | {r["tolleranza"]:g} | {r["esito"]} |')
    report += ['', 'Le tolleranze sono fissate nel programma di confronto. Il residuo energetico',
               'massimo deve inoltre restare sotto 1e-5 dell\'energia entrante (minimo 1 J).',
               'La rimozione dell\'accumulatore nullo verso aria e la diversa organizzazione delle',
               'operazioni possono cambiare il percorso adattivo di LSODA. Non si richiede identita bit a bit.', '',
               '## ONB e limiti del confronto', '',
               'Il regime ONB ha una soglia discontinua: si riporta la differenza tra le maschere,',
               'senza usarla come criterio di convergenza fisica dell\'innesco. Nessuna legge e stata raccordata.', '']
    for r in riepilogo:
        report.append(f'- L={r["L"]:g} m: {r["evento"]}; differenza massima lunghezza ONB {r["differenza_ONB_m"]:.6g} m; {r["celle_regime_diverso"]} coppie cella/tempo con regime diverso.')
    report += ['', 'La verifica dimostra equivalenza numerica sui casi provati; non valida il modello',
               'sull\'impianto reale e non ripete l\'intera campagna di convergenza di celle/tolleranze.', '',
               'Dati completi: `../results/confronto/`; CSV operativi: `../results/csv/`;',
               'grafici: `../results/immagini/`. Gli input esatti e le impronte originali sono salvati',
               'insieme ai risultati di confronto.', '',
               'Riproduzione: `python verifica/confronta.py`, originale in archivio/versione_precedente.', '']
    (Path(__file__).parent/'CONFRONTO.md').write_text('\n'.join(report), encoding='utf-8')
    (OUT/'riepilogo.json').write_text(json.dumps(riepilogo, indent=2), encoding='utf-8')
    print('Confronto:', 'PASSATO' if successo else 'DA ESAMINARE', flush=True)
    if not successo:
        raise SystemExit(1)


if __name__ == '__main__':
    raise SystemExit('Confronto storico di equivalenza: le equazioni sono ora cambiate. '
                     'Eseguire verifica/scambi_atmosferici.py; rapporto precedente in CONFRONTO.md.')
