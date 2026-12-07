"""Entrada de producto para pronóstico WRF y visualización de heladas."""

import argparse
from pathlib import Path
import zipfile

import numpy as np

from .ejemplo_producto import a_hora_lima, guardar_mapa
from .modelo.artefactos import A22Artifacts
from .servicios_a22 import forecast_frost, load_geography


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artefactos", required=True, help="ZIP final A22 o carpeta descomprimida")
    parser.add_argument("--static", default="data/static.npz")
    parser.add_argument("--horas", default=24, type=int)
    parser.add_argument("--device", choices=("cpu", "cuda"))
    parser.add_argument("--salida", type=Path, default=Path("app/salidas/a22"))
    args = parser.parse_args()
    try:
        artifacts = A22Artifacts(args.artefactos)
        static = load_geography(args.static, artifacts)
        from .modelo.inferencia import A22Ensemble

        result = forecast_frost(A22Ensemble(artifacts, args.device), args.horas, args.salida / "gfs_a22.npz")
        start, end = (a_hora_lima(result["times"][i]) for i in (0, -1))
        args.salida.mkdir(parents=True, exist_ok=True)
        guardar_mapa(
            result["tmin_c"], result["frost"], static,
            f"A22 · Riesgo de heladas · {start} a {end} (Lima)", args.salida / "alerta_heladas.png",
        )
        np.savez_compressed(
            args.salida / "pronostico_wrf.npz", **result,
            wrf_lats=static["wrf_lats"], wrf_lons=static["wrf_lons"],
        )
    except (OSError, ValueError, RuntimeError, ImportError, KeyError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Error A22: {exc}\n")
    print(f"Pronóstico Open-Meteo GFS · A22 · {start} a {end} (Lima)")
    print(f"Mínima del dominio: {result['tmin_c'].min():.1f} °C")
    print(f"Celdas bajo 0 °C: {result['frost'].mean():.1%}")
    print(f"Mapa y tensores WRF: {args.salida}")


if __name__ == "__main__":
    main()
