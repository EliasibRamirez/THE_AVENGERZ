"""Rutas locales de los artefactos y del caché operativo."""

from dataclasses import dataclass
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PACKAGE_NAME = "A22_FINAL_REFIT_RESULTADOS.zip"


@dataclass(frozen=True)
class LocalPaths:
    artifacts: Path
    static: Path
    cache: Path

    @classmethod
    def from_environment(cls):
        return cls(
            Path(os.environ.get("A22_ARTIFACTS", ROOT / "models" / PACKAGE_NAME)).expanduser(),
            Path(os.environ.get("A22_STATIC", ROOT / "data" / "static.npz")).expanduser(),
            ROOT / "app" / "salidas" / "a22" / "gfs_a22.npz",
        )
