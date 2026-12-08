"""Mapas geográficos y series de cada grilla de pronóstico."""

from datetime import datetime
from math import log2
from zoneinfo import ZoneInfo

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .geografia import edges, grid_geometry
from .modelo import LOCATIONS, VARIABLES, displayed_temperature


LIMA = ZoneInfo("America/Lima")
BACKGROUND = "#101F30"
TEXT = "#E3EEFA"
TEMPERATURE_SCALE = [
    (0, "#234798"), (.22, "#397db2"), (.42, "#5bbfc1"),
    (.61, "#e6d391"), (.81, "#df8e65"), (1, "#c94b57"),
]
TOPOGRAPHIC = {
    "version": 8,
    "sources": {
        "topografia": {"type": "raster", "tileSize": 256,
                       "tiles": ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"],
                       "attribution": "Esri, HERE, Garmin, USGS, NGA, OpenStreetMap contributors and the GIS User Community"},
    },
    "layers": [
        {"id": "fondo", "type": "background", "paint": {"background-color": "#172737"}},
        {"id": "topografia", "type": "raster", "source": "topografia", "paint": {"raster-opacity": .76}},
    ],
}


def in_lima(stamp):
    if isinstance(stamp, str):
        stamp = datetime.strptime(stamp + "+0000", "%Y%m%d%H%z")
    return stamp.astimezone(LIMA)


def format_hour(stamp):
    return in_lima(stamp).strftime("%d/%m %H:%M")


def map_figure(grid, field, position, unit="", scale="Blues", color_range=None, viewport=None,
               *, valid_time=None, topographic=False, show_masked=True, area=None, dimmed=None):
    latitudes, longitudes = tuple(grid.latitudes), tuple(grid.longitudes)
    geometry = grid_geometry(latitudes, longitudes)
    ids = [feature["id"] for feature in geometry["features"]]
    lon, lat = np.meshgrid(longitudes, latitudes)
    figure = go.Figure()
    values = np.asarray(field).ravel() if field is not None else np.full(len(ids), np.nan)
    has_value = np.isfinite(values)

    background = np.asarray(dimmed).ravel() if dimmed is not None else ~has_value
    if (dimmed is not None or show_masked) and background.any():
        figure.add_trace(go.Choroplethmap(
            geojson=geometry, locations=np.asarray(ids)[background], z=np.zeros(background.sum()),
            colorscale=[[0, "#2D7099"], [1, "#2D7099"]],
            marker=dict(opacity=.17 if dimmed is not None else .34, line=dict(width=.7, color="#85BBD6")),
            showscale=False, hoverinfo="skip",
        ))
    if has_value.any():
        low, high = color_range if color_range else (None, None)
        time_hint = f"<br>{valid_time}" if valid_time else ""
        shown = displayed_temperature(values[has_value]) if unit == "°C" else values[has_value]
        precision = ".1f" if unit == "°C" else ".2f"
        figure.add_trace(go.Choroplethmap(
            geojson=geometry, locations=np.asarray(ids)[has_value], z=values[has_value],
            customdata=np.column_stack((lat.ravel()[has_value], lon.ravel()[has_value], shown)),
            colorscale=scale, zmin=low, zmax=high, marker=dict(opacity=.70, line=dict(width=.7, color="#BDD6E7")),
            colorbar=dict(title=dict(text=unit, side="top"), thickness=10, len=.52, x=.98, xanchor="right",
                          y=.12, yanchor="bottom", bgcolor="#101F30", tickfont=dict(color=TEXT), outlinewidth=0),
            hovertemplate="Celda %{location}<br>Lat %{customdata[0]:.3f}° · Lon %{customdata[1]:.3f}°"
                          "<br><b>%{customdata[2]:" + precision + "} " + unit + "</b>" + time_hint + "<extra></extra>",
        ))

    names = list(LOCATIONS)
    figure.add_trace(go.Scattermap(
        lon=[LOCATIONS[n][1] for n in names], lat=[LOCATIONS[n][0] for n in names],
        mode="markers", text=names, marker=dict(size=7, color="#F1FAFF"),
        hovertemplate="%{text}<extra></extra>", showlegend=False,
    ))
    figure.add_trace(go.Scattermap(
        lon=[position[1]], lat=[position[0]], mode="markers",
        marker=dict(size=15, color="#FFE08A", opacity=.96),
        hovertemplate="Ubicación seleccionada<br>Lat %{lat:.3f}° · Lon %{lon:.3f}°<extra></extra>",
        showlegend=False,
    ))
    x0, x1 = sorted(edges(longitudes)[[0, -1]])
    y0, y1 = sorted(edges(latitudes)[[0, -1]])
    figure.add_trace(go.Scattermap(
        lon=[x0, x1, x1, x0, x0], lat=[y0, y0, y1, y1, y0], mode="lines",
        line=dict(width=1.4, color="#68DDF7"), hoverinfo="skip", showlegend=False,
    ))
    if area is not None:
        w, s, e, n = area.coordinates()
        figure.add_trace(go.Scattermap(
            lon=[w, e, e, w, w], lat=[s, s, n, n, s], mode="lines",
            line=dict(width=3, color="#83F0C8"), name="Área de análisis",
            hoverinfo="skip", showlegend=False,
        ))
    viewport = viewport if viewport is not None else grid
    x0, x1 = sorted(edges(viewport.longitudes)[[0, -1]])
    y0, y1 = sorted(edges(viewport.latitudes)[[0, -1]])
    figure.update_layout(
        map=dict(style=TOPOGRAPHIC if topographic else "carto-darkmatter",
                 center=dict(lat=(y0 + y1) / 2, lon=(x0 + x1) / 2),
                 zoom=log2(360 / max(x1 - x0, y1 - y0)) - .63, uirevision=viewport.label),
        template="plotly_dark", paper_bgcolor=BACKGROUND, font=dict(color=TEXT, size=12),
        margin=dict(l=0, r=0, t=0, b=0), height=420, uirevision=viewport.label,
    )
    return figure


def field_scale(variable, *fields):
    low = min(float(field.min()) for field in fields)
    high = max(float(field.max()) for field in fields)
    if variable == "RH":
        return 0, 100
    if variable in ("U", "V"):
        extent = max(0.1, abs(low), abs(high))
        return -extent, extent
    return min(low, -0.1), max(high, 0.1)


def timeline(snapshot, variable, latitude, longitude):
    _, unit, _ = VARIABLES[variable]
    figure = go.Figure()
    for grid, color in ((snapshot.gfs, "#8CB5D2"), (snapshot.wrf, "#45DDD0")):
        if grid is None:
            continue
        cell = grid.cell(latitude, longitude)
        if cell is None:
            continue
        row, col = cell
        figure.add_trace(go.Scatter(
            x=[in_lima(t).strftime("%Y-%m-%d %H:%M") for t in snapshot.times],
            y=grid.field(variable)[:, row, col], mode="lines+markers",
            line=dict(color=color, width=2.5), marker=dict(size=4), name=grid.label,
            hovertemplate="%{x|%d/%m %H:%M}<br>%{y:.1f} " + unit,
        ))
    return figure


def weather_series(snapshot, latitude, longitude, active_variable, *, groups=("T", "RH", "U")):
    panels = (("Temperatura", ("T",), "°C"), ("Humedad relativa", ("RH",), "%"),
              ("Viento · componentes U / V", ("U", "V"), "m/s"))
    ordered = sorted((panel for panel in panels if panel[1][0] in groups),
                     key=lambda panel: active_variable not in panel[1])
    figure = make_subplots(rows=len(ordered), cols=1, shared_xaxes=True, vertical_spacing=.18,
                           subplot_titles=[title for title, _, _ in ordered])
    for row, (_, variables, unit) in enumerate(ordered, start=1):
        for variable in variables:
            for trace in timeline(snapshot, variable, latitude, longitude).data:
                if len(variables) == 2:
                    trace.name = f"{trace.name} · {variable}"
                    if variable == "V":
                        trace.line.dash = "dot"
                trace.legendgroup = trace.name
                trace.showlegend = row == 1 or len(variables) == 2
                if groups == ("T",) and snapshot.wrf is None:
                    trace.fill = "tozeroy"
                    trace.fillcolor = "rgba(77,190,191,0.10)"
                    trace.line.color = "#71DCCA"
                figure.add_trace(trace, row=row, col=1)
        if "T" in variables:
            figure.add_hline(y=0, line_dash="dot", line_color="#F5BC65", row=row, col=1)
        figure.update_yaxes(title_text=unit, gridcolor="#263C57", row=row, col=1)
    figure.update_xaxes(type="date", tickformat="%d/%m %H:%M", gridcolor="#263C57", nticks=5)
    figure.update_xaxes(title_text="Hora de Lima", row=len(ordered), col=1)
    figure.update_layout(
        template="plotly_dark", paper_bgcolor=BACKGROUND, plot_bgcolor=BACKGROUND,
        font=dict(color=TEXT, size=12), height=360 if len(ordered) < 3 else 575,
        legend=dict(orientation="h", y=-.22, font=dict(size=10)),
        margin=dict(l=49, r=18, t=36, b=92), hovermode="x unified",
    )
    return figure
