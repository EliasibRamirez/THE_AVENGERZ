"""Diagnóstico local de THE AVENGERZ sin cargar pesos ni ejecutar el dashboard."""

import argparse
import importlib.metadata
import importlib.util
import os
from pathlib import Path
import shutil
import struct
import sys
import sysconfig
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DASHBOARD = ("streamlit", "plotly", "numpy", "pandas", "requests", "tzdata")
MODELO = ("torch", "matplotlib")
PERFILES = {
    "dashboard": DASHBOARD,
    "modelo": DASHBOARD + MODELO,
    "desarrollo": DASHBOARD + MODELO,
    "entrenamiento": ("numpy", "pandas", *MODELO, "jupyterlab"),
}
PAQUETES = (*DASHBOARD, *MODELO, "pip", "jupyterlab")


def informar_paquete(nombre, problemas, obligatorio):
    try:
        version = importlib.metadata.version(nombre)
    except importlib.metadata.PackageNotFoundError:
        version = None
    spec = importlib.util.find_spec(nombre)
    origen = spec.origin if spec else None
    print(f"  {nombre}: {version or 'sin metadatos'} | {origen or 'sin módulo'}")
    if obligatorio:
        if not version or not origen:
            problemas.append(f"Falta {nombre} o su módulo no se puede localizar.")
        elif not Path(origen).resolve().is_relative_to(Path(sys.prefix).resolve()):
            problemas.append(f"{nombre} se resuelve fuera de sys.prefix.")


def informar_artefactos(problemas, validar_modelo):
    """Comprueba las rutas y, en perfiles de modelo, deserializa los 20 miembros."""
    artefactos = Path(
        os.environ.get("A22_ARTIFACTS", ROOT / "models" / "A22_INFERENCE.zip")
    ).expanduser().resolve()
    estatico = Path(os.environ.get("A22_STATIC", ROOT / "data" / "static.npz")).expanduser().resolve()
    paquete_disponible = artefactos.is_dir() or (artefactos.is_file() and artefactos.suffix.lower() == ".zip")
    print("Archivos A22:")
    print(f"  A22_ARTIFACTS: {'disponible' if paquete_disponible else 'ausente o tipo inesperado'} | {artefactos}")
    print(f"  A22_STATIC: {'disponible' if estatico.is_file() else 'ausente'} | {estatico}")
    if not validar_modelo:
        return
    if not paquete_disponible:
        problemas.append("Falta el paquete A22 Final Refit.")
        return
    if not estatico.is_file():
        problemas.append("Falta data/static.npz.")
        return
    try:
        from app.modelo.artefactos import A22Artifacts
        from app.modelo.arquitecturas import make_model
        from app.modelo.contrato import ARCHS, BRANCHES, FINAL_SEEDS
        from app.servicios_a22 import load_geography

        artifacts = A22Artifacts(artefactos)
        load_geography(estatico, artifacts)
        for branch in BRANCHES:
            for arch in ARCHS:
                for seed in FINAL_SEEDS:
                    model = make_model(artifacts.stats[branch], artifacts.grid, artifacts.geo, branch, arch)
                    artifacts.load_member(model, branch, arch, seed)
                    del model
        print("  A22: configuración, manifiesto, normalización, geografía y 20/20 checkpoints válidos.")
    except Exception as exc:
        problemas.append(f"No se pudo validar el paquete A22 completo: {type(exc).__name__}: {exc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--perfil", choices=PERFILES, default="dashboard")
    args = parser.parse_args()
    bits = struct.calcsize("P") * 8
    plataforma = sysconfig.get_platform()
    entorno_virtual = sys.prefix != sys.base_prefix
    problemas = []

    print(f"Perfil: {args.perfil}")
    print(f"Intérprete: {sys.executable}")
    print(f"Versión: {sys.version}")
    print(f"Arquitectura: {bits} bits | {plataforma} | {sys.implementation.name}")
    print(f"Entorno virtual: {'sí' if entorno_virtual else 'no'}")
    print(f"sys.prefix: {sys.prefix}")
    print(f"sys.base_prefix: {sys.base_prefix}")
    print(f"Python ignora PYTHONPATH: {'sí' if sys.flags.ignore_environment else 'no'}")
    print("sys.path:")
    for ruta in sys.path:
        print(f"  {ruta or str(Path.cwd())}")

    if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 14) or plataforma != "win-amd64":
        problemas.append("La entrega verificada utiliza CPython 3.14 x64 para Windows.")
    if not entorno_virtual:
        problemas.append("Ejecuta el diagnóstico con el Python del entorno de entrega.")

    print("Paquetes (versión y origen de importación):")
    for nombre in PAQUETES:
        informar_paquete(nombre, problemas, nombre in PERFILES[args.perfil])
    if args.perfil != "entrenamiento":
        try:
            ZoneInfo("America/Lima")
        except ZoneInfoNotFoundError:
            problemas.append("No se pudo resolver America/Lima con zoneinfo.")

    informar_artefactos(problemas, args.perfil in {"modelo", "desarrollo"})
    if args.perfil == "desarrollo":
        print(f"Node.js en PATH: {shutil.which('node') or 'ausente'}")
    for problema in problemas:
        print(f"Revisar: {problema}")
    return 1 if problemas else 0


if __name__ == "__main__":
    raise SystemExit(main())
