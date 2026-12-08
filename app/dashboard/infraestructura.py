"""Ruta local del caché operativo del dashboard."""

from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class LocalPaths:
    cache: Path = ROOT / "app" / "salidas" / "a22" / "gfs_a22.npz"
