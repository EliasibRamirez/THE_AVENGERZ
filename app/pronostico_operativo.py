"""Adquisición y caché compartidos del pronóstico operativo GFS."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time
from zipfile import BadZipFile
from zlib import error as DecompressionError

import numpy as np
import pandas as pd

from .gfs_forecast import LATS, LONS, get_gfs_forecast


CACHE_SCHEMA_VERSION = 1


def cache_metadata():
    """Contrato de procedencia; los cachés sin este esquema deben descargarse otra vez."""
    return json.dumps({
        "schema_version": CACHE_SCHEMA_VERSION,
        "provider": "Open-Meteo", "model": "gfs_global", "native_grid": True,
        "elevation_adjustment": False, "timezone": "UTC",
        "variables": ["RH", "T", "U", "V"], "units": ["%", "K", "m/s", "m/s"],
        "latitudes": LATS.tolist(), "longitudes": LONS.tolist(),
        "cycle": "not supplied by forecast endpoint; published cycles may be combined",
    }, sort_keys=True)


def validate_gfs(source, times, targets):
    if (times.ndim != 1 or not len(times)
            or not all(len(stamp) == 10 and stamp.isascii() and stamp.isdigit() for stamp in times)):
        raise ValueError("Los timestamps GFS deben tener formato UTC YYYYMMDDHH.")
    dates = pd.to_datetime(times, format="%Y%m%d%H")
    if not dates.is_unique or not dates.is_monotonic_increasing:
        raise ValueError("Los timestamps GFS deben ser únicos y estar ordenados.")
    if source.shape != (len(times), len(LATS), len(LONS), 4) or not np.isfinite(source).all():
        raise ValueError("GFS debe tener forma (N, 17, 13, 4) y valores finitos en RH, T, U, V.")
    if not np.isin(targets, times).all():
        raise ValueError("Cobertura GFS insuficiente para las horas solicitadas.")


def get_operational_inputs(hours, cache_path=None, *, validate=validate_gfs):
    if not 1 <= hours <= 48:
        raise ValueError("El horizonte debe estar entre 1 y 48 horas.")
    start = pd.Timestamp(datetime.now(timezone.utc)).floor("h")
    targets = pd.date_range(start, periods=hours, freq="h").strftime("%Y%m%d%H").to_numpy(dtype=str)
    cache = Path(cache_path) if cache_path else None
    if cache is not None:
        try:
            if time.time() - cache.stat().st_mtime < 3600:
                with cache.open("rb") as stream, np.load(stream, allow_pickle=False) as data:
                    if json.loads(str(data["metadata"].item())) != json.loads(cache_metadata()):
                        raise ValueError("Procedencia o versión del caché GFS incompatible.")
                    source, times = data["X"], data["times"]
                validate(source, times, targets)
                return source, times, targets
        except (ValueError, OSError, KeyError, TypeError, EOFError, BadZipFile, DecompressionError):
            pass

    source, times = get_gfs_forecast(forecast_hours=hours + 2, past_hours=7, native_grid=True)
    validate(source, times, targets)
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=cache.parent, suffix=".npz", delete=False) as stream:
            temporary = Path(stream.name)
        try:
            np.savez_compressed(temporary, X=source, times=times, metadata=cache_metadata())
            os.replace(temporary, cache)
        finally:
            temporary.unlink(missing_ok=True)
    return source, times, targets
