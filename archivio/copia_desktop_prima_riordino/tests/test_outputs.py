from dataclasses import replace
from pathlib import Path
from config import CFG
from solver import LoopSimulator
from analysis import export_run,plots,summary
from fake_water import FakeWater


def test_end_to_end_exports(tmp_path):
    c=replace(CFG,durata_ore=.035,output_ogni_s=30,max_passo_s=8,
              n_celle_serpentina=8,n_celle_mandata=4,n_celle_ritorno=4,
              usa_evaporazione_shah=False,stop_parete_sopra_tsat=False)
    r=LoopSimulator(c,10,FakeWater()).run()
    p=export_run(r,tmp_path)
    plots([r],tmp_path)
    s=summary([r],tmp_path)
    assert p.exists() and s.exists()
    assert len(list(Path(tmp_path).glob('*.png')))>=10
    assert (tmp_path/'heatmap_parete_L10m.png').stat().st_size>1000
    assert (tmp_path/'transitorio_L10m.csv').read_text(encoding='utf-8-sig').count('\n')>3
