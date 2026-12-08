"""Dashboard Streamlit de inteligencia meteorológica agrícola."""

from datetime import datetime, timezone
from html import escape
from pathlib import Path
from uuid import uuid4

import numpy as np
import streamlit as st

from ..gfs_forecast import LATS, LONS
from ..predictores import select_predictor
from .controlador import query_forecast
from .editor_area import edit_area
from .geografia import default_area, domain, validate_area
from .graficos import TEMPERATURE_SCALE, field_scale, format_hour, map_figure, weather_series
from .infraestructura import LocalPaths
from .modelo import ForecastGrid, LOCATIONS, VARIABLES, displayed_temperature, frost_peak, temperature_mask


CSS = Path(__file__).with_name("estilos.css")
PLOT_CONFIG = {"displaylogo": False, "scrollZoom": True}
TEMPERATURE_KEYS = ("av_temperature_min", "av_temperature_max")


def plot(fig, key):
    st.plotly_chart(fig, key=key, width="stretch", theme=None, config=PLOT_CONFIG)


def stale(snapshot):
    return (datetime.now(timezone.utc) - snapshot.updated_at).total_seconds() >= 3600


def header(snapshot, location, failed, model_name, model_error):
    if failed:
        gfs, variant = "Consulta GFS fallida", "issue"
    elif snapshot is None:
        gfs, variant = "GFS por consultar", "wait"
    else:
        gfs, variant = ("GFS por actualizar", "wait") if stale(snapshot) else ("GFS disponible", "live")
    ready = snapshot is not None and snapshot.wrf is not None
    state = "disponible" if ready else ("no disponible" if model_error else "pendiente")
    model = f"WRF / {model_name} {state}"
    update_text = f" · Descarga GFS {format_hour(snapshot.updated_at)} Lima" if snapshot is not None else ""
    st.html(f"""
<header class="av-heading">
  <div><h1>Pronóstico agrícola</h1><p>Inteligencia meteorológica para la agricultura de montaña</p>
  <p><strong>{escape(location)}</strong>{update_text}</p></div>
  <div class="av-status"><span class="av-chip {variant}">{gfs}</span>
  <span class="av-chip {'live' if ready else 'wait'}">{escape(model)}</span></div>
</header>""")


def controls():
    with st.sidebar:
        st.html("""<div class="av-logo"><span class="av-mark" aria-hidden="true">AV</span>
        <div><strong>THE AVENGERZ</strong><small>Cordillera Blanca, Perú</small></div></div>""")
        location = st.selectbox("Ubicación", [*LOCATIONS, "Coordenadas"])
        if location == "Coordenadas":
            position = (
                st.number_input("Latitud", float(LATS.min()), float(LATS.max()), -9.53, 0.01, format="%.4f"),
                st.number_input("Longitud", float(LONS.min()), float(LONS.max()), -77.53, 0.01, format="%.4f"),
            )
        else:
            position = LOCATIONS[location]
            st.caption(f"{position[0]:.2f}° lat · {position[1]:.2f}° lon")
        horizon = st.selectbox("Horizonte solicitado", [6, 12, 24, 48], index=2,
                               format_func=lambda n: f"{n} horas")
        submit = st.button("Consultar pronóstico", type="primary", width="stretch")
        st.caption("Fuente operativa · Open-Meteo / GFS Global\n\nHora local de Lima (UTC−5)")
    return location, position, horizon, submit


def section(title, subtitle=None):
    detail = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    st.html(f'<div class="av-section"><h2>{escape(title)}</h2>{detail}</div>')


def metrics(summary=None, descriptions=None, risk_state="pending"):
    values = summary or ("—", "—", "—", "—")
    descriptions = descriptions or (None,) * 4
    labels = ("🌡 Temperatura mínima", "◷ Hora de mínima", "❄ Riesgo de helada", "◫ Cobertura del pronóstico")
    with st.container(key="av_summary"):
        for index, (column, label, value, detail) in enumerate(zip(st.columns(4), labels, values, descriptions)):
            with column:
                if index == 2:
                    with st.container(key=f"av_risk_{risk_state}"):
                        st.metric(label, value, border=True, delta=detail, delta_color="off", delta_arrow="off")
                else:
                    st.metric(label, value, border=True, delta=detail, delta_color="off", delta_arrow="off")


def site_panel(location, grid, position, cell=None, index=None, stamp=None):
    entries = [("Ubicación", f"{position[0]:.3f}° lat · {position[1]:.3f}° lon")]
    if cell is not None:
        row, col = cell
        entries += [
            ("Centro de celda", f"{grid.latitudes[row]:.3f}° lat · {grid.longitudes[col]:.3f}° lon"),
            ("Temperatura", f"{grid.field('T')[index, row, col]:.1f} °C"),
            ("Humedad relativa", f"{grid.field('RH')[index, row, col]:.0f} %"),
            ("Viento U", f"{grid.field('U')[index, row, col]:+.1f} m/s"),
            ("Viento V", f"{grid.field('V')[index, row, col]:+.1f} m/s"),
        ]
    context = f"{grid.label} · {format_hour(stamp)} Lima" if stamp else "Carga un pronóstico para ver las condiciones."
    if stamp and cell is None:
        context += " Ubicación fuera de cobertura."
    rows = "".join(f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for label, value in entries)
    st.html(f'<aside class="av-site"><h3>{escape(location)}</h3><p>{escape(context)}</p><dl>{rows}</dl></aside>')


def map_key():
    st.html("""<div class="av-mapkey"><span style="--av-dot:#ffe08a">Ubicación seleccionada</span>
      <span style="--av-dot:#f1faff">Localidades de referencia</span>
      <span style="--av-dot:#68ddf7">Dominio meteorológico</span>
      <span style="--av-dot:#83f0c8">Área de análisis</span></div>""")


def reset_temperature(bounds):
    for key, value in zip(TEMPERATURE_KEYS, bounds):
        st.session_state[key] = value


def temperature_bounds(temperatures):
    return tuple(float(v) for v in displayed_temperature([temperatures.min(), temperatures.max()]))


def filter_temperature(field, bounds, geographic):
    for key, bound in zip(TEMPERATURE_KEYS, bounds):
        st.session_state.setdefault(key, bound)
    minimum_col, maximum_col, reset_col = st.columns([1, 1, 1], vertical_alignment="bottom")
    minimum = minimum_col.number_input(
        "Temperatura mínima (°C)", min_value=bounds[0], max_value=bounds[1],
        value=None, step=0.1, format="%.1f", key=TEMPERATURE_KEYS[0],
        help="Los límites se basan en las temperaturas del horizonte cargado.",
        disabled=bounds[0] == bounds[1],
    )
    maximum = maximum_col.number_input(
        "Temperatura máxima (°C)", min_value=bounds[0], max_value=bounds[1],
        value=None, step=0.1, format="%.1f", key=TEMPERATURE_KEYS[1],
        disabled=bounds[0] == bounds[1],
    )
    reset_col.button("Restablecer", on_click=reset_temperature, args=(bounds,), width="stretch")
    try:
        mask = geographic & temperature_mask(field, minimum, maximum, bounds)
    except ValueError as exc:
        st.error(f"{exc} Se muestra el área sin filtro de temperatura.")
        return geographic
    matches = int(mask.sum())
    st.caption(f"Temperatura: {matches} de {int(geographic.sum())} celdas del área.")
    if not matches:
        st.info("Ninguna celda coincide con el intervalo en la hora seleccionada.")
    return mask


def cancel_area():
    st.session_state.av_area_editing = False
    st.session_state.pop("av_area_edit_id", None)


def start_area_edit():
    st.session_state.av_area_editing = True
    st.session_state.av_area_edit_id = uuid4().hex


def reset_area(initial, thermal_bounds=None):
    st.session_state.av_area = initial
    cancel_area()
    if thermal_bounds is not None:
        reset_temperature(thermal_bounds)


def area_controls(gfs, position, thermal_bounds):
    initial = default_area(gfs, position)
    if st.session_state.get("av_area_position") != position:
        st.session_state.av_area_position = position
        reset_area(initial)
    area = st.session_state.av_area
    edit, reset, reset_both = st.columns([1, 1, 1.3])
    if st.session_state.av_area_editing:
        edit.button("Cancelar", on_click=cancel_area, width="stretch")
    else:
        edit.button("Modificar área", on_click=start_area_edit, width="stretch")
    reset.button("Restablecer área", on_click=reset_area, args=(initial,), width="stretch")
    reset_both.button("Restablecer ambos filtros", on_click=reset_area,
                      args=(initial, thermal_bounds), width="stretch")
    selected = int(area.mask(gfs).sum())
    width, height = area.dimensions_km()
    st.caption(f"Área GFS: {selected} de {len(gfs.latitudes) * len(gfs.longitudes)} celdas · "
               f"{width:.0f} × {height:.0f} km aprox. (ancho × alto).")
    return area


def render_area_editor(gfs, area, position, topographic):
    limits = domain(gfs)
    step = (abs(float(gfs.longitudes[1] - gfs.longitudes[0])),
            abs(float(gfs.latitudes[1] - gfs.latitudes[0])))
    result = edit_area(gfs, area, limits, step, position, topographic)
    if result is not None:
        try:
            selection = validate_area(result, limits, step)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.session_state.av_area = selection
            cancel_area()
            st.rerun()


def show_snapshot(snapshot, location, position):
    grid = snapshot.wrf if snapshot.wrf is not None else snapshot.gfs
    cell = grid.cell(*position)
    minimum, minimum_time, frost = grid.frost(snapshot.times)
    count, total = int(frost.sum()), frost.size
    local_min = local_hour = "—"
    risk, state = "Fuera de cobertura", "pending"
    if cell is not None:
        local_min = f"{float(minimum[cell]):.1f} °C"
        local_hour = format_hour(minimum_time[cell])
        risk, state = ("Bajo 0 °C", "active") if frost[cell] else ("Sin cruce de 0 °C", "clear")
    section("Resumen meteorológico", f"{grid.label} · {format_hour(snapshot.times[0])} a {format_hour(snapshot.times[-1])} Lima")
    metrics(
        (local_min, local_hour, risk, f"{len(snapshot.times)} h"),
        ("Celda seleccionada", "Hora local de Lima", f"{count}/{total} en el dominio",
         "Descarga por actualizar" if stale(snapshot) else "GFS actualizado"),
        state,
    )

    section("Análisis geográfico", f"{grid.label} · {total} celdas · {'≈3 km WRF' if snapshot.wrf is not None else '≈27 km GFS'}")
    large, detail = st.columns([2.2, 1], gap="medium")
    with large:
        variable_col, hour_col, base_col = st.columns([1.25, 1.15, 1])
        variable = variable_col.selectbox("Variable", list(VARIABLES), format_func=lambda key: VARIABLES[key][0])
        hour = hour_col.selectbox("Hora del mapa · Lima", snapshot.times, format_func=format_hour)
        topographic = base_col.selectbox("Mapa base", ["Oscuro", "Topográfico"]) == "Topográfico"
        index = snapshot.times.index(hour)
        _, unit, scale = VARIABLES[variable]
        if variable == "T":
            scale = TEMPERATURE_SCALE
        fields = grid.field(variable)
        field = fields[index]
        color_range = field_scale(variable, field)
        bounds = temperature_bounds(fields if variable == "T" else grid.field("T"))
        area = area_controls(snapshot.gfs, position, bounds)
        geographic = area.mask(grid)
        visible = filter_temperature(field, bounds, geographic) if variable == "T" else geographic
        if st.session_state.av_area_editing:
            st.caption("La selección aplicada se conserva hasta confirmar los cambios.")
            render_area_editor(snapshot.gfs, area, position, topographic)
        else:
            plot(map_figure(grid, np.where(visible, field, np.nan), position, unit, scale, color_range,
                            valid_time=f"{format_hour(hour)} Lima", topographic=topographic,
                            show_masked=False, area=area, dimmed=~geographic), "weather")
            map_key()
    with detail:
        site_panel(location, grid, position, cell, index, hour)
        if variable == "T" and visible.any():
            region = displayed_temperature(field[visible])
            st.caption(f"Temperatura en las celdas visibles: {region.min():.1f} a {region.max():.1f} °C.")

    section("Evolución temporal", "Pronóstico en la celda más próxima de cada grilla · hora de Lima")
    primary, complementary = st.columns([1.38, 1], gap="medium")
    with primary:
        plot(weather_series(snapshot, *position, "T", groups=("T",)), "timeline")
    with complementary:
        plot(weather_series(snapshot, *position, variable, groups=("RH", "U")), "weather_details")

    section("Análisis de riesgo", "Temperaturas estrictamente inferiores a 0 °C")
    risk_map, compare = st.tabs(["Zonas bajo 0 °C", "Comparación GFS y WRF"])
    with risk_map:
        peak_count, peak_hours = frost_peak(grid, snapshot.times)
        st.caption(f"Celdas bajo el umbral durante el horizonte: {count} de {total}.")
        if peak_count:
            peak_label = ", ".join(format_hour(h) for h in peak_hours[:4])
            if len(peak_hours) > 4:
                peak_label += f" y {len(peak_hours) - 4} más"
            st.warning(f"Máximo simultáneo bajo 0 °C: {peak_count} de {total} celdas · {peak_label} (Lima).")
        else:
            st.info("El pronóstico no registra celdas bajo 0 °C durante este horizonte.")
        field = np.where(frost, minimum, np.nan)
        plot(map_figure(grid, field, position, "°C", [(0, "#db5867"), (1, "#f2c58a")],
                        (min(float(minimum.min()), -0.1), 0), valid_time="Mínima del horizonte"), "risk")
    with compare:
        show_comparison(snapshot, position, variable, index, hour, unit, scale)


def show_comparison(snapshot, position, variable, index, hour, unit, scale):
    info = snapshot.model
    name = info.name if info is not None else "Modelo neuronal"
    state = "Disponible" if snapshot.wrf is not None else ("No disponible" if snapshot.model_error else "Pendiente")
    baseline, corrected = st.columns(2)
    with baseline:
        with st.container(border=True):
            st.markdown("**GFS original · Disponible**")
            st.caption("Open-Meteo · 17×13 · 221 celdas")
    with corrected:
        with st.container(border=True):
            st.markdown(f"**WRF / {name} · {state}**")
            grid = "Grilla prevista de 70×35 · ≈3 km" if snapshot.wrf is None else "Grilla 70×35 · ≈3 km"
            st.caption(f"{grid} · {info.version}" if info is not None else grid)
    if snapshot.wrf is None:
        st.info("La comparación se habilitará cuando el predictor genere su pronóstico WRF.")
        return

    fields = (snapshot.gfs.field(variable)[index], snapshot.wrf.field(variable)[index])
    common = field_scale(variable, *fields)
    for col, grid, field in zip(st.columns(2), (snapshot.gfs, snapshot.wrf), fields):
        with col:
            plot(map_figure(grid, field, position, unit, scale, common, viewport=snapshot.wrf,
                            valid_time=f"{format_hour(hour)} Lima"), grid.label)
    st.caption("Misma área, hora y escala de color. Cada mapa conserva su grilla original.")


def render():
    st.set_page_config(page_title="THE AVENGERZ · Pronóstico agrícola", layout="wide")
    st.html(f"<style>{CSS.read_text(encoding='utf-8')}</style>")
    paths = LocalPaths()
    predictor, selection_error = select_predictor()
    location, position, horizon, submit = controls()
    if submit:
        st.session_state.pop("av_error", None)
        with st.spinner("Consultando GFS y comprobando el predictor…"):
            try:
                replacement = query_forecast(horizon, paths, predictor, selection_error)
            except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
                st.session_state.av_error = f"No se pudo obtener el pronóstico GFS. {exc}"
                if st.session_state.get("av_forecast") is not None:
                    st.session_state.av_error += " Se conserva la última consulta; comprueba su fecha y hora."
            else:
                st.session_state.av_forecast = replacement
                for key in TEMPERATURE_KEYS:
                    st.session_state.pop(key, None)
                st.session_state.pop("av_area_position", None)

    snapshot = st.session_state.get("av_forecast")
    failed = st.session_state.get("av_error")
    if snapshot is not None:
        info = snapshot.model
        error = snapshot.model_error
    else:
        info = predictor.info if predictor is not None else None
        error = predictor.availability() if predictor is not None else selection_error
    header(snapshot, location, failed, info.name if info is not None else "Modelo neuronal", error)
    if error:
        with st.sidebar:
            st.warning(error)
    if failed:
        st.error(failed)
    if snapshot is None:
        metrics()
        section("Dominio de consulta", "Grilla GFS 17×13 · 221 celdas")
        grid = ForecastGrid("Dominio GFS", LATS, LONS, np.empty((0, len(LATS), len(LONS), 4)))
        large, detail = st.columns([2.2, 1], gap="medium")
        with large:
            plot(map_figure(grid, None, position), "domain")
            map_key()
        with detail:
            site_panel(location, grid, position)
    else:
        if len(snapshot.times) != horizon:
            st.info(f"Se muestran {len(snapshot.times)} horas de la última consulta. Pulsa Consultar pronóstico para aplicar el nuevo horizonte.")
        show_snapshot(snapshot, location, position)
