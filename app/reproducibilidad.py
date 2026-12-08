"""Serialización comprobable de predicciones; no evalúa precisión meteorológica."""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from .modelo.contrato import VARS
from .modelo.mezcla import validate_prediction


def prediction_table(prediction, times, sample=None):
    """Respeta los IDs oficiales si se entrega sample; de otro modo exporta toda la grilla."""
    validate_prediction(prediction, len(times))
    times = np.asarray(times).astype(str)
    if sample is None:
        ids = [f"{stamp}_{row:02d}_{col:02d}" for stamp in times for row in range(70) for col in range(35)]
        return pd.DataFrame(prediction.reshape(-1, 4), columns=VARS).assign(id=ids)[["id", *VARS]]
    if sample["id"].duplicated().any():
        raise ValueError("El sample contiene IDs duplicados.")
    parts = sample["id"].astype(str).str.extract(r"^(?P<time>\d{10})_(?P<row>\d{2})_(?P<col>\d{2})$")
    if not parts.notna().all().all():
        raise ValueError("Hay IDs con un formato inesperado.")
    ti = pd.Index(times).get_indexer(parts["time"])
    rows = parts["row"].astype(np.int64).to_numpy()
    cols = parts["col"].astype(np.int64).to_numpy()
    if (ti < 0).any() or (rows >= 70).any() or (cols >= 35).any():
        raise ValueError("Hay horas o coordenadas ausentes en la predicción.")
    result = pd.DataFrame(prediction[ti, rows, cols], columns=VARS)
    result.insert(0, "id", sample["id"].to_numpy())
    return result


def write_prediction_csv(table, path):
    """Escribe a tres decimales y verifica el archivo leído, incluyendo IDs y redondeo."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, float_format="%.3f")
    saved = pd.read_csv(path, dtype={"id": str})
    if list(saved.columns) != ["id", *VARS] or not saved["id"].equals(table["id"].reset_index(drop=True)):
        raise ValueError("El CSV serializado no conserva las columnas e IDs.")
    values = saved[VARS].to_numpy(dtype=np.float64)
    expected = table[VARS].to_numpy(dtype=np.float64)
    if not np.isfinite(values).all() or np.max(np.abs(values - expected)) > 0.000500000001:
        raise ValueError("El CSV no conserva las predicciones con redondeo a tres decimales.")
    if not np.allclose(values * 1000, np.round(values * 1000), atol=1e-8, rtol=0):
        raise ValueError("El CSV contiene más de tres decimales.")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return saved, {"rows": len(saved), "sha256": digest,
                   "max_serialization_error": np.max(np.abs(values - expected), axis=0).tolist()}
