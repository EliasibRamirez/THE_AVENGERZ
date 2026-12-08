"""Construcción de entradas compatible con el notebook A22."""

import numpy as np
import pandas as pd

from .contrato import LAGS


def lag_indices(target_dates, source_dates):
    pos = {stamp: i for i, stamp in enumerate(source_dates)}
    current = np.asarray([pos[stamp] for stamp in target_dates], dtype=np.int64)
    ids = np.empty((len(LAGS), len(target_dates)), dtype=np.int64)
    mask = np.zeros((len(LAGS), len(target_dates)), dtype=bool)
    for k, lag in enumerate(LAGS):
        for j, stamp in enumerate(target_dates):
            hit = pos.get(stamp - pd.Timedelta(hours=int(lag)))
            if hit is None:
                ids[k, j] = current[j]
                mask[k, j] = False
            else:
                ids[k, j] = hit
                mask[k, j] = True
    return ids, mask


def make_features(source, ids, masks, target_dates, mu, sd):
    z = (source - mu) / sd
    parts = [z[row].transpose(0, 3, 1, 2) for row in ids]
    mask_parts = [
        np.broadcast_to(m[:, None, None, None], (len(target_dates), 1, 17, 13))
        for m in masks
    ]
    hour = 2.0 * np.pi * np.asarray(target_dates.hour) / 24.0
    day = 2.0 * np.pi * (np.asarray(target_dates.day_of_year) - 1) / 366.0
    tf = np.stack([np.sin(hour), np.cos(hour), np.sin(day), np.cos(day)], axis=1)
    tf = np.broadcast_to(tf[:, :, None, None], (len(target_dates), 4, 17, 13))
    return np.concatenate(parts + mask_parts + [tf], axis=1).astype(np.float32)


def upsample_gfs(a, grid):
    import torch
    from torch.nn import functional as F

    grid_cpu = torch.from_numpy(grid[None])
    out = []
    for start in range(0, len(a), 64):
        x = torch.from_numpy(np.ascontiguousarray(a[start:start+64])).permute(0, 3, 1, 2)
        y = F.grid_sample(
            x, grid_cpu.expand(len(x), -1, -1, -1),
            mode="bilinear", padding_mode="border", align_corners=True
        )
        out.append(y.permute(0, 2, 3, 1).numpy())
    return np.concatenate(out, axis=0).astype(np.float32)
def parse_dates(times):
    stamps = np.asarray(times).astype(str)
    if stamps.ndim != 1 or not len(stamps):
        raise ValueError("Se requiere una serie UTC no vacía.")
    if not all(len(s) == 10 and s.isascii() and s.isdigit() for s in stamps):
        raise ValueError("Los timestamps UTC deben tener formato YYYYMMDDHH.")
    dates = pd.DatetimeIndex(pd.to_datetime(stamps, format="%Y%m%d%H"))
    if not dates.is_unique or not dates.is_monotonic_increasing:
        raise ValueError("Los timestamps UTC deben ser únicos y estar ordenados.")
    return dates


def prepare_inputs(source, times, target_times):
    source = np.asarray(source, dtype=np.float32)
    dates, targets = parse_dates(times), parse_dates(target_times)
    if source.shape != (len(dates), 17, 13, 4) or not np.isfinite(source).all():
        raise ValueError("GFS debe tener forma (N, 17, 13, 4) y valores finitos en RH, T, U, V.")
    missing = targets.difference(dates)
    if len(missing):
        raise ValueError(f"Faltan horas GFS objetivo: {missing.strftime('%Y%m%d%H').tolist()}")
    return source, targets, *lag_indices(targets, dates)
