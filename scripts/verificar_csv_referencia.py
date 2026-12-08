"""Reproduce sólo la serialización de la referencia congelada; no ejecuta inferencia."""

import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from app.modelo.artefactos import A22Artifacts, sha256_file
from app.modelo.contrato import VARS
from app.reproducibilidad import prediction_table, write_prediction_csv


def main():
    path = ROOT / "models/A22_FINAL_REFIT_RESULTADOS.zip"
    expected = (ROOT / "models/A22_FINAL_REFIT_SHA256.txt").read_text().split()[0]
    if sha256_file(path) != expected:
        raise ValueError("El paquete original no coincide con su hash.")
    artifacts = A22Artifacts(path)
    official_bytes = artifacts.read("submission_A22_FINAL.csv")
    official = pd.read_csv(io.BytesIO(official_bytes), dtype={"id": str})
    with np.load(io.BytesIO(artifacts.read("test_predictions_A22_FINAL.npz")), allow_pickle=False) as reference:
        table = prediction_table(reference["prediction"], reference["times"], official[["id"]])
    output = ROOT / "app/salidas/a22/reference_csv.csv"
    saved, serialization = write_prediction_csv(table, output)
    error = np.abs(saved[VARS].to_numpy(dtype=np.float64) - official[VARS].to_numpy(dtype=np.float64)).max(axis=0)
    if not saved["id"].equals(official["id"]):
        raise ValueError("Los IDs no coinciden con los del CSV del paquete.")
    report = {"mode": "serialization_from_frozen_reference_not_new_inference",
              "ids_source": "original_submission_in_private_package", "official_sample_provided": False,
              "historical_792_inference_executed": False, "audit_independent": False,
              "csv_exact_match": output.read_bytes() == official_bytes,
              "max_abs_by_variable": dict(zip(VARS, error.tolist())), **serialization}
    destination = ROOT / "docs/evidence/A22/reference_csv_verification.json"
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
