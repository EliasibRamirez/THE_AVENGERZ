from datetime import datetime, timezone
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd
import requests
from streamlit.testing.v1 import AppTest

from app.gfs_forecast import _fetch_chunk, get_gfs_forecast
from app.modelo.preprocesamiento import prepare_inputs
from app.pronostico_operativo import cache_metadata, get_operational_inputs
from app.reproducibilidad import prediction_table, write_prediction_csv


ROOT = Path(__file__).resolve().parents[1]


class NetworkLimitsTests(unittest.TestCase):
    def test_connection_timeout_retries_twice_with_short_timeouts(self):
        with patch("requests.get", side_effect=requests.Timeout("offline")) as fetch:
            with self.assertRaises(requests.Timeout):
                _fetch_chunk([-9], [-77], 7, 26)
        self.assertEqual(fetch.call_count, 2)
        connect, read = fetch.call_args.kwargs["timeout"]
        self.assertLessEqual(connect, 3)
        self.assertLessEqual(read, 6)

    def test_rate_limit_has_one_short_wait_and_two_attempts(self):
        with patch("requests.get", return_value=Mock(status_code=429)) as fetch, \
                patch("app.gfs_forecast.time.sleep") as sleep:
            with self.assertRaises(RuntimeError):
                _fetch_chunk([-9], [-77], 7, 26)
        self.assertEqual(fetch.call_count, 2)
        sleep.assert_called_once()
        self.assertLessEqual(sleep.call_args.args[0], 0.5)

    def test_expired_budget_does_not_start_a_request(self):
        with patch("app.gfs_forecast.time.monotonic", return_value=2), patch("requests.get") as fetch:
            with self.assertRaises(TimeoutError):
                _fetch_chunk([-9], [-77], 7, 26, deadline=1)
        fetch.assert_not_called()

    def test_provider_rejects_wrong_units(self):
        def reply(lats, lons, *args, **kwargs):
            return [{"latitude": lats[0], "longitude": lons[0], "hourly": {},
                     "hourly_units": {"temperature_2m": "°F"}}]
        with patch("app.gfs_forecast._fetch_chunk", side_effect=reply):
            with self.assertRaisesRegex(ValueError, "unidades"):
                get_gfs_forecast(native_grid=True, chunk=1)


class CacheProvenanceTests(unittest.TestCase):
    def test_legacy_or_wrong_units_are_refreshed_without_trusting_the_cache(self):
        now = datetime(2024, 7, 1, 6, 35, tzinfo=timezone.utc)
        times = np.asarray([f"20240701{hour:02d}" for hour in range(10)])
        source = np.zeros((10, 17, 13, 4), dtype=np.float32)
        bad = json.loads(cache_metadata())
        bad["units"][1] = "C"
        for metadata in (None, json.dumps(bad)):
            with self.subTest(metadata=metadata), TemporaryDirectory() as tmp:
                path = Path(tmp) / "cache.npz"
                extra = {} if metadata is None else {"metadata": metadata}
                np.savez_compressed(path, X=source, times=times, **extra)
                os.utime(path, (now.timestamp(),) * 2)
                with patch("app.pronostico_operativo.datetime") as clock, \
                        patch("app.pronostico_operativo.time.time", return_value=now.timestamp()), \
                        patch("app.pronostico_operativo.get_gfs_forecast", return_value=(source + 1, times)) as fetch:
                    clock.now.return_value = now
                    values, _, _ = get_operational_inputs(2, path)
                fetch.assert_called_once()
                np.testing.assert_array_equal(values, source + 1)
                with np.load(path, allow_pickle=False) as saved:
                    self.assertEqual(json.loads(saved["metadata"].item()), json.loads(cache_metadata()))


class ReproducibilityTests(unittest.TestCase):
    def test_future_lags_missing_at_historical_endpoint_have_masks(self):
        times = np.asarray(["2024080422", "2024080423"])
        source = np.broadcast_to(np.array([70, 280, -2, 3], dtype=np.float32), (2, 17, 13, 4))
        _, _, ids, masks = prepare_inputs(source, times, times[-1:])
        np.testing.assert_array_equal(masks[:, 0], [True, True, False, False, False, False])
        self.assertEqual(ids[3, 0], 1)
        self.assertEqual(ids[4, 0], 1)

    def test_actual_serialized_csv_preserves_sample_order_and_rounding(self):
        values = np.broadcast_to(np.array([70.12345, 280.54321, -2.11111, 3.99999], dtype=np.float32), (1, 70, 35, 4))
        sample = pd.DataFrame({"id": ["2024080423_69_34", "2024080423_00_00"]})
        table = prediction_table(values, ["2024080423"], sample)
        with TemporaryDirectory() as tmp:
            saved, result = write_prediction_csv(table, Path(tmp) / "forecast.csv")
        self.assertEqual(saved["id"].tolist(), sample["id"].tolist())
        self.assertEqual(saved["V"].tolist(), [4.0, 4.0])
        self.assertEqual(result["rows"], 2)
        self.assertEqual(len(result["sha256"]), 64)
        self.assertLessEqual(max(result["max_serialization_error"]), 0.000500000001)

    def test_sample_missing_time_cannot_generate_a_csv(self):
        values = np.broadcast_to([70.0, 280.0, 1.0, -1.0], (1, 70, 35, 4))
        with self.assertRaisesRegex(ValueError, "ausentes"):
            prediction_table(values, ["2024080423"], pd.DataFrame({"id": ["2024080500_00_00"]}))

    def test_notebook_finds_project_from_an_unrelated_working_directory(self):
        notebook = json.loads((ROOT / "train/THE_AVENGERZ_A22_REPRODUCIBLE_INFERENCE.ipynb").read_text(encoding="utf-8"))
        first = next(cell for cell in notebook["cells"] if cell["cell_type"] == "code")
        original = Path.cwd()
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"A22_REPRO_MODE": "offline"}):
            try:
                os.chdir(tmp)
                namespace = {}
                exec(compile("".join(first["source"]), "notebook:bootstrap", "exec"), namespace)
                self.assertEqual(namespace["ROOT"], ROOT)
            finally:
                os.chdir(original)


class DashboardRetentionTests(unittest.TestCase):
    def test_failed_update_keeps_previous_forecast_and_filters(self):
        import test_dashboard as fixtures
        forecast = fixtures.fixture_snapshot()
        with patch("app.dashboard.vista.query_forecast", side_effect=[forecast, OSError("offline")]):
            app = AppTest.from_file(ROOT / "streamlit_app.py").run()
            next(button for button in app.button if button.label == "Consultar pronóstico").click().run()
            area = app.session_state["av_area"]
            app.number_input(key="av_temperature_max").set_value(-1.0).run()
            next(button for button in app.button if button.label == "Consultar pronóstico").click().run()
        self.assertFalse(app.exception)
        self.assertIs(app.session_state["av_forecast"], forecast)
        self.assertEqual(app.session_state["av_area"], area)
        self.assertEqual(app.number_input(key="av_temperature_max").value, -1.0)
        self.assertEqual(app.metric[0].value, "-1.0 °C")
        self.assertTrue(any("Se conserva la última consulta" in item.value for item in app.error))
