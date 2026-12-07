from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from streamlit.testing.v1 import AppTest

from app.dashboard.controlador import query_forecast
from app.dashboard.graficos import field_scale, format_hour, map_figure, timeline, weather_series
from app.dashboard.geografia import Area, default_area, domain, validate_area
from app.dashboard.infraestructura import LocalPaths
from app.dashboard.modelo import ForecastGrid, ForecastSnapshot, frost_peak, temperature_mask
from app.gfs_forecast import LATS, LONS


TIMES = ("2026120804", "2026120805")
APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def fixture_snapshot(wrf=None):
    values = np.broadcast_to(
        np.asarray([[60, 272.15, -2, 4], [70, 274.15, -3, 5]], dtype=np.float32)[:, None, None, :],
        (2, 17, 13, 4),
    )
    return ForecastSnapshot(
        TIMES, datetime.now(timezone.utc), ForecastGrid("GFS original", LATS, LONS, values),
        wrf, "Inferencia A22 pendiente." if wrf is None else None,
    )


class DashboardControllerTests(unittest.TestCase):
    def test_missing_package_keeps_only_gfs_and_uses_valid_times(self):
        with TemporaryDirectory() as tmp:
            paths = LocalPaths(Path(tmp) / "missing.zip", Path(tmp) / "static.npz", Path(tmp) / "cache.npz")
            paths.cache.touch()
            fixture = fixture_snapshot()
            source = np.concatenate((fixture.gfs.values[:1] + 10, fixture.gfs.values), axis=0)
            stamps = np.asarray(["2026120803", *TIMES])
            with patch("app.dashboard.controlador.get_operational_inputs", return_value=(
                source, stamps, np.asarray(TIMES),
            )) as operational, patch("app.dashboard.controlador.A22Artifacts") as loader:
                snapshot = query_forecast(2, paths)
            operational.assert_called_once_with(2, paths.cache)
            loader.assert_not_called()
            self.assertIsNone(snapshot.wrf)
            self.assertIn("pendiente", snapshot.a22_error)
            np.testing.assert_array_equal(snapshot.gfs.values, fixture.gfs.values)
            self.assertEqual(snapshot.times, TIMES)
            self.assertAlmostEqual(snapshot.updated_at.timestamp(), paths.cache.stat().st_mtime, places=5)

    def test_invalid_package_preserves_gfs(self):
        with TemporaryDirectory() as tmp:
            local = Path(tmp)
            paths = LocalPaths(local / "broken.zip", local / "static.npz", local / "cache.npz")
            for path in (paths.artifacts, paths.static, paths.cache):
                path.touch()
            fixture = fixture_snapshot()
            with patch("app.dashboard.controlador.get_operational_inputs", return_value=(
                fixture.gfs.values, np.asarray(TIMES), np.asarray(TIMES),
            )):
                result = query_forecast(2, paths)
            self.assertIsNone(result.wrf)
            self.assertIn("No se pudo ejecutar A22", result.a22_error)

    def test_wrf_uses_same_gfs_context_and_target_times(self):
        with TemporaryDirectory() as tmp:
            local = Path(tmp)
            paths = LocalPaths(local / "a22.zip", local / "static.npz", local / "cache.npz")
            for path in (paths.artifacts, paths.static, paths.cache):
                path.touch()
            fixture = fixture_snapshot()
            source = fixture.gfs.values
            times = np.asarray(TIMES)
            geography = {"wrf_lats": np.linspace(-10, -8, 70), "wrf_lons": np.linspace(-78, -77, 35)}
            prediction = np.broadcast_to(source[:, :1, :1], (2, 70, 35, 4))
            with (
                patch("app.dashboard.controlador.get_operational_inputs", return_value=(source, times, times)),
                patch("app.dashboard.controlador.A22Artifacts"),
                patch("app.dashboard.controlador.load_geography", return_value=geography),
                patch("app.modelo.inferencia.A22Ensemble") as ensemble,
            ):
                ensemble.return_value.predict.return_value = prediction
                result = query_forecast(2, paths)
            actual_source, actual_times, actual_targets = ensemble.return_value.predict.call_args.args
            self.assertIs(actual_source, source)
            self.assertIs(actual_times, times)
            self.assertIs(actual_targets, times)
            self.assertIsNone(result.a22_error)
            self.assertIs(result.wrf.values, prediction)


class DashboardGraphicsTests(unittest.TestCase):
    def test_default_area_has_five_by_five_cells_even_at_domain_edge(self):
        grid = fixture_snapshot().gfs
        for position in [(-9.53, -77.53), (LATS[0], LONS[0]), (LATS[-1], LONS[-1])]:
            area = default_area(grid, position)
            mask = area.mask(grid)
            self.assertEqual(mask.sum(), 25)
            self.assertEqual((mask.any(axis=0).sum(), mask.any(axis=1).sum()), (5, 5))
            self.assertEqual(validate_area(area.coordinates(), domain(grid), (.25, .25)), area)
            self.assertGreater(area.dimensions_km()[0], 100)

    def test_area_uses_centers_and_rejects_invalid_bounds(self):
        grid = fixture_snapshot().gfs
        limits = domain(grid)
        area = Area(-78.0, -9.75, -77.75, -9.5)
        expected = np.zeros((17, 13), dtype=bool)
        expected[9:11, 4:6] = True
        np.testing.assert_array_equal(area.mask(grid), expected)
        with self.assertRaisesRegex(ValueError, "dominio"):
            validate_area([-90, -9.75, -77.75, -9.5], limits, (.25, .25))
        with self.assertRaisesRegex(ValueError, "al menos"):
            validate_area([-78, -9.70, -77.99, -9.69], limits, (.25, .25))

    def test_area_and_thermal_masks_leave_only_the_intersection_in_color(self):
        grid = fixture_snapshot().gfs
        selection = default_area(grid, (-9.53, -77.53))
        geographic = selection.mask(grid)
        field = np.linspace(-5, 10, 221).reshape(17, 13)
        visible = geographic & temperature_mask(field, 0, 5, (-5, 10))
        figure = map_figure(grid, np.where(visible, field, np.nan), (-9.53, -77.53),
                            show_masked=False, area=selection, dimmed=~geographic)
        self.assertEqual(len(figure.data[0].locations), 196)
        self.assertEqual(len(figure.data[1].locations), visible.sum())
        self.assertTrue(all(geographic[tuple(map(int, key.split(":")))] for key in figure.data[1].locations))
        self.assertEqual(figure.data[-1].name, "Área de análisis")

    def test_temperature_filter_includes_both_limits_at_display_precision(self):
        field = np.array([[28.94, 28.98, 29.53, 30.04, 30.06]], dtype=np.float32)
        original = field.copy()
        result = temperature_mask(field, 29, 30, (28.9, 30.1))
        np.testing.assert_array_equal(result, [[False, True, True, True, False]])
        np.testing.assert_array_equal(field, original)

    def test_temperature_filter_supports_equal_limits_and_zero_matches(self):
        field = np.array([[29.94, 29.99, 30.04, 30.06]], dtype=np.float32)
        bounds = (29.9, 30.1)
        np.testing.assert_array_equal(temperature_mask(field, 30, 30, bounds), [[False, True, True, False]])
        self.assertFalse(temperature_mask(field[:, [0, 3]], 30, 30, bounds).any())

    def test_temperature_filter_rejects_inverted_and_out_of_range_intervals(self):
        with self.assertRaisesRegex(ValueError, "menor o igual"):
            temperature_mask(np.array([30]), 31, 30, (30, 32))
        with self.assertRaisesRegex(ValueError, "dentro del rango"):
            temperature_mask(np.array([30]), 29, 30, (30, 32))
        with self.assertRaisesRegex(ValueError, "válidas"):
            temperature_mask(np.array([30]), np.nan, 30, (30, 32))

    def test_filtered_map_keeps_marker_and_original_color_range(self):
        grid = fixture_snapshot().gfs
        field = np.full((17, 13), np.nan)
        field[1, 2] = 29.99
        figure = map_figure(grid, field, (-9.53, -77.53), "°C", color_range=(22, 34), show_masked=False)
        layer = figure.data[0]
        self.assertEqual(list(layer.locations), ["1:2"])
        self.assertEqual((layer.zmin, layer.zmax), (22, 34))
        self.assertEqual(layer.customdata[0, 2], 30)
        self.assertEqual(figure.data[2].lat[0], -9.53)
        empty = map_figure(grid, np.full_like(field, np.nan), (-9.53, -77.53), show_masked=False)
        self.assertFalse(any(trace.type == "choroplethmap" for trace in empty.data))
        self.assertEqual(empty.data[1].lat[0], -9.53)

    def test_geographic_lookup_and_signed_wind(self):
        grid = fixture_snapshot().gfs
        self.assertEqual(grid.cell(LATS[-1], LONS[0]), (16, 0))
        self.assertIsNone(grid.cell(-13, -77))
        np.testing.assert_array_equal(grid.field("U")[:, 0, 0], [-2, -3])
        self.assertEqual(format_hour(TIMES[0]), "07/12 23:00")

    def test_map_keeps_field_orientation_and_numeric_scale(self):
        grid = fixture_snapshot().gfs
        field = grid.field("T")[0]
        color_range = field_scale("T", field, -field)
        cells = map_figure(grid, field, (-9.53, -77.53), "°C", color_range=color_range).data[0]
        self.assertEqual(cells.type, "choroplethmap")
        self.assertEqual(len(set(cells.locations)), 221)
        np.testing.assert_array_equal(cells.customdata[::len(LONS), 0], LATS)
        np.testing.assert_array_equal(cells.z, field.ravel())
        self.assertEqual((cells.zmin, cells.zmax), color_range)
        first = cells.geojson["features"][0]["geometry"]["coordinates"][0]
        self.assertEqual(first[0], [LONS[0] - .125, LATS[0] - .125])
        self.assertEqual(len(timeline(fixture_snapshot(), "T", -9.53, -77.53).data), 1)
        self.assertEqual(len(weather_series(fixture_snapshot(), -9.53, -77.53, "T").data), 4)

    def test_empty_and_filtered_maps_preserve_unfilled_geography(self):
        grid = fixture_snapshot().gfs
        idle = map_figure(grid, None, (-9.53, -77.53)).data[0]
        self.assertEqual(len(idle.locations), 221)
        self.assertFalse(idle.showscale)
        field = np.full((17, 13), np.nan)
        field[1, 2] = -3
        base, alert = map_figure(grid, field, (-9.53, -77.53)).data[:2]
        self.assertEqual(len(base.locations), 220)
        self.assertEqual(list(alert.locations), ["1:2"])
        self.assertEqual(list(alert.z), [-3])

    def test_map_hover_and_risk_peak_use_forecast_times(self):
        snapshot = fixture_snapshot()
        grid = snapshot.gfs
        fig = map_figure(grid, grid.field("T")[0], (-9.53, -77.53), "°C",
                         valid_time="07/12 23:00 Lima", topographic=True)
        self.assertIn("07/12 23:00 Lima", fig.data[0].hovertemplate)
        self.assertIn("topografia", fig.layout.map.style["sources"])
        self.assertEqual(frost_peak(grid, snapshot.times), (221, (snapshot.times[0],)))
        neutral = ForecastGrid(grid.label, grid.latitudes, grid.longitudes,
                               np.repeat(grid.values[1:], 2, axis=0))
        self.assertEqual(frost_peak(neutral, snapshot.times), (0, ()))


class DashboardViewTests(unittest.TestCase):
    def test_area_apply_cancel_and_combined_reset(self):
        with patch("app.dashboard.vista.query_forecast", return_value=fixture_snapshot()), patch(
            "app.dashboard.vista.edit_area", return_value=None,
        ) as editor:
            app = AppTest.from_file(APP).run()
            app.button[0].click().run()
            initial = app.session_state["av_area"]
            next(widget for widget in app.button if widget.label == "Modificar área").click().run()
            self.assertTrue(app.session_state["av_area_editing"])
            next(widget for widget in app.button if widget.label == "Cancelar").click().run()
            self.assertEqual(app.session_state["av_area"], initial)
            self.assertFalse(app.session_state["av_area_editing"])
            editor.return_value = [-78, -9.75, -77.75, -9.5]
            next(widget for widget in app.button if widget.label == "Modificar área").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state["av_area"].coordinates(), editor.return_value)
            self.assertTrue(any("Área GFS: 4 de 221" in item.value for item in app.caption))
            next(widget for widget in app.selectbox if widget.label == "Hora del mapa · Lima").set_value(TIMES[1]).run()
            self.assertTrue(any("Área GFS: 4 de 221" in item.value for item in app.caption))
            app.number_input(key="av_temperature_max").set_value(-1.0).run()
            self.assertTrue(any("Temperatura: 0 de 4" in item.value for item in app.caption))
            next(widget for widget in app.button if widget.label == "Restablecer ambos filtros").click().run()
            self.assertEqual(app.session_state["av_area"], initial)
            self.assertEqual(app.number_input(key="av_temperature_max").value, 1.0)

    def test_filter_reapplies_on_hour_change_and_can_be_reset(self):
        with patch("app.dashboard.vista.query_forecast", return_value=fixture_snapshot()):
            app = AppTest.from_file(APP).run()
            app.button[0].click().run()
            self.assertFalse(app.exception)
            app.number_input(key="av_temperature_max").set_value(-1.0).run()
            self.assertTrue(any("Temperatura: 25 de 25" in item.value for item in app.caption))
            next(widget for widget in app.selectbox if widget.label == "Hora del mapa · Lima").set_value(TIMES[1]).run()
            self.assertTrue(any("Temperatura: 0 de 25" in item.value for item in app.caption))
            self.assertTrue(any("Ninguna celda coincide" in item.value for item in app.info))
            self.assertEqual(app.metric[0].value, "-1.0 °C")
            app.number_input(key="av_temperature_min").set_value(1.0).run()
            self.assertTrue(any("Se muestra el área sin filtro de temperatura" in item.value for item in app.error))
            next(widget for widget in app.button if widget.label == "Restablecer").click().run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(app.number_input(key="av_temperature_max").value, 1.0)
            self.assertTrue(any("Temperatura: 25 de 25" in item.value for item in app.caption))

    def test_initial_state_avoids_network_and_leaves_metrics_empty(self):
        with patch("app.dashboard.vista.a22_availability", return_value="Inferencia A22 pendiente."), patch(
            "app.dashboard.vista.query_forecast",
        ) as query:
            app = AppTest.from_file(APP).run()
        self.assertFalse(app.exception)
        self.assertIn("Inferencia A22 pendiente", app.warning[0].value)
        self.assertEqual(app.metric[0].value, "—")
        query.assert_not_called()

    def test_gfs_query_renders_metrics_and_preserves_them_on_selection(self):
        with patch("app.dashboard.vista.query_forecast", return_value=fixture_snapshot()) as query:
            app = AppTest.from_file(APP).run()
            self.assertFalse(app.button[0].click().run().exception)
            self.assertEqual(app.metric[0].value, "-1.0 °C")
            self.assertEqual(app.metric[2].value, "Bajo 0 °C")
            self.assertEqual(app.metric[2].delta, "221/221 en el dominio")
            self.assertEqual(app.metric[3].value, "2 h")
            self.assertTrue(any("comparación se habilitará" in item.value for item in app.info))
            self.assertGreaterEqual(len(app.get("plotly_chart")), 3)
            next(select for select in app.selectbox if select.label == "Variable").set_value("U").run()
            self.assertFalse(app.exception)
            query.assert_called_once()

    def test_comparison_renders_only_when_wrf_is_available(self):
        lat = np.linspace(-10, -8, 70)
        lon = np.linspace(-78, -77, 35)
        gfs = fixture_snapshot().gfs
        wrf = ForecastGrid("A22 · WRF", lat, lon, np.broadcast_to(gfs.values[:, :1, :1], (2, 70, 35, 4)))
        with patch("app.dashboard.vista.query_forecast", return_value=fixture_snapshot(wrf)):
            app = AppTest.from_file(APP).run()
            self.assertFalse(app.button[0].click().run().exception)
        self.assertEqual(len(app.get("plotly_chart")), 6)
        self.assertFalse(any("comparación se habilitará" in item.value for item in app.info))

    def test_provider_failure_reports_error_without_values(self):
        with patch("app.dashboard.vista.query_forecast", side_effect=ValueError("Cobertura insuficiente")):
            app = AppTest.from_file(APP).run()
            self.assertFalse(app.button[0].click().run().exception)
        self.assertIn("Cobertura insuficiente", app.error[0].value)
        self.assertEqual(app.metric[0].value, "—")


if __name__ == "__main__":
    unittest.main()
