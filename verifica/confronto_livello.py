"""Confronto del livello nei transitori verificati prima/dopo, senza nuove simulazioni."""
from pathlib import Path
import argparse
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def confronta(radice, output):
    prima = radice/'results'/'confronto'
    dopo = radice/'results'/'scambi_atmosferici'/'combinata_vento0ms'
    cp = json.loads((prima/'input_semplice.json').read_text(encoding='utf-8-sig'))
    cn = json.loads((dopo/'input.json').read_text(encoding='utf-8-sig'))
    assert all(cn.get(k) == v for k, v in cp.items()), 'Input comuni diversi'
    assert cp['vento_a_03m_m_s'] == 0 and cp['durata_ore'] == 8
    output.mkdir(parents=True, exist_ok=True)
    fig, assi = plt.subplots(1, 2, figsize=(12, 4.8))
    righe = []
    for L, colore in zip(cp['lunghezze_serpentina_m'], ['#1764a3', '#d9750a', '#23934b']):
        with np.load(prima/f'semplice_L{L:g}.npz', allow_pickle=False) as r:
            t = r['tempo_s'].copy()
            livello_prima = r['livello_m'].copy()
        with (dopo/'csv'/f'transitorio_L{L:g}m.csv').open(encoding='utf-8-sig') as f:
            dati = list(csv.DictReader(f, delimiter=';'))
        np.testing.assert_allclose(t, [float(r['tempo_s']) for r in dati], atol=1e-8, rtol=0)
        livello_dopo = np.array([float(r['livello_cm'])/100 for r in dati])
        np.testing.assert_allclose([livello_prima[0], livello_dopo[0]], [0.30, 0.30], atol=1e-12)
        assi[0].plot(t/3600, livello_prima*100, '--', color=colore, label=f'{L:g} m, prima')
        assi[0].plot(t/3600, livello_dopo*100, '-', color=colore, label=f'{L:g} m, dopo')
        assi[1].plot(t/3600, (livello_dopo-livello_prima)*1000, color=colore, label=f'L = {L:g} m')
        righe.append(dict(L_m=L, livello_iniziale_cm=30,
                          livello_finale_prima_cm=float(livello_prima[-1]*100),
                          livello_finale_dopo_cm=float(livello_dopo[-1]*100),
                          differenza_dopo_meno_prima_mm=float((livello_dopo[-1]-livello_prima[-1])*1000)))
    assi[0].set(title='Livello della piscina: prima e dopo', ylabel='Livello dal fondo [cm]')
    assi[1].set(title='Acqua più alta nel modello aggiornato', ylabel='Livello dopo − livello prima [mm]')
    for ax in assi:
        ax.set(xlabel='Tempo [h]', xlim=(0, 8))
        ax.grid(alpha=0.22)
        ax.legend(fontsize=8)
    fig.suptitle('HEATREM · livello iniziale 30 cm · 50 kW · vento 0 m/s')
    fig.tight_layout()
    fig.savefig(output/'livello_prima_dopo.png', dpi=170)
    fig.savefig(output/'livello_prima_dopo.pdf')
    plt.close(fig)
    with (output/'livello_riepilogo.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(righe[0]), delimiter=';')
        writer.writeheader()
        writer.writerows(righe)
    print(json.dumps(righe, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--radice', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    confronta(args.radice, args.output or args.radice/'results'/'prima_dopo_scambi')
