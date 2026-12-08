"""Servicios operativos para el pronóstico A22 y el indicador de heladas."""

import numpy as np

from .producto import alerta_heladas
from .gfs_forecast import LATS, LONS
from .modelo.artefactos import ArtifactError, sha256_file
from .modelo.contrato import EXPECTED_HASHES, LAGS, VARS
from .modelo.preprocesamiento import prepare_inputs
from .pronostico_operativo import get_operational_inputs as fetch_operational_inputs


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
    return fetch_operational_inputs(hours, cache_path, validate=validate_coverage)


def forecast_frost(ensemble, hours, cache_path=None):
    source, times, targets = get_operational_inputs(hours, cache_path)
    prediction = ensemble.predict(source, times, targets)
    minimum, time_of_minimum, frost = alerta_heladas(prediction, targets)
    return {
        "times": targets, "prediction": prediction, "variables": np.asarray(VARS),
        "tmin_c": minimum, "time_of_minimum_utc": time_of_minimum, "frost": frost,
    }
