# HEATREM Boiling debug

Copia di lavoro del progetto HEATREM_Boiling. L'originale non è stato modificato.

Leggere **VERIFICA_DEBUG.md** per causa, modifica locale, bilanci, convergenza, test e limiti.

- `solver.py`: BDF sostituito con LSODA; fisica invariata.
- `results_originali/`: risultati ereditati dal progetto originale.
- `results/`: CSV corretti del caso da 10 m e grafico prima/dopo.
- `debug_results/`: confronto completo BDF/LSODA, passi e tolleranze, 40/80 celle, metriche e stati numerici.
- `verifica_debug.py`: riproduzione delle verifiche (usa i nomi di caso descritti nel rapporto).
- `trace_jacobian.py`: riproduzione della traccia BDF che spiega il falso avanzamento.
- `tests/test_onb_regression.py`: regressione specifica aggiunta; log prima/dopo inclusi.

`python avvia.py` continua a usare la configurazione originale e rigenera i tre casi 8/10/12 m, ora con LSODA. Servono le dipendenze in `requirements.txt`. Le verifiche consegnate dopo la modifica riguardano il caso da 10 m.
