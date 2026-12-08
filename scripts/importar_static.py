"""Instala una copia de static.npz obtenida con acceso autorizado y verifica su hash."""

import argparse
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.modelo.artefactos import sha256_file
from app.modelo.contrato import EXPECTED_HASHES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", type=Path, required=True)
    args = parser.parse_args()
    expected = EXPECTED_HASHES["static.npz"]
    if sha256_file(args.origen) != expected:
        parser.error("El archivo no coincide con el static.npz oficial de A22.")
    destination = ROOT / "data/static.npz"
    if destination.exists():
        if sha256_file(destination) != expected:
            parser.error("Existe un static.npz diferente. Se conserva sin sobrescribirlo.")
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(args.origen, destination)
    print("data/static.npz verificado; se mantiene excluido de Git.")


if __name__ == "__main__":
    main()
