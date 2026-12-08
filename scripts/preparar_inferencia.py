"""Crea una distribución A22 de inferencia sin alterar el paquete original."""

import argparse
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SHA256 = "2ef30e44a3a1d4f9e877d8cd902331cd93a28b795d14a16fff6fe39ab388b07c"
SEEDS = (123, 1132, 2141, 3150, 4159)
REQUIRED = ["config_A22_FINAL.json", "run_manifest_A22_FINAL.json", "normalization_A22_FINAL.npz"] + [
    f"models/{branch}_{arch}_s{seed}.pt"
    for branch in ("core", "wind") for arch in ("UNet", "FNO") for seed in SEEDS
]


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or digest(source) != ORIGINAL_SHA256:
        raise ValueError("Se requiere el ZIP original intacto y un destino diferente.")
    if destination.exists():
        raise FileExistsError(f"El destino ya existe: {destination.name}; no se sobrescribe.")
    prefix = "A22_FINAL_REFIT/"
    hashes = {}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as output:
        for name in REQUIRED:
            payload = original.read(prefix + name)
            hashes[name] = hashlib.sha256(payload).hexdigest()
            entry = zipfile.ZipInfo(prefix + name, date_time=(2026, 12, 8, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            output.writestr(entry, payload)
    with zipfile.ZipFile(destination) as output:
        if set(output.namelist()) != {prefix + name for name in REQUIRED}:
            raise ValueError("El paquete de inferencia tiene contenido inesperado.")
        for name, expected in hashes.items():
            if hashlib.sha256(output.read(prefix + name)).hexdigest() != expected:
                raise ValueError(f"El contenido de {name} cambió durante el empaquetado.")
    if digest(source) != ORIGINAL_SHA256:
        raise ValueError("El paquete original cambió.")
    (destination.parent / "A22_CHECKPOINTS_SHA256.json").write_text(
        json.dumps({"original_zip_sha256": ORIGINAL_SHA256, "files": hashes}, indent=2) + "\n", encoding="utf-8",
    )
    package_hash = digest(destination)
    (destination.parent / "A22_INFERENCE_SHA256.txt").write_text(
        f"{package_hash}  {destination.name}\n", encoding="utf-8",
    )
    return {"filename": destination.name, "bytes": destination.stat().st_size,
            "sha256": package_hash, "entries": len(hashes), "checkpoints": 20}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", type=Path, default=ROOT / "models/A22_FINAL_REFIT_RESULTADOS.zip")
    parser.add_argument("--salida", type=Path, default=ROOT / "models/A22_INFERENCE.zip")
    args = parser.parse_args()
    print(json.dumps(build(args.origen, args.salida), indent=2))


if __name__ == "__main__":
    main()
