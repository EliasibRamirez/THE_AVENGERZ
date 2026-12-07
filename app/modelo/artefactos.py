"""Lectura del paquete oficial A22, directamente del ZIP o de una carpeta."""

import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np

from .contrato import (
    ALPHA_WIND, ARCHS, BRANCHES, EXPECTED_HASHES, FINAL_SEEDS, LAGS,
    SCREENING_SIGNATURE, VARS, VERSION, W15,
)

NORMALIZATION = "normalization_A22_FINAL.npz"
CONFIG = "config_A22_FINAL.json"
MANIFEST = "run_manifest_A22_FINAL.json"
STAT_SHAPES = {
    "cy": (24, 70, 35, 4), "cx": (24, 70, 35, 4),
    "ref": (24, 70, 35, 4), "slope": (70, 35, 4, 4),
    "scale": (4,), "mu": (4,), "sd": (4,), "clim_feat": (24, 70, 35, 4),
}
SPEC_KEYS = (
    "version", "screening_signature", "input_hashes", "final_seeds", "lags",
    "epochs", "batch", "lr", "weight_decay", "warmup_epochs", "loss_wind",
    "W15", "alpha_wind", "branches", "architectures",
)


def member_name(branch, arch, seed):
    return f"models/{branch}_{arch}_s{seed}.pt"


def sha256_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class ArtifactError(ValueError):
    """El paquete A22 falta o presenta inconsistencias."""


class A22Artifacts:
    def __init__(self, path):
        self.path = Path(path)
        self.prefix = ""
        if self.path.is_dir():
            if not (self.path / CONFIG).is_file() and (self.path / "A22_FINAL_REFIT").is_dir():
                self.path /= "A22_FINAL_REFIT"
            names = {p.relative_to(self.path).as_posix() for p in self.path.rglob("*") if p.is_file()}
        elif self.path.is_file() and self.path.suffix.lower() == ".zip":
            with zipfile.ZipFile(self.path) as archive:
                entries = archive.namelist()
            if len(entries) != len(set(entries)):
                raise ArtifactError("El ZIP tiene entradas duplicadas.")
            if f"A22_FINAL_REFIT/{CONFIG}" in entries:
                self.prefix = "A22_FINAL_REFIT/"
            names = {n[len(self.prefix):] for n in entries if n.startswith(self.prefix)}
        else:
            raise ArtifactError(f"No encuentro los artefactos A22 en {self.path}. Indica el ZIP final o su carpeta.")

        checkpoints = {member_name(b, a, s) for b in BRANCHES for a in ARCHS for s in FINAL_SEEDS}
        missing = ({CONFIG, MANIFEST, NORMALIZATION} | checkpoints) - names
        if missing:
            raise ArtifactError(f"Paquete A22 incompleto. Faltan: {', '.join(sorted(missing))}")
        unexpected = {n for n in names if n.startswith("models/") and n.endswith(".pt")} - checkpoints
        if unexpected:
            raise ArtifactError(f"Checkpoints adicionales en el paquete A22: {', '.join(sorted(unexpected))}")

        self.config = json.loads(self.read(CONFIG))
        manifest = json.loads(self.read(MANIFEST))
        self.signature = self.config.get("signature")
        spec = {key: self.config.get(key) for key in SPEC_KEYS}
        digest = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
        expected = {
            "status": "completed", "version": VERSION, "screening_signature": SCREENING_SIGNATURE,
            "input_hashes": EXPECTED_HASHES, "final_seeds": FINAL_SEEDS, "lags": LAGS,
            "branches": BRANCHES, "architectures": ARCHS, "W15": W15.tolist(),
            "alpha_wind": ALPHA_WIND.tolist(),
        }
        if self.signature != digest or any(self.config.get(k) != v for k, v in expected.items()):
            raise ArtifactError("La configuración no corresponde al refit A22 congelado.")
        if (manifest.get("signature") != self.signature or manifest.get("version") != VERSION
                or manifest.get("members_expected") != 20 or manifest.get("members_completed") != 20):
            raise ArtifactError("El manifiesto A22 no confirma los 20 miembros del refit.")

        with np.load(io.BytesIO(self.read(NORMALIZATION)), allow_pickle=False) as arrays:
            for name, value in (
                ("lags", LAGS), ("variables", VARS), ("W15", W15), ("alpha_wind", ALPHA_WIND),
            ):
                if not np.array_equal(arrays[name], value):
                    raise ArtifactError(f"Valor inesperado en normalización A22: {name}")
            self.grid = self._array(arrays, "grid", (70, 35, 2))
            self.geo = self._array(arrays, "geo", (11, 70, 35))
            self.geo_mu = self._array(arrays, "geo_mu", (11, 1, 1))
            self.geo_sd = self._array(arrays, "geo_sd", (11, 1, 1))
            self.stats = {
                branch: {k: self._array(arrays, f"{branch}_{k}", shape) for k, shape in STAT_SHAPES.items()}
                for branch in BRANCHES
            }
        if any(np.any(s[key] <= 0) for s in self.stats.values() for key in ("sd", "scale")):
            raise ArtifactError("Normalizadores A22 con escala inválida.")

    def read(self, name):
        if self.path.is_dir():
            return (self.path / name).read_bytes()
        with zipfile.ZipFile(self.path) as archive:
            return archive.read(self.prefix + name)

    @staticmethod
    def _array(arrays, name, shape):
        arr = arrays[name]
        if arr.shape != shape or arr.dtype != np.float32 or not np.isfinite(arr).all():
            raise ArtifactError(f"Forma, tipo o valores inválidos en normalización A22: {name}")
        return arr

    def load_member(self, model, branch, arch, seed):
        import torch

        name = member_name(branch, arch, seed)
        checkpoint = torch.load(io.BytesIO(self.read(name)), map_location="cpu", weights_only=True)
        metadata = {"signature": self.signature, "branch": branch, "arch": arch, "seed": seed}
        if any(checkpoint.get(k) != v for k, v in metadata.items()):
            raise ArtifactError(f"Firma o identificación incorrecta en {name}.")
        state = checkpoint["state_dict"]
        for key in ("grid", "geo", "cy", "cx", "slope", "scale", "clim_feat"):
            if key not in state or not torch.equal(state[key], getattr(model, key)):
                raise ArtifactError(f"El buffer {key} de {name} difiere de la normalización A22.")
        model.load_state_dict(state, strict=True)
