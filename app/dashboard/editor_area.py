"""Montaje y validación del editor geográfico, aislado de los datos del modelo."""

from pathlib import Path

import streamlit as st

from .geografia import grid_geometry


def edit_area(grid, current, limits, minimum_step, position, topographic):
    directory = Path(__file__).parent
    component = st.components.v2.component(
        "avengerz_area_editor",
        html="""<div class="av-editor-map" aria-label="Mapa para editar el área"></div>
<p class="av-editor-status" role="status">Cargando el editor cartográfico…</p>
<button class="av-editor-apply" type="button" disabled>Aplicar selección</button>""",
        css=(directory / "editor_area.css").read_text(encoding="utf-8"),
        js=(directory / "editor_area.mjs").read_text(encoding="utf-8"),
    )
    result = component(
        key="av_area_editor",
        data={
            "bounds": current.coordinates(), "edit_id": st.session_state.av_area_edit_id,
            "domain": limits.coordinates(), "step": minimum_step, "position": position,
            "geometry": grid_geometry(tuple(grid.latitudes), tuple(grid.longitudes)),
            "topographic": topographic,
        },
        on_apply_change=lambda: None,
    )
    return result.apply
