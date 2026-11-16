"""Modifica i dati qui, poi esegui main.py. Unita SI salvo dove indicate.

Geometria nominale del circuito aggiornata da ricostruzione preliminare
della documentazione tecnica di Bonifetto (mandata e ritorno).
Portata e pressione sono imposte; potenza e geometria sono dati del modello
equivalente, non una simulazione della circolazione naturale o del CHX reale.
"""

# Durata e casi da confrontare
durata_ore = 8.0
lunghezze_serpentina_m = (8.0, 10.0, 12.0)
output_ogni_s = 120.0

# Circuito secondario
potenza_riscaldatore_kw = 50.0
pressione_secondario_bar_abs = 80.0
portata_kg_s = 0.10
temperatura_iniziale_secondario_C = 30.0
massa_immagazzinata_rho_riferimento_C = 30.0
lunghezza_mandata_m = 15.0         # stima preliminare dalla documentazione Bonifetto
lunghezza_ritorno_m = 14.0         # stima preliminare dalla documentazione Bonifetto
lunghezza_riscaldata_m = 1.0      # riscaldatore equivalente nella mandata
diametro_interno_m = 0.0525
diametro_esterno_m = 0.0603

# Parete serpentina: due nodi termici per cella, nessuna conduzione assiale
densita_parete_kg_m3 = 7850.0      # ipotesi materiale
cp_parete_J_kgK = 500.0
k_parete_W_mK = 16.0

# Piscina e ambiente. La parete parte alla temperatura iniziale della piscina.
piscina_lato_m = 2.0
piscina_lungo_m = 4.0
piscina_altezza_m = 1.0
piscina_livello_iniziale_m = 0.30
piscina_t0_C = 20.0
luce_fondo_m = 0.05
modello_piscina = 'stratificata'  # 'stratificata' oppure 'uniforme' (riferimento 0D)
n_strati_sotto_serpentina = 4   # quattro volumi nei 5 cm sotto i tubi
n_strati_sopra_serpentina = 1   # piu uno strato dedicato all'intera circonferenza: 6 totali
passo_stratificazione_s = 30.0   # bilanci impliciti, selettore ONB esplicito; provare meta passo
aria_t_C = 20.0
umidita_relativa = 0.50
vento_a_03m_m_s = 0.0
pressione_atm_Pa = 101325.0

# Superficie libera: Ts = temperatura dello strato superiore, senza riparo del bordo.
# Il vento uniforme segue il lato lungo; cambiare questa lunghezza per altra direzione.
lunghezza_superficie_vento_m = piscina_lungo_m
modello_convezione_mista = 'combinata'  # 'combinata' oppure 'massimo'
temperatura_radiativa_C = 20.0     # temperatura equivalente dell'ambiente visto dall'acqua
emissivita_acqua = 0.96

# Fisica serpentina: convezione naturale + ONB Bergles-Rohsenow
# e boiling sottoraffreddato PRHR/Rohsenow. Evaporazione superficiale Shah invariata.
csf_rohsenow = 0.013               # ipotesi fluido/superficie da verificare
rohsenow_n = 1.0
margine_pool_sat_K = 1.0

# Discretizzazione; tolleranze LSODA del riferimento uniforme
n_celle_mandata = 12
n_celle_serpentina = 40
n_celle_ritorno = 12
passo_tabella_proprieta_C = 0.5
rtol = 3e-5
atol_entalpia_Jkg = 0.15
atol_parete_K = 1e-4
max_passo_s = 30.0
