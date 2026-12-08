"""Verificación offline real de A22, contrato del dashboard y serialización."""

import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import sys
import time
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import torch

from app.dashboard.controlador import query_forecast
from app.dashboard.infraestructura import LocalPaths
from app.modelo.adaptador_a22 import A22Predictor
from app.modelo.arquitecturas import make_model
from app.modelo.artefactos import A22Artifacts, sha256_file
from app.modelo.contrato import ARCHS, BRANCHES, FINAL_SEEDS, VARS
from app.modelo.inferencia import A22Ensemble
from app.modelo.preprocesamiento import prepare_inputs
from app.reproducibilidad import prediction_table, write_prediction_csv
from app.servicios_a22 import load_geography


def process_memory():
    if sys.platform != "win32":
        return {"peak_working_set_bytes": None, "measurement": "Windows working set unavailable"}
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
            )
        ]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return {"peak_working_set_bytes": counters.PeakWorkingSetSize,
            "working_set_bytes": counters.WorkingSetSize, "measurement": "Windows process working set"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "app/salidas/a22/gfs_a22.npz")
    parser.add_argument("--horas", type=int, default=24)
    parser.add_argument("--baseline-source", type=Path, help="Copia local original de inferencia.py para comparar la optimización")
    parser.add_argument("--reporte", type=Path, default=ROOT / "docs/evidence/A22/verification_final.json")
    args = parser.parse_args()
    if args.horas < 1:
        parser.error("El número de horas debe ser positivo.")
    torch.set_num_threads(2)
    predictor = A22Predictor.from_environment()
    before = sha256_file(args.cache)
    with np.load(args.cache, allow_pickle=False) as data:
        source, times = data["X"].astype(np.float32), data["times"].astype(str)
        has_provenance = "metadata" in data.files
    _, _, _, masks = prepare_inputs(source, times, times)
    targets = times[masks.all(axis=0)][:args.horas]
    if len(targets) != args.horas:
        parser.error("El archivo archivado no ofrece suficientes horas con contexto A22 completo.")
    report = {"mode": "offline_archived_gfs", "hours": len(targets), "device": "cpu",
              "audit_independent": False, "historical_792_parity_executed": False,
              "python": sys.version.split()[0], "torch": torch.__version__,
              "source_sha256": before, "source_has_provenance_metadata": has_provenance,
              "meteorological_accuracy_validated": False,
              "source_native_grid_and_cycle_independently_certified": False,
              "first_target_utc": str(targets[0]), "last_target_utc": str(targets[-1])}
    start = time.perf_counter()
    artifacts = A22Artifacts(predictor.artifacts)
    load_geography(predictor.static, artifacts)
    for branch in BRANCHES:
        for arch in ARCHS:
            for seed in FINAL_SEEDS:
                model = make_model(artifacts.stats[branch], artifacts.grid, artifacts.geo, branch, arch)
                artifacts.load_member(model, branch, arch, seed)
                del model
    report.update(checkpoints_loaded=20, strict_state_dict=True,
                  checkpoint_load_seconds=time.perf_counter() - start, signature=artifacts.signature)
    print("Carga real: 20/20 checkpoints, strict=True.", flush=True)
    captured = {}

    def timed_predict(ensemble, *inputs):
        ensemble.device = torch.device("cpu")
        started = time.perf_counter()
        captured.update(ensemble.predict_components(*inputs))
        report["inference_seconds"] = time.perf_counter() - started
        return captured["prediction"]

    start = time.perf_counter()
    with patch("app.dashboard.controlador.get_operational_inputs", return_value=(source, times, targets)), \
            patch.object(A22Ensemble, "predict", timed_predict), \
            patch("requests.sessions.Session.request", side_effect=AssertionError("Prueba offline: red bloqueada")):
        snapshot = query_forecast(len(targets), LocalPaths(args.cache), predictor)
    if snapshot.wrf is None:
        raise RuntimeError(snapshot.model_error)
    report["pipeline_seconds"] = time.perf_counter() - start
    values = snapshot.wrf.values
    report.update(shape=list(values.shape), dtype=str(values.dtype), finite=bool(np.isfinite(values).all()),
                  min_by_variable=dict(zip(VARS, values.min(axis=(0, 1, 2)).tolist())),
                  max_by_variable=dict(zip(VARS, values.max(axis=(0, 1, 2)).tolist())))
    print("Inferencia real:", values.shape, report["inference_seconds"], "s", flush=True)
    if args.baseline_source:
        module = types.ModuleType("app.modelo._baseline_original")
        module.__package__ = "app.modelo"
        exec(compile(args.baseline_source.read_text(encoding="utf-8"), "baseline_original", "exec"), module.__dict__)
        baseline = module.A22Ensemble(artifacts, device="cpu").predict_components(source, times, targets)
        errors = {key: np.abs(captured[key] - expected).max(axis=(0, 1, 2)).tolist()
                  for key, expected in baseline.items()}
        exact = all(np.array_equal(captured[key], expected) for key, expected in baseline.items())
        if not exact:
            raise ValueError(f"La optimización cambió los resultados: {errors}")
        report.update(optimization_parity_exact=True, optimization_max_abs=errors,
                      baseline_source_sha256=sha256_file(args.baseline_source))
    else:
        report["optimization_parity_exact"] = None
    table = prediction_table(values, targets)
    _, report["serialization"] = write_prediction_csv(table, ROOT / "app/salidas/a22/offline_forecast.csv")
    from streamlit.testing.v1 import AppTest
    with patch("app.dashboard.vista.query_forecast", return_value=snapshot), \
            patch("requests.sessions.Session.request", side_effect=AssertionError("Prueba offline: red bloqueada")):
        app = AppTest.from_file(ROOT / "streamlit_app.py", default_timeout=20).run()
        next(button for button in app.button if button.label == "Consultar pronóstico").click().run()
        if app.exception or len(app.get("plotly_chart")) != 6:
            raise RuntimeError("El dashboard no representa correctamente la salida real A22.")
    report.update(dashboard_apptest_passed=True, dashboard_plotly_charts=6,
                  archive_unchanged=before == sha256_file(args.cache))
    if not report["archive_unchanged"]:
        raise ValueError("La prueba modificó el archivo GFS archivado.")
    report["memory"] = process_memory()
    args.reporte.parent.mkdir(parents=True, exist_ok=True)
    args.reporte.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
