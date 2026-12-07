"""Servicios operativos para el pronóstico A22 y el indicador de heladas."""

from datetime import datetime, timezone
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

import numpy as np
import pandas as pd

from .ejemplo_producto import alerta_heladas
from .gfs_forecast import LATS, LONS, get_gfs_forecast
from .modelo.artefactos import ArtifactError, sha256_file
from .modelo.contrato import EXPECTED_HASHES, LAGS, VARS
from .modelo.preprocesamiento import prepare_inputs


class CoverageError(ValueError):
    """El pronóstico operativo no cubre la consulta A22."""


def load_geography(path, artifacts):
    if sha256_file(path) != EXPECTED_HASHES["static.npz"]:
        raise ArtifactError("static.npz no coincide con la versión oficial utilizada por A22.")
    with np.load(path, allow_pickle=False) as arrays:
        static = {k: arrays[k] for k in arrays.files}
    if not np.array_equal(static["gfs_lats"], LATS) or not np.array_equal(static["gfs_lons"], LONS):
        raise ArtifactError("Las coordenadas GFS oficiales difieren de las del proveedor.")
    lat, lon = np.meshgrid(
        static["wrf_lats"].astype(np.float32), static["wrf_lons"].astype(np.float32), indexing="ij"
    )
    glat = static["gfs_lats"].astype(np.float32)
    glon = static["gfs_lons"].astype(np.float32)
    grid = np.stack([
        2.0 * (lon - glon[0]) / (glon[-1] - glon[0]) - 1.0,
        2.0 * (lat - glat[0]) / (glat[-1] - glat[0]) - 1.0,
    ], axis=-1).astype(np.float32)
    if not np.array_equal(grid, artifacts.grid):
        raise ArtifactError("La grilla de normalización A22 difiere de static.npz.")
    return static


def validate_coverage(source, times, targets):
    try:
        _, dates, _, masks = prepare_inputs(source, times, targets)
    except ValueError as exc:
        raise CoverageError(f"Cobertura GFS insuficiente o inválida: {exc}") from exc
    missing = {
        f"t{(-lag):+d}": dates[~mask].strftime("%Y%m%d%H").tolist()
        for lag, mask in zip(LAGS, masks) if not mask.all()
    }
    if missing:
        raise CoverageError(f"Cobertura GFS insuficiente para los lags A22: {missing}")


def get_operational_inputs(hours, cache_path=None):
    if not 1 <= hours <= 48:
        raise ValueError("El horizonte debe estar entre 1 y 48 horas.")
    start = pd.Timestamp(datetime.now(timezone.utc)).floor("h")
    targets = pd.date_range(start, periods=hours, freq="h").strftime("%Y%m%d%H").to_numpy(dtype=str)
    cache = Path(cache_path) if cache_path else None
    if cache and cache.is_file() and time.time() - cache.stat().st_mtime < 3600:
        try:
            with np.load(cache, allow_pickle=False) as data:
                source, times = data["X"], data["times"]
            validate_coverage(source, times, targets)
            return source, times, targets
        except (ValueError, OSError, KeyError):
            pass

    # Una sola descarga operativa. Las horas t+1/t+2 son parte del pronóstico ya publicado.
    # La hora adicional de contexto absorbe el cambio de hora durante la descarga.
    source, times = get_gfs_forecast(forecast_hours=hours + 2, past_hours=7, native_grid=True)
    validate_coverage(source, times, targets)
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache.parent, suffix=".npz", delete=False) as stream:
            temporary = Path(stream.name)
        try:
            np.savez_compressed(temporary, X=source, times=times)
            os.replace(temporary, cache)
        finally:
            temporary.unlink(missing_ok=True)
    return source, times, targets


def forecast_frost(ensemble, hours, cache_path=None):
    source, times, targets = get_operational_inputs(hours, cache_path)
    prediction = ensemble.predict(source, times, targets)
    minimum, time_of_minimum, frost = alerta_heladas(prediction, targets)
    return {
        "times": targets, "prediction": prediction, "variables": np.asarray(VARS),
        "tmin_c": minimum, "time_of_minimum_utc": time_of_minimum, "frost": frost,
    }
