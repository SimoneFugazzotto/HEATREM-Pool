"""Confronto dei risultati salvati prima/dopo gli scambi atmosferici.

Nessuna nuova simulazione: verifico gli input e rileggo i transitori prodotti.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def confronta(radice, output):
    precedente = radice/'results'/'confronto'
    aggiornato = radice/'results'/'scambi_atmosferici'/'combinata_vento0ms'
    prima = json.loads((precedente/'input_semplice.json').read_text(encoding='utf-8-sig'))
    dopo = json.loads((aggiornato/'input.json').read_text(encoding='utf-8-sig'))
    differenze = {k: (v, dopo.get(k)) for k, v in prima.items() if dopo.get(k) != v}
    if differenze:
        raise ValueError(f'Input comuni diversi: {differenze}')
    assert prima['vento_a_03m_m_s'] == 0 and prima['durata_ore'] == 8
    output.mkdir(parents=True, exist_ok=True)
    righe, impronte = [], {}
    fig, assi = plt.subplots(2, 2, figsize=(12, 8))
    colori = ['#1764a3', '#d9750a', '#23934b']
    for L, colore in zip(prima['lunghezze_serpentina_m'], colori):
        vecchio = precedente/f'semplice_L{L:g}.npz'
        nuovo = aggiornato/'csv'/f'transitorio_L{L:g}m.csv'
        with np.load(vecchio, allow_pickle=False) as p:
            tp = p['tempo_s'].copy()
            T_prima = p['T_piscina_C'].copy()
            m_prima = p['evaporata_kg'].copy()
            assert str(p['evento']) == 'DURATA_COMPLETATA'
        with nuovo.open(encoding='utf-8-sig') as f:
            dati = list(csv.DictReader(f, delimiter=';'))
        colonne = {k: np.array([float(r[k]) for r in dati]) for k in
                   ['tempo_s', 'T_piscina_C', 'evaporata_kg', 'Q_convezione_kW',
                    'Q_irraggiamento_kW', 'E_convezione_MJ', 'E_irraggiamento_MJ']}
        assert all(r['stato_simulazione'] == 'DURATA_COMPLETATA' for r in dati)
        assert all(r['modello_convezione_mista'] == 'combinata' and
                   float(r['vento_a_03m_m_s']) == 0 for r in dati)
        np.testing.assert_allclose(tp, colonne['tempo_s'], rtol=0, atol=1e-8)
        assert tp[-1] == 28800
        T_dopo, m_dopo = colonne['T_piscina_C'], colonne['evaporata_kg']
        for asse, p, n in [(assi[0, 0], T_prima, T_dopo), (assi[0, 1], m_prima, m_dopo)]:
            asse.plot(tp/3600, p, '--', color=colore, linewidth=1.6, label=f'{L:g} m, prima')
            asse.plot(tp/3600, n, '-', color=colore, linewidth=1.9, label=f'{L:g} m, dopo')
        assi[1, 0].plot(tp/3600, m_prima-m_dopo, color=colore, label=f'L = {L:g} m')
        if L == 10:
            assi[1, 1].plot(tp/3600, colonne['Q_convezione_kW'], label='Convezione sensibile')
            assi[1, 1].plot(tp/3600, colonne['Q_irraggiamento_kW'], label='Irraggiamento')
            assi[1, 1].plot(tp/3600, colonne['Q_convezione_kW']+colonne['Q_irraggiamento_kW'],
                            color='#333333', label='Somma')
        riduzione = m_prima[-1]-m_dopo[-1]
        righe.append(dict(L_m=L, T_prima_C=float(T_prima[-1]), T_dopo_C=float(T_dopo[-1]),
                          evaporata_prima_kg=float(m_prima[-1]), evaporata_dopo_kg=float(m_dopo[-1]),
                          riduzione_kg=float(riduzione), riduzione_percento=float(100*riduzione/m_prima[-1]),
                          Qconv_finale_kW=float(colonne['Q_convezione_kW'][-1]),
                          Qrad_finale_kW=float(colonne['Q_irraggiamento_kW'][-1]),
                          Econv_MJ=float(colonne['E_convezione_MJ'][-1]),
                          Erad_MJ=float(colonne['E_irraggiamento_MJ'][-1])))
        for p in [vecchio, nuovo]:
            impronte[str(p.relative_to(radice))] = hashlib.sha256(p.read_bytes()).hexdigest()
    for asse, titolo, ylabel in [
        (assi[0, 0], 'Temperatura della piscina', 'Temperatura [°C]'),
        (assi[0, 1], 'Massa evaporata cumulata', 'Massa evaporata [kg]'),
        (assi[1, 0], 'Riduzione della massa evaporata: prima − dopo', 'Riduzione [kg]'),
        (assi[1, 1], 'Nuove perdite superficiali — serpentina da 10 m', 'Potenza uscente [kW]')]:
        asse.set(title=titolo, xlabel='Tempo [h]', ylabel=ylabel, xlim=(0, 8))
        asse.grid(alpha=0.22)
        asse.legend(fontsize=8, ncol=2 if asse in assi[0] else 1)
    fig.suptitle('HEATREM: prima e dopo convezione e irraggiamento\n'
                 '8 ore · 50 kW · acqua iniziale 20 °C · aria 20 °C · UR 50% · vento 0 m/s', fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(output/'prima_dopo.png', dpi=170)
    fig.savefig(output/'prima_dopo.pdf')
    plt.close(fig)
    with (output/'riepilogo.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(righe[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(righe)
    (output/'provenienza.json').write_text(json.dumps(dict(
        input_prima=prima, input_dopo=dopo, sha256_dati=impronte), indent=2), encoding='utf-8')
    testo = ['# Confronto prima e dopo gli scambi atmosferici', '',
             'Risultati salvati di simulazioni di 8 ore; nessuna nuova integrazione.',
             'Input comuni controllati: identici. Potenza 50 kW, vento 0 m/s, aria 20 C, UR 50%.',
             'Prima: sola evaporazione superficiale. Dopo: evaporazione Shah, convezione sensibile',
             'con Ackermann e irraggiamento (ambiente radiativo 20 C, emissivita 0.96).', '',
             '| L [m] | T prima [C] | T dopo [C] | Evaporata prima [kg] | Evaporata dopo [kg] | Riduzione [kg] | Riduzione [%] |',
             '|---|---|---|---|---|---|---|']
    for r in righe:
        testo.append(f'| {r["L_m"]:g} | {r["T_prima_C"]:.3f} | {r["T_dopo_C"]:.3f} | '
                     f'{r["evaporata_prima_kg"]:.3f} | {r["evaporata_dopo_kg"]:.3f} | '
                     f'{r["riduzione_kg"]:.3f} | {r["riduzione_percento"]:.3f} |')
    testo += ['', 'La potenza che alimentava riscaldamento ed evaporazione viene ora ripartita',
              'anche fra convezione sensibile e irraggiamento: la piscina resta piu fredda',
              'e la correlazione di Shah restituisce un flusso evaporante inferiore.',
              'La legge di Shah e invariata; cambia la temperatura calcolata dal bilancio.', '',
              'Le curve delle diverse lunghezze sono vicine perche la potenza immessa e imposta.',
              'Il risultato dipende dalle condizioni indicate; non e una riduzione universale.', '',
              'Grafico: prima_dopo.png / prima_dopo.pdf. Dati: riepilogo.csv.',
              'Input e impronte dei transitori: provenienza.json.',
              'Riproduzione dalla radice: `.venv/Scripts/python.exe verifica/prima_dopo.py`.']
    (output/'CONFRONTO.md').write_text('\n'.join(testo)+'\n', encoding='utf-8')
    print(json.dumps(righe, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--radice', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    confronta(args.radice, args.output or args.radice/'results'/'prima_dopo_scambi')
