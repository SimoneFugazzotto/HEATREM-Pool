"""Translate archived result labels at the input boundary without changing values."""
from pathlib import Path
import json

_manifest = json.loads((Path(__file__).resolve().parents[1]/'archivio'/'documenti_sviluppo'/'traduzione'/'english_names.json').read_text(encoding='utf-8'))
_names = _manifest['config'] | _manifest['results'] | {
    'livello_cm': 'H_cm', 'Q_convezione_kW': 'Q_conv_kW',
    'Q_irraggiamento_kW': 'Q_rad_kW', 'E_convezione_MJ': 'E_conv_MJ',
    'E_irraggiamento_MJ': 'E_rad_MJ', 'stato_simulazione': 'simulation_status',
}
_values = {'uniforme': 'uniform', 'stratificata': 'stratified',
           'combinata': 'combined', 'massimo': 'maximum',
           'DURATA_COMPLETATA': 'DURATION_COMPLETED'}


def english_labels(data):
    result = {}
    for key, value in data.items():
        if getattr(value, 'shape', None) == () and value.dtype.kind in ('U', 'S'):
            value = value.item()
        result[_names.get(key, key)] = _values.get(value, value) if isinstance(value, str) else value
    return result
