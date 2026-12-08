"""Combina GFS operativo con la salida WRF de un predictor."""

from datetime import datetime, timezone

import numpy as np

from ..gfs_forecast import LATS, LONS
from ..prediccion import PredictionError, Predictor, WeatherInputs
from ..pronostico_operativo import get_operational_inputs
from .modelo import ForecastGrid, ForecastSnapshot


def query_forecast(hours, paths, predictor: Predictor | None, selection_error: str | None = None):
    source, source_times, targets = get_operational_inputs(hours, paths.cache)
    updated = datetime.fromtimestamp(paths.cache.stat().st_mtime, tz=timezone.utc)
    values = source[np.searchsorted(source_times, targets)]
    gfs = ForecastGrid("GFS original", LATS, LONS, values)
    stamps = tuple(targets.tolist())
    info = predictor.info if predictor is not None else None
    error = selection_error
    wrf = None
    if predictor is not None and error is None:
        try:
            error = predictor.availability()
            if error is None:
                result = predictor.predict(WeatherInputs(source, source_times, targets, LATS, LONS))
                result.validate(stamps)
                wrf = ForecastGrid(f"{info.name} · WRF", result.latitudes, result.longitudes, result.values)
        except PredictionError as exc:
            error = str(exc)
    return ForecastSnapshot(stamps, updated, gfs, wrf, error, info)
