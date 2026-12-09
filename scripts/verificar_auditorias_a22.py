"""Verifica por separado las dos auditorías históricas sin volver a entrenar o inferir.

Lee datos privados y publica únicamente hashes y métricas agregadas. La coincidencia
numérica del CSV y la identidad de sus bytes son comprobaciones distintas.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import torch

from app.modelo.arquitecturas import make_model
from app.modelo.artefactos import A22Artifacts, sha256_file
from app.modelo.contrato import ARCHS, BRANCHES, EXPECTED_HASHES, FINAL_SEEDS, VARS
from app.reproducibilidad import prediction_table
from app.servicios_a22 import load_geography


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(data, audits, artifact_path):
    hashes = {name: sha256_file(data / name) for name in EXPECTED_HASHES}
    require(hashes == EXPECTED_HASHES, "Los datos no coinciden con los hashes oficiales.")
    manifest = json.loads((ROOT / "models/A22_CHECKPOINTS_SHA256.json").read_text(encoding="utf-8"))
    require(sha256_file(artifact_path) == manifest["original_zip_sha256"], "ZIP original incorrecto.")
    artifacts = A22Artifacts(artifact_path)
    load_geography(data / "static.npz", artifacts)
    for name, expected in manifest["files"].items():
        require(hashlib.sha256(artifacts.read(name)).hexdigest() == expected, f"Hash incorrecto: {name}")
    torch.set_num_threads(2)
    loaded = 0
    for branch in BRANCHES:
        for arch in ARCHS:
            for seed in FINAL_SEEDS:
                model = make_model(artifacts.stats[branch], artifacts.grid, artifacts.geo, branch, arch)
                artifacts.load_member(model, branch, arch, seed)
                loaded += 1
                del model

    sample = pd.read_csv(data / "sample_submission.csv", dtype={"id": str})
    original_bytes = artifacts.read("submission_A22_FINAL.csv")
    original = pd.read_csv(io.BytesIO(original_bytes), dtype={"id": str})
    require(list(sample.columns) == ["id", *VARS] and len(sample) == 646800, "Sample inesperado.")
    require(sample.id.is_unique and sample.id.equals(original.id), "Orden de IDs del original incorrecto.")
    with np.load(data / "test.npz", allow_pickle=False) as test:
        times = np.sort(test["times"].astype(str))
    require(len(times) == len(np.unique(times)) == 792, "Tiempos oficiales inválidos.")
    with np.load(io.BytesIO(artifacts.read("test_predictions_A22_FINAL.npz")), allow_pickle=False) as ref:
        require(np.array_equal(ref["times"].astype(str), times), "Referencia fuera del tiempo oficial.")
        references = {key: ref[key] for key in ("core", "wind", "prediction")}

    results = []
    for label, suffix in [("original", ""), ("redondeo_corregido", " (1)")]:
        names = {"decision": f"decision_A22_AUDIT{suffix}.json",
                 "tensors": f"reproduced_A22{suffix}.npz",
                 "parity": f"parity_A22{suffix}.csv",
                 "submission": f"submission_A22_REPRODUCED{suffix}.csv"}
        decision = json.loads((audits / names["decision"]).read_text(encoding="utf-8"))
        require(decision["signature"] == artifacts.signature and decision["hours"] == 792
                and decision["members"] == 20, f"Identidad de auditoría inválida: {label}")
        require(decision["atol"] == 1e-4 and decision["rtol"] == 1e-6, "Tolerancias inesperadas.")
        reported = pd.read_csv(audits / names["parity"])
        metrics = []
        with np.load(audits / names["tensors"], allow_pickle=False) as actual:
            require(np.array_equal(actual["times"].astype(str), times), f"Timestamps incorrectos: {label}")
            require(actual["variables"].tolist() == VARS, f"Variables incorrectas: {label}")
            for key, expected in references.items():
                pred = actual[key]
                require(pred.shape == expected.shape == (792, 70, 35, 4), "Forma tensorial incorrecta.")
                require(pred.dtype == np.float32 and np.isfinite(pred).all()
                        and np.isfinite(expected).all(), "Tensor no finito o dtype incorrecto.")
                error = np.abs(pred.astype(np.float64) - expected.astype(np.float64))
                for k, variable in enumerate(VARS):
                    maximum = float(error[..., k].max())
                    rmse = float(np.sqrt(np.mean(error[..., k] ** 2)))
                    passed = bool(np.all(error[..., k] <= 1e-4 + 1e-6 * np.abs(expected[..., k])))
                    row = reported[(reported.component == key) & (reported.variable == variable)]
                    require(len(row) == 1 and np.isclose(row.iloc[0].max_abs, maximum, rtol=1e-9, atol=1e-12)
                            and np.isclose(row.iloc[0].rmse, rmse, rtol=1e-9, atol=1e-12)
                            and bool(row.iloc[0].pass_parity) == passed, "Tabla de paridad contradictoria.")
                    require(passed, f"Paridad fallida: {label}/{key}/{variable}")
                    metrics.append(dict(component=key, variable=variable, max_abs=maximum, rmse=rmse))
            table = prediction_table(actual["prediction"], times, sample)
        require(bool(decision["parity_passed"]), "La decisión no aprueba la paridad.")
        csv_bytes = (audits / names["submission"]).read_bytes()
        digest = hashlib.sha256(csv_bytes).hexdigest()
        require(digest == decision["submission_sha256"], "El CSV no corresponde a su propia decisión.")
        saved = pd.read_csv(io.BytesIO(csv_bytes), dtype={"id": str})
        require(list(saved.columns) == ["id", *VARS] and saved.id.equals(sample.id), "IDs del CSV incorrectos.")
        values = saved[VARS].to_numpy(dtype=np.float64)
        expected_csv = original[VARS].to_numpy(dtype=np.float64)
        require(np.isfinite(values).all(), "CSV no finito.")
        differences = np.abs(values - expected_csv).max(axis=0)
        numeric_equal = bool(np.array_equal(values, expected_csv))
        require(numeric_equal == bool(decision["csv_exact_match"]), "Decisión CSV contradictoria.")
        # Los notebooks calcularon sus métricas ANTES de escribir el CSV. El
        # primero mantuvo float32; su representación binaria no es el decimal leído.
        tensor_values = table[VARS].to_numpy()
        in_memory = np.round(tensor_values if label == "original" else tensor_values.astype(np.float64), 3)
        pre_save_differences = np.abs(in_memory - expected_csv).max(axis=0)
        require(np.allclose(pre_save_differences, [decision["csv_max_abs_by_variable"][v] for v in VARS],
                            atol=1e-12, rtol=1e-9), "Métricas previas a escritura contradicen su decisión.")
        # Esta comprobación usa el sample oficial: orden temporal y orientación fila/columna.
        rounded64 = np.round(table[VARS].to_numpy(dtype=np.float64), 3)
        corrected_rounding = bool(np.array_equal(values, rounded64))
        if label == "redondeo_corregido":
            require(corrected_rounding and numeric_equal, "La segunda auditoría no reproduce el redondeo corregido.")
        results.append(dict(label=label, files={key: dict(name=name, sha256=sha256_file(audits / name))
                                               for key, name in names.items()},
                            recorded_device=decision["device"], recorded_seconds=decision["seconds"],
                            hours=792, tensor_metrics=metrics, parity_passed=True, rows=len(saved),
                            official_sample_order_verified=True, spatial_indexing_verified=True,
                            csv_numeric_equal=numeric_equal, csv_bytes_equal=csv_bytes == original_bytes,
                            csv_max_abs_by_variable=dict(zip(VARS, differences.tolist())),
                            decision_pre_save_max_abs_by_variable=dict(zip(VARS, pre_save_differences.tolist())),
                            corrected_float64_rounding=corrected_rounding))
    return dict(verified_at=datetime.now(timezone.utc).isoformat(), status="PASS",
                verification="existing_historical_outputs_against_original_reference_and_official_inputs",
                new_historical_inference=False, retrained=False, audit_independent=False,
                official_hashes=hashes, signature=artifacts.signature,
                original_zip_sha256=manifest["original_zip_sha256"],
                original_submission_sha256=hashlib.sha256(original_bytes).hexdigest(),
                checkpoints_loaded_strictly=loaded, original_files_hashed=len(manifest["files"]),
                test_time_first=str(times[0]), test_time_last=str(times[-1]), audits=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--datos", type=Path, required=True)
    parser.add_argument("--auditorias", type=Path, required=True)
    parser.add_argument("--artefactos", type=Path, required=True)
    parser.add_argument("--reporte", type=Path, default=ROOT / "docs/evidence/A22/closure_historical.json")
    args = parser.parse_args()
    report = verify(args.datos, args.auditorias, args.artefactos)
    args.reporte.parent.mkdir(parents=True, exist_ok=True)
    args.reporte.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PASS: dos auditorías separadas, 792 horas, 20 checkpoints, sample oficial y hashes verificados.")
    for audit in report["audits"]:
        print(audit["label"], "CSV numérico:", audit["csv_numeric_equal"], "bytes:", audit["csv_bytes_equal"])


if __name__ == "__main__":
    main()
