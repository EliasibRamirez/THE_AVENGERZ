"""Comparación local con el primer lote de 24 horas del test oficial de A22."""

import argparse
import io
from pathlib import Path

import numpy as np
import torch

from .modelo.artefactos import A22Artifacts, sha256_file
from .modelo.contrato import EXPECTED_HASHES, PRED_BATCH, VARS
from .servicios_a22 import load_geography


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artefactos", required=True)
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--device", choices=("cpu", "cuda"))
    parser.add_argument("--atol", type=float, default=1e-4)
    parser.add_argument("--rtol", type=float, default=1e-6)
    args = parser.parse_args()
    if not all(np.isfinite(v) and v >= 0 for v in (args.atol, args.rtol)):
        parser.error("Las tolerancias deben ser finitas y no negativas.")
    print("Paridad numérica A22: NO VERIFICADA hasta completar esta comparación.", flush=True)
    artifacts = A22Artifacts(args.artefactos)
    load_geography(args.data / "static.npz", artifacts)
    inputs = {}
    for name in ("train.npz", "test.npz"):
        path = args.data / name
        if sha256_file(path) != EXPECTED_HASHES[name]:
            parser.error(f"Hash inesperado para {path}.")
        with np.load(path, allow_pickle=False) as arrays:
            inputs[name] = arrays["X"].astype(np.float32), arrays["times"].astype(str)
    train, train_times = inputs["train.npz"]
    test, test_times = inputs["test.npz"]
    source = np.concatenate([train, test])
    times = np.concatenate([train_times, test_times])
    order = np.argsort(times)
    targets = np.sort(test_times)[:PRED_BATCH]

    from .modelo.inferencia import A22Ensemble

    torch.set_num_threads(2)
    ensemble = A22Ensemble(artifacts, args.device)
    with np.load(io.BytesIO(artifacts.read("test_predictions_A22_FINAL.npz")), allow_pickle=False) as ref:
        if not np.array_equal(ref["times"].astype(str), np.sort(test_times)):
            parser.error("Los timestamps de la referencia A22 difieren del test oficial.")
        actual = ensemble.predict_components(source[order], times[order], targets)
        failed = []
        for key, prediction in actual.items():
            expected = ref[key][:PRED_BATCH]
            if expected.shape != prediction.shape or not np.isfinite(expected).all():
                parser.error(f"Referencia inválida para {key}.")
            error = dict(zip(VARS, np.abs(prediction - expected).max(axis=(0, 1, 2)).tolist()))
            print(f"{key} · error absoluto máximo: {error}")
            if not np.allclose(prediction, expected, atol=args.atol, rtol=args.rtol):
                failed.append(key)
        if failed:
            parser.exit(1, f"Paridad NO VERIFICADA. Fuera de tolerancia: {', '.join(failed)}.\n")
    print(f"Paridad verificada para {len(targets)} horas en {ensemble.device} "
          f"(atol={args.atol}, rtol={args.rtol}).")


if __name__ == "__main__":
    main()
