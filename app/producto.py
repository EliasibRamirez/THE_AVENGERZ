"""Utilidades de producto compartidas por el dashboard y la CLI A22."""

from datetime import datetime, timedelta

import numpy as np


def alerta_heladas(Y, times, umbral_c=0.0):
    """Calcula mínima, hora de mínima y máscara bajo el umbral en °C."""
    values = np.asarray(Y, dtype=np.float32)
    stamps = np.asarray(times).astype(str)
    if values.ndim != 4 or values.shape[-1] != 4 or min(values.shape[1:3]) < 1:
        raise ValueError("La predicción debe tener forma (H, Y, X, 4).")
    if len(stamps) != len(values) or not len(stamps):
        raise ValueError("Los timestamps deben corresponder a cada hora pronosticada.")
    if not np.isfinite(values).all() or not np.isfinite(umbral_c):
        raise ValueError("La predicción y el umbral deben contener valores finitos.")
    temperature_c = values[..., 1] - np.float32(273.15)
    minimum = temperature_c.min(axis=0)
    indices = temperature_c.argmin(axis=0)
    hour_of_minimum = stamps[indices]
    below_threshold = minimum < float(umbral_c)
    return minimum, hour_of_minimum, below_threshold


def a_hora_lima(t_utc):
    """Convierte un timestamp UTC YYYYMMDDHH a hora local de Lima (UTC−5)."""
    return (datetime.strptime(str(t_utc), "%Y%m%d%H") - timedelta(hours=5)).strftime("%a %d/%m %H:00")


def guardar_mapa(tmin, helada, static, titulo, ruta):
    """Guarda un mapa estático de temperatura mínima y celdas bajo el umbral."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    minimum = np.asarray(tmin)
    frost = np.asarray(helada, dtype=bool)
    dem = np.asarray(static["dem"])
    lats = np.asarray(static["wrf_lats"])
    lons = np.asarray(static["wrf_lons"])
    if minimum.shape != (70, 35) or frost.shape != minimum.shape or dem.shape != minimum.shape:
        raise ValueError("El mapa requiere campos WRF y DEM de forma (70, 35).")
    extent = [float(lons.min()), float(lons.max()), float(lats.min()), float(lats.max())]
    fig, axes = plt.subplots(1, 2, figsize=(9, 8), constrained_layout=True)
    image = axes[0].imshow(minimum, origin="lower", extent=extent, cmap="coolwarm")
    axes[0].set_title("Temperatura mínima (°C)")
    fig.colorbar(image, ax=axes[0], shrink=0.7)
    axes[1].imshow(dem, origin="lower", extent=extent, cmap="gray")
    axes[1].contourf(
        np.linspace(extent[0], extent[1], minimum.shape[1]),
        np.linspace(extent[2], extent[3], minimum.shape[0]),
        frost.astype(float), levels=[0.5, 1.5], colors=["#4aa3ff"], alpha=0.6,
    )
    axes[1].set_title("Zonas bajo el umbral sobre el relieve")
    for axis in axes:
        axis.set_xlabel("Longitud")
        axis.set_ylabel("Latitud")
    fig.suptitle(titulo)
    fig.savefig(ruta, dpi=130)
    plt.close(fig)
