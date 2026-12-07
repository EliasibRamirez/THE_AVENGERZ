"""Mezclas congeladas y validación física de A22."""

import numpy as np

from .contrato import W15


def blend_architectures(unet, fno):
    p = unet * W15[None, None, None, :] + fno * (1.0 - W15)[None, None, None, :]
    p[..., 0] = np.clip(p[..., 0], 0.0, 100.0)
    return p.astype(np.float32)


def mix_core_wind(core, wind, alpha):
    a = np.asarray(alpha, dtype=np.float32)
    out = core.copy()
    out[..., 2:] = (1.0-a[2:]) * core[..., 2:] + a[2:] * wind[..., 2:]
    out[..., 0] = np.clip(out[..., 0], 0.0, 100.0)
    return out.astype(np.float32)
def validate_prediction(prediction, count):
    if prediction.shape != (count, 70, 35, 4) or not np.isfinite(prediction).all():
        raise ValueError("Salida A22 inválida: forma incorrecta o valores no finitos.")
    if np.any((prediction[..., 0] < 0) | (prediction[..., 0] > 100)):
        raise ValueError("Humedad relativa fuera de [0, 100] %.")
    if np.any(prediction[..., 1] <= 0):
        raise ValueError("Temperatura fuera del dominio físico en kelvin.")
