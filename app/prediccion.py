"""Contrato de predicción regional compartido por los adaptadores y la aplicación."""

from dataclasses import dataclass
from typing import Protocol

import numpy as np


VARIABLES = ("RH", "T", "U", "V")
UNITS = ("%", "K", "m/s", "m/s")


class PredictionError(ValueError):
    """El predictor no tiene insumos suficientes o no pudo producir WRF."""


@dataclass(frozen=True)
class ModelInfo:
    key: str
    name: str
    version: str


@dataclass(frozen=True)
class WeatherInputs:
    """GFS (N, 17, 13, 4), norte a sur y oeste a este, con contexto horario UTC."""

    source: np.ndarray
    source_times: np.ndarray
    target_times: np.ndarray
    latitudes: np.ndarray
    longitudes: np.ndarray


@dataclass(frozen=True)
class WRFPrediction:
    """WRF (H, 70, 35, 4) en RH, T, U, V y unidades %, K, m/s, m/s."""

    values: np.ndarray
    latitudes: np.ndarray
    longitudes: np.ndarray
    times: tuple[str, ...]

    def validate(self, targets: tuple[str, ...]) -> None:
        if self.times != targets or self.values.shape != (len(targets), 70, 35, 4):
            raise PredictionError("La salida WRF debe coincidir con las horas objetivo y la grilla 70×35.")
        for axis, size in ((self.latitudes, 70), (self.longitudes, 35)):
            if axis.shape != (size,) or not np.isfinite(axis).all() or not (np.diff(axis) > 0).all():
                raise PredictionError("WRF requiere coordenadas ascendentes de sur a norte y de oeste a este.")
        rh, temperature = self.values[..., 0], self.values[..., 1]
        if not np.isfinite(self.values).all() or not ((0 <= rh) & (rh <= 100)).all() or not (temperature > 0).all():
            raise PredictionError("WRF requiere valores finitos, humedad de 0 a 100 % y temperatura en kelvin.")


class Predictor(Protocol):
    @property
    def info(self) -> ModelInfo:
        ...

    def availability(self) -> str | None:
        """Devuelve el motivo de indisponibilidad o None si puede intentarse la predicción."""
        ...

    def predict(self, inputs: WeatherInputs) -> WRFPrediction:
        """Devuelve WRF alineado a las horas objetivo o lanza PredictionError."""
        ...
