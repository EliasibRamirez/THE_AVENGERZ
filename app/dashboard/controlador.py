"""Orquesta la consulta del dashboard con el servicio operativo de Fase 1."""

from datetime import datetime, timezone
import pickle
import zipfile

import numpy as np

from ..gfs_forecast import LATS, LONS
from ..modelo.artefactos import A22Artifacts
from ..servicios_a22 import get_operational_inputs, load_geography
from .modelo import ForecastGrid, ForecastSnapshot


MODEL_ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError,
                zipfile.BadZipFile, pickle.UnpicklingError, EOFError)


def a22_availability(paths):
    if not paths.artifacts.exists():
        return "Inferencia A22 pendiente. Falta el paquete final de checkpoints."
    if not paths.static.is_file():
        return "Inferencia A22 pendiente. Falta el archivo geográfico oficial static.npz."
    return None


def query_forecast(hours, paths):
    source, source_times, targets = get_operational_inputs(hours, paths.cache)
    updated = datetime.fromtimestamp(paths.cache.stat().st_mtime, tz=timezone.utc)
    values = source[np.searchsorted(source_times, targets)]
    gfs = ForecastGrid("GFS original", LATS, LONS, values)
    error = a22_availability(paths)
    wrf = None
    if error is None:
        try:
            artifacts = A22Artifacts(paths.artifacts)
            geography = load_geography(paths.static, artifacts)
            from ..modelo.inferencia import A22Ensemble

            prediction = A22Ensemble(artifacts).predict(source, source_times, targets)
            wrf = ForecastGrid("A22 · WRF", geography["wrf_lats"], geography["wrf_lons"], prediction)
        except MODEL_ERRORS as exc:
            error = f"No se pudo ejecutar A22. {exc}"
    return ForecastSnapshot(tuple(targets.tolist()), updated, gfs, wrf, error)
