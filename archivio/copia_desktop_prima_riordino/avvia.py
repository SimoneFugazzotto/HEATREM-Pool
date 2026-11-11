"""Avvio a doppio clic/da IDE: configurazione tutta in config.py.
Richiede numpy, scipy, matplotlib, iapws per risultati con acqua reale.
"""
from pathlib import Path
from config import CFG, validate
from properties import IAPWSWater
from solver import LoopSimulator
from analysis import export_run,plots,summary


def main():
    validate(CFG)
    water=IAPWSWater()  # mai sostituire con fluido sintetico nei run HEATREM
    out=Path(__file__).parent/CFG.output_dir
    out.mkdir(parents=True,exist_ok=True)
    runs=[]
    for L in CFG.lunghezze_serpentina_m:
        print(f'\nL={L:g}m: transitorio {CFG.durata_ore:g} h, mdot={CFG.portata_kg_s} kg/s, Qh={CFG.potenza_riscaldatore_kw}kW')
        sim=LoopSimulator(CFG,L,water)
        r=sim.run()
        export_run(r,out)
        runs.append(r)
        print(f'  {r.event_name} a {r.t_final_s/3600:.3f}h, '
              f'Tpool={r.pool_T[-1]:.2f}°C, evap={r.evap_mass[-1]:.2f}kg, '
              f'Qpool={r.q_pool_W[-1]/1000:.2f}kW, '
              f'ONB={r.onb_length_m[-1]:.2f}m, '
              f'incremento_scambio_boiling={r.extra_heat_W[-1]/1000:.2f}kW')
        if r.flags:print('  ATTENZIONI:', ' | '.join(r.flags))
        print('  Max residuo E:', f'{max(abs(r.energy_residual_J)):.4g} J')
    plots(runs,out)
    summary(runs,out)
    print('\nOUTPUT:',out.resolve())
    print('ATTENZIONE: boiling = modello ingegneristico di correlazione, non CFD bifase;')
    print('nessuna portata di bolle verso atmosfera stimata. Shah solo superficie tranquilla.')
    print('Se si verifica STOP, nessuna previsione valida oltre quel tempo.')
    if CFG.mostra_grafici:
        import os
        if os.name=='nt':
            os.startfile(str((out/'temperatura_piscina.png').resolve()))
        else:
            print('Anteprima automatica disponibile su Windows; aprire PNG in results/.')
    return runs

if __name__=='__main__':
    main()
