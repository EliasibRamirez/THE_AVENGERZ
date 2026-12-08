"""Datos de presentación del pronóstico y selección geográfica."""

from dataclasses import dataclass
from datetime import datetime

import numpy as np

from ..producto import alerta_heladas
from ..prediccion import ModelInfo, VARIABLES as FORECAST_VARIABLES


VARIABLES = {
    "T": ("Temperatura", "°C", "RdBu_r"),
    "RH": ("Humedad relativa", "%", "Teal"),
    "U": ("Viento U · este/oeste", "m/s", "RdBu_r"),
    "V": ("Viento V · norte/sur", "m/s", "RdBu_r"),
}
LOCATIONS = {
    "Huaraz": (-9.53, -77.53),
    "Carhuaz": (-9.28, -77.65),
    "Yungay": (-9.14, -77.74),
    "Caraz": (-9.05, -77.81),
    "Chacas": (-9.16, -77.37),
}


@dataclass(frozen=True)
class ForecastGrid:
    label: str
    latitudes: np.ndarray
    longitudes: np.ndarray
    values: np.ndarray

    def cell(self, latitude, longitude):
        for coordinate, axis in ((latitude, self.latitudes), (longitude, self.longitudes)):
            lower, upper = axis.min(), axis.max()
            spacing = (upper - lower) / (len(axis) - 1)
            if not lower - spacing / 2 <= coordinate <= upper + spacing / 2:
                return None
        return (int(np.abs(self.latitudes - latitude).argmin()),
                int(np.abs(self.longitudes - longitude).argmin()))

    def field(self, variable):
        values = self.values[..., FORECAST_VARIABLES.index(variable)]
        return values - 273.15 if variable == "T" else values

    def frost(self, timestamps):
        return alerta_heladas(self.values, timestamps)


@dataclass(frozen=True)
class ForecastSnapshot:
    times: tuple[str, ...]
    updated_at: datetime
    gfs: ForecastGrid
    wrf: ForecastGrid | None = None
    model_error: str | None = None
    model: ModelInfo | None = None


def frost_peak(grid, times):
    """Número máximo de celdas bajo cero simultáneamente y horas empatadas."""
    counts = np.count_nonzero(grid.field("T") < 0, axis=(1, 2))
    peak = int(counts.max())
    return peak, tuple(stamp for stamp, count in zip(times, counts) if peak and count == peak)


def displayed_temperature(values):
    """Precisión del mapa para comparar y mostrar temperaturas en °C."""
    return np.round(np.asarray(values, dtype=np.float64), decimals=1)


def temperature_mask(field, minimum, maximum, bounds):
    if minimum is None or maximum is None or not np.isfinite([minimum, maximum]).all():
        raise ValueError("Introduce dos temperaturas válidas.")
    if minimum > maximum:
        raise ValueError("La temperatura mínima debe ser menor o igual que la máxima.")
    if not bounds[0] <= minimum <= maximum <= bounds[1]:
        raise ValueError("El intervalo debe estar dentro del rango de temperaturas del pronóstico.")
    low, high = displayed_temperature([minimum, maximum])
    shown = displayed_temperature(field)
    return (shown >= low) & (shown <= high)
