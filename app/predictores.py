"""Selección del adaptador configurado para el producto."""

from collections.abc import Callable
import os

from .prediccion import Predictor


def create_a22() -> Predictor:
    from .modelo.adaptador_a22 import A22Predictor

    return A22Predictor.from_environment()


PREDICTORS: dict[str, Callable[[], Predictor]] = {"a22": create_a22}


def select_predictor() -> tuple[Predictor | None, str | None]:
    key = os.environ.get("AVENGERZ_MODEL", "a22").strip().lower()
    factory = PREDICTORS.get(key)
    if factory is None:
        available = ", ".join(sorted(PREDICTORS))
        return None, f"Modelo no implementado: {key or '(vacío)'}. Modelos disponibles: {available}."
    return factory(), None
