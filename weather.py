"""Read hourly boundary conditions from the normalized Giardini Reali CSV."""
import csv
import math
from datetime import datetime, timedelta, timezone


CSV_COLUMNS = {
    'T_a_C': 'T_a_C',
    'relative_humidity': 'relative_humidity',
    'u_m_s': 'u_m_s',
    'T_r_C': 'T_sky_C',
    'p_a_Pa': 'p_a_Pa',
    'solar_irradiance_W_m2': 'solar_irradiance_W_m2',
}


def civil_time(value):
    """Parse the civil time and require an offset to disambiguate DST."""
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError(f'Weather time requires a UTC offset: {value!r}')
    return timestamp


def read_hourly_weather(path, start, duration_h, *, include_rain=False):
    """Return one normalized row per hour, including a final partial hour."""
    if not math.isfinite(duration_h) or duration_h <= 0:
        raise ValueError('Hourly weather requires a finite, positive duration_h')
    expected_count = math.ceil(duration_h)
    desired = civil_time(start) if start is not None else None
    columns = CSV_COLUMNS | ({'rain_mm_h': 'rain_mm_h'} if include_rain else {})
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        missing = {'civil_start', *columns.values()}-set(reader.fieldnames or ())
        if missing:
            raise ValueError(f'{path.name} is missing weather columns: {", ".join(sorted(missing))}')
        hours = []
        prior = None
        for row in reader:
            try:
                timestamp = civil_time(row['civil_start'])
                if not hours and desired is not None and timestamp != desired:
                    continue
                instant = timestamp.astimezone(timezone.utc)
                if prior is not None and instant-prior != timedelta(hours=1):
                    raise ValueError('weather rows must be one hour apart')
                values = {name: float(row[column]) for name, column in columns.items()}
                if not all(math.isfinite(value) for value in values.values()):
                    raise ValueError('weather values must be finite')
            except (TypeError, ValueError) as error:
                raise ValueError(f'{path.name}:{reader.line_num}: {error}') from error
            if not include_rain and row.get('rain_mm_h'):
                # Optional observation for plots of a run that excludes collection.
                try:
                    rain = float(row['rain_mm_h'])
                except ValueError:
                    rain = math.nan
                if math.isfinite(rain) and rain >= 0:
                    values['rain_mm_h'] = rain
            hours.append(dict(civil_start=timestamp.isoformat(), **values))
            prior = instant
            if len(hours) == expected_count:
                return hours
    if not hours and desired is not None:
        raise ValueError(f'{path.name}: weather_start {start!r} was not found')
    raise ValueError(f'{path.name}: expected {expected_count} weather rows, found {len(hours)}')
