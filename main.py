"""Esegui questo file: legge config.py e salva CSV e immagini separatamente."""
from pathlib import Path
import csv
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import config
from solver import simula

# Separo le alternative e il vento per non sovrascrivere il confronto precedente.
CASO = f'{config.modello_convezione_mista}_vento{config.vento_a_03m_m_s:g}ms'.replace('.', 'p')
RISULTATI = Path(__file__).resolve().parent/'results'/'scambi_atmosferici'/CASO


def scrivi_csv(path, colonne):
    """Colonne ordinate: nome -> vettore di valori, separatore per Excel italiano."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f, delimiter=';')
        writer.writerow(colonne)
        writer.writerows(zip(*colonne.values()))


def esporta(r, cartella=RISULTATI/'csv'):
    """Salva il transitorio e il profilo finale della serpentina."""
    # r contiene il risultato di una singola lunghezza, restituito da simula.
    tag = f'L{r["L"]:g}m'.replace('.', 'p')
    # Converto solo le unita delle colonne: i calcoli restano nelle unita SI.
    scrivi_csv(cartella/f'transitorio_{tag}.csv', {
        'tempo_s': r['tempo_s'], 'tempo_h': r['tempo_s']/3600,
        'T_piscina_C': r['T_piscina_C'], 'livello_cm': r['livello_m']*100,
        'massa_piscina_kg': r['massa_piscina_kg'], 'evaporata_kg': r['evaporata_kg'],
        'T_ingresso_C': r['ingresso_C'], 'T_uscita_C': r['uscita_C'],
        'Q_piscina_kW': r['Q_piscina_W']/1000, 'Q_fluido_kW': r['Q_fluido_W']/1000,
        'accumulo_parete_kW': r['Q_accumulo_W']/1000,
        'E_parete_MJ': r['E_parete_J']/1e6, 'E_evaporazione_MJ': r['E_evaporazione_J']/1e6,
        'portata_evaporata_kg_h': r['portata_evaporata_kg_s']*3600,
        'Q_vapore_uscente_kW': r['Q_evaporazione_W']/1000,
        'Q_convezione_kW': r['Q_convezione_W']/1000,
        'Q_irraggiamento_kW': r['Q_irraggiamento_W']/1000,
        'E_convezione_MJ': r['E_convezione_J']/1e6,
        'E_irraggiamento_MJ': r['E_irraggiamento_J']/1e6,
        'h_naturale_W_m2K': r['h_naturale_W_m2K'],
        'h_forzata_W_m2K': r['h_forzata_W_m2K'],
        'h0_superficie_W_m2K': r['h0_superficie_W_m2K'],
        'h_superficie_W_m2K': r['h_superficie_W_m2K'],
        'phi_ackermann': r['phi_ackermann'], 'fattore_ackermann': r['fattore_ackermann'],
        'Ra_superficie': r['Ra_superficie'], 'Re_superficie': r['Re_superficie'],
        'modello_convezione_mista': [r['modello_convezione_mista']]*len(r['tempo_s']),
        'vento_a_03m_m_s': [r['vento_a_03m_m_s']]*len(r['tempo_s']),
        'T_parete_interna_max_C': r['T_parete_interna_C'].max(axis=0),
        'T_parete_esterna_max_C': r['T_parete_esterna_C'].max(axis=0),
        'lunghezza_ONB_m': r['lunghezza_ONB_m'], 'T_ONB_C': r['T_ONB_C'],
        'potenza_extra_boiling_kW': r['extra_W_m'].sum(axis=0)*(r['L']/len(r['x_m']))/1000,
        'rapporto_CHF_proxy': r['rapporto_CHF'], 'residuo_energia_J': r['residuo_J'],
        'stato_simulazione': [r['evento']]*len(r['tempo_s'])})
    scrivi_csv(cartella/f'profilo_finale_{tag}.csv', {
        'x_m': r['x_m'], 'T_fluido_C': r['T_serpentina_C'][:, -1],
        'T_parete_interna_C': r['T_parete_interna_C'][:, -1],
        'T_parete_esterna_C': r['T_parete_esterna_C'][:, -1],
        'q_lineare_W_m': r['q_lineare_W_m'][:, -1],
        'regime_0_convezione_1_subcool': r['regime'][:, -1].astype(int),
        'extra_boiling_W_m': r['extra_W_m'][:, -1]})


def grafici(runs, cartella=RISULTATI/'immagini'):
    """Confronta le lunghezze e mostra le temperature lungo ciascun tubo."""
    cartella.mkdir(parents=True, exist_ok=True)
    # Un grafico per grandezza, con le diverse lunghezze sovrapposte.
    for chiave, scala, etichetta, nome in [
        ('T_piscina_C', 1, 'Temperatura piscina [°C]', 'temperatura_piscina'),
        ('Q_piscina_W', 0.001, 'Potenza ceduta alla piscina [kW]', 'potenza_piscina'),
        ('Q_accumulo_W', 0.001, 'Accumulo termico parete [kW]', 'accumulo_parete'),
        ('Q_convezione_W', 0.001, 'Potenza convettiva uscente [kW]', 'convezione_superficie'),
        ('Q_irraggiamento_W', 0.001, 'Potenza radiativa uscente [kW]', 'irraggiamento_superficie'),
        ('evaporata_kg', 1, 'Massa evaporata [kg]', 'massa_evaporata'),
        ('livello_m', 100, 'Livello piscina [cm]', 'livello_piscina'),
        ('lunghezza_ONB_m', 1, 'Lunghezza in boiling sottoraffreddato [m]', 'lunghezza_ONB'),
        ('residuo_J', 1, 'Residuo bilancio energetico [J]', 'bilancio_energia')]:
        fig, ax = plt.subplots(figsize=(9, 5))
        for r in runs:
            ax.plot(r['tempo_s']/3600, r[chiave]*scala, label=f'L = {r["L"]:g} m')
            if r['evento'] != 'DURATA_COMPLETATA':
                # La X distingue un arresto fisico dalla fine della durata richiesta.
                ax.plot(r['tempo_s'][-1]/3600, r[chiave][-1]*scala, 'x', ms=9)
        ax.set(xlabel='Tempo [h]', ylabel=etichetta)
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()
        fig.savefig(cartella/f'{nome}.png', dpi=160)
        plt.close(fig)
    for r in runs:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        for chiave, label in [('ingresso_C', 'Ingresso serpentina'),
                              ('uscita_C', 'Uscita serpentina'), ('T_piscina_C', 'Piscina')]:
            axes[0].plot(r['tempo_s']/3600, r[chiave], label=label)
        for chiave, label in [('T_serpentina_C', 'Fluido'),
                              ('T_parete_interna_C', 'Parete interna'),
                              ('T_parete_esterna_C', 'Parete esterna')]:
            axes[1].plot(r['x_m'], r[chiave][:, -1], label=label)
        axes[0].set(xlabel='Tempo [h]', ylabel='Temperatura [°C]')
        axes[1].set(xlabel='Ascissa serpentina [m]', ylabel='Temperatura finale [°C]')
        for ax in axes:
            ax.grid(alpha=0.25)
            ax.legend()
        fig.suptitle(f'L = {r["L"]:g} m — {r["evento"]}')
        fig.tight_layout()
        fig.savefig(cartella/f'serpentina_L{r["L"]:g}m.png', dpi=160)
        plt.close(fig)


def main():
    """Legge i casi, esegue le simulazioni e salva CSV e figure."""
    runs = []
    RISULTATI.mkdir(parents=True, exist_ok=True)
    parametri = {k: v for k, v in vars(config).items() if not k.startswith('_')}
    (RISULTATI/'input.json').write_text(json.dumps(parametri, indent=2), encoding='utf-8')
    print(f'Convezione: {config.modello_convezione_mista}; vento: {config.vento_a_03m_m_s:g} m/s')
    # Eseguo una simulazione indipendente per ogni lunghezza in config.py.
    for L in config.lunghezze_serpentina_m:
        print(f'L = {L:g} m: simulazione {config.durata_ore:g} ore...', flush=True)
        r = simula(L)
        # Esporto subito il caso; lo conservo anche per i grafici di confronto.
        esporta(r)
        runs.append(r)
        print(f'  {r["evento"]} a {r["tempo_s"][-1]/3600:.3f} h; '
              f'piscina {r["T_piscina_C"][-1]:.3f} °C; '
              f'evaporata {r["evaporata_kg"][-1]:.3f} kg; '
              f'Qconv {r["Q_convezione_W"][-1]/1000:.3f} kW; '
              f'Qrad {r["Q_irraggiamento_W"][-1]/1000:.3f} kW; '
              f'max residuo {np.max(abs(r["residuo_J"])):.1f} J', flush=True)
        for avviso in r['avvisi']:
            print('  Avviso:', avviso)
    # Solo dopo tutte le corse sovrappongo i risultati delle diverse lunghezze.
    grafici(runs)
    print('Risultati:', RISULTATI)
    return runs


if __name__ == '__main__':
    main()
