"""Adaptador del A22 Final Refit para el contrato de predicción del producto."""

from dataclasses import dataclass
import os
from pathlib import Path
import pickle
import zipfile

import numpy as np

from ..gfs_forecast import LATS, LONS
from ..prediccion import ModelInfo, PredictionError, WeatherInputs, WRFPrediction
from ..servicios_a22 import load_geography, validate_coverage
from .artefactos import A22Artifacts
from .contrato import VERSION


@dataclass(frozen=True)
class A22Predictor:
    artifacts: Path
    static: Path

    info = ModelInfo("a22", "A22", VERSION)

    @classmethod
    def from_environment(cls):
        root = Path(__file__).resolve().parents[2]
        return cls(
            Path(os.environ.get("A22_ARTIFACTS", root / "models" / "A22_INFERENCE.zip")).expanduser(),
            Path(os.environ.get("A22_STATIC", root / "data" / "static.npz")).expanduser(),
        )

    def availability(self) -> str | None:
        if not self.artifacts.exists():
            return "Inferencia A22 pendiente. Falta el paquete final de checkpoints."
        if not self.static.is_file():
            return "Inferencia A22 pendiente. Falta el archivo geográfico oficial static.npz."
        return None

    def predict(self, inputs: WeatherInputs) -> WRFPrediction:
        try:
            if not np.array_equal(inputs.latitudes, LATS) or not np.array_equal(inputs.longitudes, LONS):
                raise ValueError("Las coordenadas de entrada difieren de la grilla GFS de A22.")
            validate_coverage(inputs.source, inputs.source_times, inputs.target_times)
            artifacts = A22Artifacts(self.artifacts)
            geography = load_geography(self.static, artifacts)
            from .inferencia import A22Ensemble

            values = A22Ensemble(artifacts).predict(inputs.source, inputs.source_times, inputs.target_times)
            return WRFPrediction(values, geography["wrf_lats"], geography["wrf_lons"], tuple(inputs.target_times))
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, ImportError,
                zipfile.BadZipFile, pickle.UnpicklingError, EOFError) as exc:
            raise PredictionError(f"No se pudo ejecutar A22. {exc}") from exc
