"""Hackathon IA PUCP 2026: proveedor GFS operativo mediante Open-Meteo.

Devuelve RH (%), T (K), U/V (m/s) en (H,17,13,4), con horas UTC.
El flujo A22 utiliza app.pronostico_operativo: contexto de t-6 a t+2,
muestreo nativo sin ajuste por elevacion y cache de procedencia versionada.
make_windows conserva la API de tres pasos del starter; A22 no la utiliza.
Las consultas son exclusivas del producto, no de entrenamiento ni submissions.
"""
import os
import time
from datetime import datetime, timezone

import numpy as np

API = "https://api.open-meteo.com/v1/forecast"
API_HIST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
HOURLY = "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m"
VARS = ["RH", "T", "U", "V"]

LATS = np.round(np.arange(-7.25, -11.25 - 1e-9, -0.25), 2)  # 17, fila 0 = norte
LONS = np.round(np.arange(-79.0, -76.0 + 1e-9, 0.25), 2)    # 13, columna 0 = oeste
assert len(LATS) == 17 and len(LONS) == 13


def _fetch_chunk(lats, lons, past_hours, forecast_hours, start_date=None, end_date=None, retries=2,
                 native_grid=False, deadline=None):
    import requests

    params = {
        "latitude": ",".join(str(a) for a in lats),
        "longitude": ",".join(str(b) for b in lons),
        "hourly": HOURLY,
        "models": "gfs_global",
        "wind_speed_unit": "ms",
        "temperature_unit": "celsius",
        "timezone": "GMT",
    }
    if native_grid:
        params.update(cell_selection="nearest", elevation=",".join(["nan"] * len(lats)))
    if start_date:   # fechas pasadas: archivo histórico del mismo pronóstico GFS
        url = API_HIST
        params.update(start_date=start_date, end_date=end_date or start_date)
    else:            # pronóstico actual
        url = API
        params.update(past_hours=past_hours, forecast_hours=forecast_hours)
    deadline = deadline if deadline is not None else time.monotonic() + 30.0
    for intento in range(retries):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Se agotó el tiempo de consulta GFS (30 s por consulta por defecto).")
        try:
            r = requests.get(url, params=params, timeout=(min(3.0, remaining / 2), min(6.0, remaining / 2)))
        except (requests.Timeout, requests.ConnectionError):
            if intento + 1 == retries:
                raise
            continue
        if r.status_code == 200:
            js = r.json()
            return js if isinstance(js, list) else [js]
        if r.status_code in (429, 500, 502, 503, 504):
            if intento + 1 < retries:
                remaining = deadline - time.monotonic()
                if remaining > 0:
                    time.sleep(min(0.5, remaining))
            continue
        r.raise_for_status()
    raise RuntimeError("Open-Meteo no respondió después de varios intentos (¿límite de la API?).")


def get_gfs_forecast(forecast_hours=48, past_hours=2, start_date=None, end_date=None,
                     chunk=50, cache_path=None, cache_max_age_h=1.0, native_grid=False,
                     request_budget_s=30.0):
    """
    Devuelve (X, times):
      X     : np.ndarray float32 (H, 17, 13, 4) con RH (%), T (K), U, V (m/s)
      times : np.ndarray str (H,) 'YYYYMMDDHH' en UTC

    forecast_hours : horas hacia adelante desde ahora (máx. ~384).
    past_hours     : horas pasadas incluidas (2 = suficiente para la ventana t-2, t-1, t).
    start_date, end_date : 'YYYY-MM-DD'. Si se dan, descarga esas fechas PASADAS en vez del
                     pronóstico actual (p. ej. para comparar en tu producto). Solo para el producto.
    cache_path     : si se da (p. ej. 'gfs_cache.npz'), reusa la descarga si tiene menos de cache_max_age_h horas.
    native_grid    : muestrea la celda GFS Global más cercana sin ajuste por elevación ni caché interno.
    """
    if not np.isfinite(request_budget_s) or request_budget_s <= 0 or not isinstance(chunk, int) or chunk < 1:
        raise ValueError("El presupuesto de consulta y el tamaño de lote deben ser positivos.")
    deadline = time.monotonic() + request_budget_s
    if cache_path and not native_grid and not start_date and os.path.exists(cache_path):
        age_h = (time.time() - os.path.getmtime(cache_path)) / 3600
        if age_h < cache_max_age_h:
            with np.load(cache_path, allow_pickle=False) as data:
                return data["X"], data["times"]

    LA, LO = np.meshgrid(LATS, LONS, indexing="ij")
    pts = list(zip(LA.ravel().tolist(), LO.ravel().tolist()))
    series, times = {}, None
    for i in range(0, len(pts), chunk):
        if time.monotonic() >= deadline:
            raise TimeoutError("Se agotó el presupuesto de tiempo de la consulta GFS.")
        sub = pts[i:i + chunk]
        js = _fetch_chunk([a for a, _ in sub], [b for _, b in sub], past_hours, forecast_hours,
                          start_date, end_date, native_grid=native_grid, deadline=deadline)
        if len(js) != len(sub):
            raise ValueError("Open-Meteo devolvió una grilla GFS incompleta.")
        if start_date and i + chunk < len(pts):
            time.sleep(min(0.5, max(0, deadline - time.monotonic())))
        for (a, b), j in zip(sub, js):
            h = j["hourly"]
            units = j.get("hourly_units")
            if units is not None and any(units.get(key) != expected for key, expected in {
                "temperature_2m": "°C", "relative_humidity_2m": "%",
                "wind_speed_10m": "m/s", "wind_direction_10m": "°",
            }.items()):
                raise ValueError("Open-Meteo devolvió unidades incompatibles con RH/T/U/V.")
            if native_grid and not (
                abs(float(j["latitude"]) - a) < 0.063 and abs(float(j["longitude"]) - b) < 0.063
            ):
                raise ValueError(f"Celda GFS inesperada para latitud {a}, longitud {b}.")
            if times is not None and h["time"] != times:
                raise ValueError("Open-Meteo devolvió ejes horarios distintos entre celdas GFS.")
            times = h["time"]
            ws = np.array(h["wind_speed_10m"], dtype=float)
            wd = np.deg2rad(np.array(h["wind_direction_10m"], dtype=float))
            series[(a, b)] = np.stack([
                np.array(h["relative_humidity_2m"], dtype=float),
                np.array(h["temperature_2m"], dtype=float) + 273.15,   # °C -> K
                -ws * np.sin(wd),                                       # U (oeste -> este)
                -ws * np.cos(wd),                                       # V (sur -> norte)
            ], axis=1)

    X = np.stack([np.stack([series[(LATS[r], LONS[c])] for c in range(13)], axis=1)
                  for r in range(17)], axis=1).astype(np.float32)       # (H, 17, 13, 4)
    if native_grid and any(len(s) != 16 or not s.endswith(":00") for s in times):
        raise ValueError("Open-Meteo devolvió timestamps fuera de la cadencia horaria UTC.")
    t = np.array([s.replace("-", "").replace("T", "")[:10] for s in times])

    # Horas incompletas (pasa a veces en el último tramo del pronóstico): se descartan
    ok = ~np.isnan(X).any(axis=(1, 2, 3))
    X, t = X[ok], t[ok]

    if cache_path and not native_grid and not start_date:
        np.savez_compressed(cache_path, X=X, times=t)
    return X, t


def make_windows(X, times, k=3):
    """
    Arma ventanas [t-(k-1), ..., t] como en el starter: (H, k, 17, 13, 4).
    Las primeras horas repiten la más cercana disponible.
    """
    idx = np.arange(len(X))
    win = np.stack([X[np.clip(idx - (k - 1 - j), 0, None)] for j in range(k)], axis=1)
    return win, times


if __name__ == "__main__":
    X, t = get_gfs_forecast(forecast_hours=24)
    print("X:", X.shape, "| desde", t[0], "hasta", t[-1], "UTC")
    for c, v in enumerate(VARS):
        print(f"  {v}: min {X[..., c].min():7.2f}  media {X[..., c].mean():7.2f}  max {X[..., c].max():7.2f}")
    print("Ahora (UTC):", datetime.now(timezone.utc).strftime("%Y%m%d%H"))
