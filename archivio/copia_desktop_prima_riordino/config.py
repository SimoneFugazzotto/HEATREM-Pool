"""CONFIGURAZIONE PERMANENTE - modificare qui, poi eseguire avvia.py.

HEATREM, modello ridotto secondario equivalente in pressione/portata imposte.
NON simula la circolazione naturale, il CHX reale, il bifase, né la dilatazione
conservativa del circuito chiuso. Valori NON confermati sono marcati IPOTESI.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    # Esperimento e casi
    durata_ore: float = 8.0
    lunghezze_serpentina_m: tuple = (8.0, 10.0, 12.0)
    output_ogni_s: float = 120.0
    mostra_grafici: bool = False     # PNG salvati sempre; True apre finestre matplotlib
    output_dir: str = 'results'

    # Termoidraulica del secondario, pressione ASSOLUTA, portata imposta
    potenza_riscaldatore_kw: float = 50.0    # equivalente CHX, IPOTESI trasferimento ideale
    pressione_secondario_bar_abs: float = 80.0   # nominale datasheet
    portata_kg_s: float = 0.10             # IPOTESI, NON calcolata da circolazione naturale
    temperatura_iniziale_secondario_C: float = 30.0 # IPOTESI
    massa_immagazzinata_rho_riferimento_C: float = 30.0
    # inventario fissato a rho(T_ref,p): modello quasi incomprimibile dichiarato

    # Lunghezze indicativamente ricavate dalla Tabella 2 datasheet (H1+H2+S1+S2+S3=15 m).
    # La ripartizione HOT/COLD non e' quotata definitivamente: RIPARTIZIONE IPOTETICA.
    lunghezza_mandata_m: float = 8.5
    lunghezza_ritorno_m: float = 6.5
    # Una parte della mandata riceve Q dall'ideale CHX
    lunghezza_riscaldata_m: float = 1.0    # IPOTESI volume equivalente, non CHX reale
    n_celle_mandata: int = 12
    n_celle_serpentina: int = 40
    n_celle_ritorno: int = 12
    diametro_interno_m: float = 0.0525     # 2" SCH40 articolo HEATREM, da confermare
    diametro_esterno_m: float = 0.0603
    # CAPACITA TERMICA PARETE: due nodi per cella, uno per ciascuna faccia.
    # IPOTESI acciaio inox, da sostituire con materiale realmente impiegato.
    densita_parete_kg_m3: float = 7850.0
    cp_parete_J_kgK: float = 500.0
    # None significa parete inizialmente alla temperatura iniziale della piscina.
    temperatura_iniziale_parete_C: float | None = None
    k_parete_W_mK: float = 16.0           # IPOTESI inox; da confermare
    rugosita_m: float = 0.0
    luce_fondo_m: float = 0.05

    # Piscina; livello sotto bordo per escludere sfioro non simulato
    piscina_lato_m: float = 2.0
    piscina_lungo_m: float = 4.0
    piscina_altezza_m: float = 0.30
    piscina_livello_iniziale_m: float = 0.28   # IPOTESI, 2 cm franco
    piscina_t0_C: float = 20.0
    aria_t_C: float = 20.0
    umidita_relativa: float = 0.50
    vento_a_03m_m_s: float = 0.0
    pressione_atm_Pa: float = 101325.0
    # Identico al 0D v3: Shah 2023, superficie libera tranquilla, 7.1..94.2 °C.
    usa_evaporazione_shah: bool = True
    usa_convezione_aria: bool = False
    h_aria_W_m2K: float = 10.0       # coefficiente ipotetico, usato solo se True
    usa_irraggiamento: bool = False
    emissivita_acqua: float = 0.95
    t_radiativa_C: float = 20.0

    # Arresto ai limiti fisici delle ipotesi (raccomandato).
    stop_parete_sopra_tsat: bool = False  # con boiling attivo non fermare alla sola Tsat
    stop_bifase_interno: bool = True
    stop_limite_shah: bool = True
    stop_superamento_bordo: bool = True
    # Se si disattivano questi stop, output con flag NON PREDITTIVO.

    # Boiling ESTERNO sul tubo immerso: modello PRHR ridotto
    usa_boiling_esterno: bool = True
    modello_onb: str = 'bergles_rohsenow'  # oppure 'surriscaldamento_fisso'
    onb_surriscaldamento_fisso_K: float = 5.0  # solo se modello_onb=fisso
    csf_rohsenow: float = 0.013   # IPOTESI fluido-superficie; analizzare sensibilita'
    rohsenow_n: float = 1.0      # acqua; convenzione articolo PRHR
    # Nessun raccordo artificiale ONB; passaggio diretto fra le leggi di letteratura.
    # Un eventuale salto che impedisca il bilancio di parete viene segnalato.
    # Zuber resta una diagnostica ORIENTATIVA, non provoca arresto automatico.
    # Controllo della prossimita' al boiling SATURO sempre ATTIVO.
    # Il modello si arresta prima di questa fase; nessuna legge per saturated boiling.
    margine_pool_sat_K: float = 1.0
    # limiti diagnostici su profondita e geometria da NON confondere con validazione

    # Tolleranze e prestazioni del risolutore
    rtol: float = 3e-5
    atol_entalpia_Jkg: float = 0.15
    max_passo_s: float = 30.0
    passo_tabella_proprieta_C: float = 0.5
    # Non esiste piu' radice algebrica ONB: i flussi sono distinti sui due lati.
    atol_parete_K: float = 1e-4

CFG = Config()


def validate(c: Config):
    import math
    if c.durata_ore <= 0 or c.output_ogni_s <= 0 or c.max_passo_s <= 0:
        raise ValueError('Durata e passi devono essere positivi')
    if not c.lunghezze_serpentina_m or min(c.lunghezze_serpentina_m) <= 0:
        raise ValueError('Lunghezze serpentina non valide')
    if not 0 < c.diametro_interno_m < c.diametro_esterno_m:
        raise ValueError('Diametri non validi')
    if min(c.lunghezza_mandata_m,c.lunghezza_ritorno_m,c.lunghezza_riscaldata_m) <= 0:
        raise ValueError('Lunghezze secondario non valide')
    if c.lunghezza_riscaldata_m > c.lunghezza_mandata_m:
        raise ValueError('La zona riscaldata non puo superare la mandata')
    if min(c.n_celle_mandata,c.n_celle_serpentina,c.n_celle_ritorno) < 2:
        raise ValueError('Numero minimo celle 2 per sezione')
    if c.potenza_riscaldatore_kw < 0 or c.portata_kg_s <= 0 or c.pressione_secondario_bar_abs <= 0:
        raise ValueError('Potenza/portata/pressione non valide')
    if not 0 < c.umidita_relativa < 1 or c.vento_a_03m_m_s < 0:
        raise ValueError('Condizioni atmosfera non valide')
    if not 0 < c.piscina_livello_iniziale_m <= c.piscina_altezza_m:
        raise ValueError('Livello piscina fuori vasca')
    if c.piscina_livello_iniziale_m <= c.luce_fondo_m+c.diametro_esterno_m:
        raise ValueError('Serpentina gia scoperta')
    if c.k_parete_W_mK <= 0 or c.passo_tabella_proprieta_C <= 0:
        raise ValueError('Dati parete o tabella proprieta non validi')
    if c.densita_parete_kg_m3 <= 0 or c.cp_parete_J_kgK <= 0 or c.atol_parete_K <= 0:
        raise ValueError('Capacita termica parete o tolleranza non valide')
    if c.temperatura_iniziale_parete_C is not None and (not math.isfinite(c.temperatura_iniziale_parete_C) or c.temperatura_iniziale_parete_C <= 0):
        raise ValueError('Temperatura iniziale parete non ammissibile')
    for value in (c.piscina_lato_m,c.piscina_lungo_m,c.piscina_altezza_m):
        if not math.isfinite(value) or value <= 0:
            raise ValueError('Geometria piscina non valida')

    if c.modello_onb not in ('bergles_rohsenow','surriscaldamento_fisso'):
        raise ValueError('modello_onb non valido')
    if c.onb_surriscaldamento_fisso_K <= 0:
        raise ValueError('Surriscaldamento fisso ONB deve essere positivo')
    if not 0.001 <= c.csf_rohsenow <= 0.1 or not 0.7 <= c.rohsenow_n <= 2.0:
        raise ValueError('Csf Rohsenow o esponente non plausibili')
    if c.margine_pool_sat_K < 0.6:
        raise ValueError('Margine piscina saturazione >=0.6 K, per rispettare la tabella fisica')
