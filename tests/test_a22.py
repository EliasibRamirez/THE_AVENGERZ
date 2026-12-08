from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import torch

from app.ejemplo_producto import alerta_heladas
from app.gfs_forecast import LATS, LONS, get_gfs_forecast
from app.modelo.arquitecturas import clip_physical, make_model
from app.modelo.artefactos import (
    A22Artifacts, ArtifactError, CONFIG, MANIFEST, NORMALIZATION, SPEC_KEYS, STAT_SHAPES, member_name,
)
from app.modelo.contrato import (
    ALPHA_WIND, ARCHS, BRANCHES, EXPECTED_HASHES, FINAL_SEEDS, LAGS, SCREENING_SIGNATURE, VARS, VERSION, W15,
)
from app.modelo.mezcla import blend_architectures, mix_core_wind, validate_prediction
from app.modelo.preprocesamiento import make_features, prepare_inputs, upsample_gfs
from app.pronostico_operativo import cache_metadata, get_operational_inputs as fetch_operational_inputs
from app.servicios_a22 import CoverageError, get_operational_inputs, validate_coverage


class PreprocessingTests(unittest.TestCase):
    def setUp(self):
        self.times = ["2024070100", "2024070104", "2024070106", "2024070107", "2024070108"]
        self.source = np.broadcast_to(
            np.arange(20, dtype=np.float32).reshape(5, 1, 1, 4), (5, 17, 13, 4)
        )

    def test_temporal_lags_masks_and_order(self):
        source, dates, ids, masks = prepare_inputs(self.source, self.times, ["2024070106"])
        np.testing.assert_array_equal(ids[:, 0], [2, 2, 1, 3, 4, 0])
        np.testing.assert_array_equal(masks[:, 0], [1, 0, 1, 1, 1, 1])
        features = make_features(source, ids, masks, dates, np.arange(4), np.full(4, 2))
        self.assertEqual(features.shape, (1, 34, 17, 13))
        self.assertEqual(features.dtype, np.float32)
        np.testing.assert_array_equal(features[0, :24, 0, 0], np.repeat([4, 4, 2, 6, 8, 0], 4))
        np.testing.assert_array_equal(features[0, 24:30, 0, 0], masks[:, 0])
        angle = 2 * np.pi * 182 / 366
        np.testing.assert_allclose(features[0, 30:, 0, 0], [1, 0, np.sin(angle), np.cos(angle)], atol=1e-7)

    def test_timestamp_validation(self):
        for times, targets in [
            (self.times[::-1], [self.times[2]]),
            ([*self.times[:-1], self.times[-2]], [self.times[2]]),
            (self.times, ["2024070105"]),
            (self.times, ["2024-07-01 06:00"]),
        ]:
            with self.subTest(times=times, targets=targets), self.assertRaises(ValueError):
                prepare_inputs(self.source, times, targets)

    def test_operational_coverage_rejects_missing_future_lag(self):
        times = [f"20240701{h:02d}" for h in range(9)]
        source = np.zeros((9, 17, 13, 4), dtype=np.float32)
        validate_coverage(source, times, [times[6]])
        with self.assertRaisesRegex(CoverageError, r"t\+2"):
            validate_coverage(source[:-1], times[:-1], [times[6]])

    def test_wrf_orientation_and_channels(self):
        x, y = np.meshgrid(np.linspace(-1, 1, 35), np.linspace(1, -1, 70))
        grid = np.stack([x, y], axis=-1).astype(np.float32)
        source = np.broadcast_to(
            np.arange(17, dtype=np.float32)[None, :, None, None] * 100
            + np.arange(13, dtype=np.float32)[None, None, :, None] * 4
            + np.arange(4, dtype=np.float32), (1, 17, 13, 4)
        ).copy()
        out = upsample_gfs(source, grid)
        self.assertEqual(out.shape, (1, 70, 35, 4))
        np.testing.assert_array_equal(out[0, 0, 0], [1600, 1601, 1602, 1603])
        np.testing.assert_array_equal(out[0, -1, -1], [48, 49, 50, 51])

    def test_invalid_model_input_and_output_arrays(self):
        with self.assertRaises(ValueError):
            prepare_inputs(self.source[:, :-1], self.times, [self.times[2]])
        source = self.source.copy()
        source[2, 0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            prepare_inputs(source, self.times, [self.times[2]])
        prediction = np.zeros((1, 70, 35, 4), dtype=np.float32)
        prediction[..., 1] = 273.15
        with self.assertRaisesRegex(ValueError, "forma incorrecta"):
            validate_prediction(prediction[:, :-1], 1)
        prediction[0, 0, 0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "no finitos"):
            validate_prediction(prediction, 1)


class EnsembleTests(unittest.TestCase):
    def test_architectures_preserve_mos_and_checkpoint_layout(self):
        stats = {key: np.zeros(shape, dtype=np.float32) for key, shape in STAT_SHAPES.items()}
        stats["cy"][6] = 4
        stats["cx"][6] = 1
        stats["slope"][..., 1, 3] = 2
        grid = np.zeros((70, 35, 2), dtype=np.float32)
        geo = np.zeros((11, 70, 35), dtype=np.float32)
        current = torch.full((1, 70, 35, 4), 7.0)
        for branch in BRANCHES:
            for architecture in ARCHS:
                with self.subTest(branch=branch, architecture=architecture):
                    model = make_model(stats, grid, geo, branch, architecture)
                    keys = model.state_dict()
                    self.assertEqual(keys["encoder.0.weight"].shape[1], 34)
                    if branch == "wind":
                        self.assertEqual(keys["head.2.out.weight"].shape[0], 2)
                    else:
                        self.assertEqual(keys["head.3.2.weight"].shape[0], 1)
                    mos = model.mos(current, torch.tensor([6]))
                    self.assertEqual(tuple(mos.shape), (1, 70, 35, 4))
                    np.testing.assert_array_equal(mos[0, 0, 0].numpy(), [4, 4, 4, 16])

    def test_frozen_architecture_mix(self):
        unet = np.asarray([40, 280, -4, 8], dtype=np.float32)[None, None, None, :]
        fno = np.asarray([20, 260, 4, 16], dtype=np.float32)[None, None, None, :]
        expected = fno + (unet - fno) * W15
        np.testing.assert_allclose(blend_architectures(unet, fno), expected, rtol=1e-6)

    def test_frozen_wind_mix(self):
        core = np.asarray([40, 280, -4, 8], dtype=np.float32)[None, None, None, :]
        wind = np.asarray([20, 260, 4, 16], dtype=np.float32)[None, None, None, :]
        actual = mix_core_wind(core, wind, ALPHA_WIND)
        np.testing.assert_array_equal(actual[..., :2], core[..., :2])
        np.testing.assert_allclose(actual.ravel()[2:], [-4 + 8 * 0.3875877325, 8 + 8 * 0.2946333766])

    def test_physical_output_and_frost(self):
        values = torch.tensor([[-2, 274, -9, 4], [120, 272, 6, -2]], dtype=torch.float32)
        unclipped = values[:, None, None, :].expand(2, 70, 35, 4)
        output = clip_physical(unclipped).numpy()
        validate_prediction(output, 2)
        np.testing.assert_array_equal(output[:, 0, 0, 0], [0, 100])
        np.testing.assert_array_equal(output[:, 0, 0, 1:], values[:, 1:].numpy())
        minimum, times, frost = alerta_heladas(output, ["2024070101", "2024070102"])
        self.assertTrue(np.all(minimum < 0) and frost.all())
        self.assertTrue(np.all(times == "2024070102"))
        # El indicador también debe funcionar cuando solo está disponible GFS (17×13).
        gfs = np.zeros((2, 17, 13, 4), dtype=np.float32)
        gfs[..., 1] = 272.0
        gfs_minimum, _, gfs_frost = alerta_heladas(gfs, ["2024070101", "2024070102"])
        self.assertEqual(gfs_minimum.shape, (17, 13))
        self.assertTrue(gfs_frost.all())
        with self.assertRaises(ValueError):
            validate_prediction(unclipped.numpy(), 2)

    def test_missing_package_and_members(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(ArtifactError, "No encuentro"):
                A22Artifacts(root / "missing.zip")
            with self.assertRaises(ArtifactError) as caught:
                A22Artifacts(root)
            for b in BRANCHES:
                for a in ARCHS:
                    for s in FINAL_SEEDS:
                        self.assertIn(member_name(b, a, s), str(caught.exception))


class ProviderTests(unittest.TestCase):
    @staticmethod
    def response(lat, lon, stamp="2024-07-01T06:00"):
        return {
            "latitude": lat, "longitude": lon,
            "hourly": {"time": [stamp], "temperature_2m": [0],
                       "relative_humidity_2m": [lon + 150], "wind_speed_10m": [3],
                       "wind_direction_10m": [270]},
        }

    def test_all_cells_as_shape_and_units(self):
        def fetch(lats, lons, *args, **kwargs):
            self.assertTrue(kwargs["native_grid"])
            return [self.response(lat, lon) for lat, lon in zip(lats, lons)]

        with patch("app.gfs_forecast._fetch_chunk", side_effect=fetch):
            x, times = get_gfs_forecast(native_grid=True)
        self.assertEqual(x.shape, (1, 17, 13, 4))
        self.assertEqual(times.tolist(), ["2024070106"])
        np.testing.assert_allclose(x[0, 0, 0], [LONS[0] + 150, 273.15, 3, 0], atol=1e-5)
        np.testing.assert_allclose(x[0, -1, -1], [LONS[-1] + 150, 273.15, 3, 0], atol=1e-5)
        self.assertGreater(LATS[0], LATS[-1])

    def test_rejects_incomplete_grid_and_mismatched_axes(self):
        with patch("app.gfs_forecast._fetch_chunk", return_value=[]):
            with self.assertRaisesRegex(ValueError, "grilla GFS incompleta"):
                get_gfs_forecast(native_grid=True)
        for reason, reply in [
            ("ejes horarios", self.response(LATS[0], LONS[1], "2024-07-01T07:00")),
            ("Celda GFS inesperada", self.response(LATS[0], LONS[0])),
        ]:
            with self.subTest(reason=reason):
                with patch("app.gfs_forecast._fetch_chunk", return_value=[
                    self.response(LATS[0], LONS[0]), reply,
                ]):
                    with self.assertRaisesRegex(ValueError, reason):
                        get_gfs_forecast(native_grid=True, chunk=2)

    def test_native_grid_drops_incomplete_hour_with_matching_timestamp(self):
        def fetch(lats, lons, *args, **kwargs):
            replies = [self.response(lat, lon) for lat, lon in zip(lats, lons)]
            for reply in replies:
                hourly = reply["hourly"]
                hourly["time"].append("2024-07-01T07:00")
                for key in hourly.keys() - {"time"}:
                    hourly[key].append(hourly[key][0])
                if reply["latitude"] == LATS[0] and reply["longitude"] == LONS[0]:
                    hourly["temperature_2m"][0] = None
            return replies

        with patch("app.gfs_forecast._fetch_chunk", side_effect=fetch):
            values, times = get_gfs_forecast(native_grid=True)
        self.assertEqual(times.tolist(), ["2024070107"])
        self.assertEqual(values.shape, (1, 17, 13, 4))
        self.assertTrue(np.isfinite(values).all())

    def test_native_grid_rejects_non_hourly_timestamp(self):
        def fetch(lats, lons, *args, **kwargs):
            return [self.response(lat, lon, "2024-07-01T06:15") for lat, lon in zip(lats, lons)]

        with patch("app.gfs_forecast._fetch_chunk", side_effect=fetch):
            with self.assertRaisesRegex(ValueError, "cadencia horaria UTC"):
                get_gfs_forecast(native_grid=True)


class OperationalCacheTests(unittest.TestCase):
    def test_reuses_valid_cache_and_refreshes_expired_or_incomplete_cache(self):
        now = datetime(2024, 7, 1, 6, 35, tzinfo=timezone.utc)
        times = np.asarray([f"20240701{h:02d}" for h in range(10)])
        source = np.zeros((len(times), 17, 13, 4), dtype=np.float32)
        replacement = source + 1
        for scenario in ("fresh", "expired", "incomplete"):
            with self.subTest(scenario=scenario), TemporaryDirectory() as tmp:
                path = Path(tmp) / "cache.npz"
                last = -2 if scenario == "incomplete" else len(times)
                np.savez_compressed(path, X=source[:last], times=times[:last], metadata=cache_metadata())
                age = 3601 if scenario == "expired" else 5
                os.utime(path, (now.timestamp() - age,) * 2)
                with (
                    patch("app.pronostico_operativo.datetime") as clock,
                    patch("app.pronostico_operativo.time.time", return_value=now.timestamp()),
                    patch("app.pronostico_operativo.get_gfs_forecast", return_value=(replacement, times)) as fetch,
                ):
                    clock.now.return_value = now
                    values, stamps, targets = get_operational_inputs(2, path)
                np.testing.assert_array_equal(stamps, times)
                np.testing.assert_array_equal(targets, ["2024070106", "2024070107"])
                if scenario == "fresh":
                    fetch.assert_not_called()
                    np.testing.assert_array_equal(values, source)
                else:
                    fetch.assert_called_once_with(forecast_hours=4, past_hours=7, native_grid=True)
                    np.testing.assert_array_equal(values, replacement)
                    with np.load(path, allow_pickle=False) as saved:
                        np.testing.assert_array_equal(saved["X"], replacement)
                        np.testing.assert_array_equal(saved["times"], times)

    def test_corrupt_recent_cache_is_replaced_only_after_valid_download(self):
        now = datetime(2024, 7, 1, 6, 35, tzinfo=timezone.utc)
        times = np.asarray([f"20240701{h:02d}" for h in range(10)])
        source = np.zeros((len(times), 17, 13, 4), dtype=np.float32)
        broken = b"PK\x03\x04 truncated"
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache.npz"
            path.write_bytes(broken)
            os.utime(path, (now.timestamp(),) * 2)
            with (
                patch("app.pronostico_operativo.datetime") as clock,
                patch("app.pronostico_operativo.time.time", return_value=now.timestamp()),
                patch("app.pronostico_operativo.get_gfs_forecast") as fetch,
            ):
                clock.now.return_value = now
                fetch.side_effect = OSError("descarga interrumpida")
                with self.assertRaisesRegex(OSError, "descarga interrumpida"):
                    fetch_operational_inputs(2, path)
                self.assertEqual(path.read_bytes(), broken)
                self.assertEqual(list(Path(tmp).iterdir()), [path])

                fetch.side_effect = None
                fetch.return_value = (source, times)
                values, stamps, targets = fetch_operational_inputs(2, path)
                self.assertEqual(fetch.call_count, 2)
                np.testing.assert_array_equal(targets, ["2024070106", "2024070107"])
                with np.load(path, allow_pickle=False) as saved:
                    np.testing.assert_array_equal(saved["X"], values)
                    np.testing.assert_array_equal(saved["times"], stamps)

    def test_interrupted_write_preserves_previous_cache(self):
        now = datetime(2024, 7, 1, 6, 35, tzinfo=timezone.utc)
        times = np.asarray([f"20240701{h:02d}" for h in range(10)])
        source = np.zeros((len(times), 17, 13, 4), dtype=np.float32)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cache.npz"
            np.savez_compressed(path, X=source, times=times)
            original = path.read_bytes()
            os.utime(path, (now.timestamp() - 3601,) * 2)

            def interrupted(temporary, **arrays):
                temporary.write_bytes(b"partial")
                raise OSError("escritura interrumpida")

            with (
                patch("app.pronostico_operativo.datetime") as clock,
                patch("app.pronostico_operativo.time.time", return_value=now.timestamp()),
                patch("app.pronostico_operativo.get_gfs_forecast", return_value=(source + 1, times)),
                patch("app.pronostico_operativo.np.savez_compressed", side_effect=interrupted),
            ):
                clock.now.return_value = now
                with self.assertRaisesRegex(OSError, "escritura interrumpida"):
                    fetch_operational_inputs(2, path)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(tmp).iterdir()), [path])


class ArtifactValidationTests(unittest.TestCase):
    def test_validates_config_manifest_and_normalizer(self):
        config = dict.fromkeys(SPEC_KEYS)
        config.update(
            status="completed", version=VERSION, screening_signature=SCREENING_SIGNATURE,
            input_hashes=EXPECTED_HASHES, final_seeds=FINAL_SEEDS, lags=LAGS, branches=BRANCHES,
            architectures=ARCHS, W15=W15.tolist(), alpha_wind=ALPHA_WIND.tolist(),
        )
        spec = {key: config[key] for key in SPEC_KEYS}
        config["signature"] = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
        manifest = dict(signature=config["signature"], version=VERSION, members_expected=20, members_completed=20)
        arrays = dict(
            lags=LAGS, variables=VARS, W15=W15, alpha_wind=ALPHA_WIND,
            grid=np.zeros((70, 35, 2), dtype=np.float32), geo=np.zeros((11, 70, 35), dtype=np.float32),
            geo_mu=np.zeros((11, 1, 1), dtype=np.float32), geo_sd=np.ones((11, 1, 1), dtype=np.float32),
        )
        arrays.update({
            f"{branch}_{key}": np.ones(shape, dtype=np.float32)
            for branch in BRANCHES for key, shape in STAT_SHAPES.items()
        })
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "models").mkdir()
            for branch in BRANCHES:
                for arch in ARCHS:
                    for seed in FINAL_SEEDS:
                        (root / member_name(branch, arch, seed)).touch()
            (root / CONFIG).write_text(json.dumps(config), encoding="utf-8")
            (root / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
            np.savez_compressed(root / NORMALIZATION, **arrays)
            package = A22Artifacts(root)
            self.assertEqual(package.signature, config["signature"])
            self.assertEqual(package.grid.shape, (70, 35, 2))

            (root / CONFIG).write_text(json.dumps(dict(config, signature="modified")), encoding="utf-8")
            with self.assertRaisesRegex(ArtifactError, "configuraci"):
                A22Artifacts(root)
            (root / CONFIG).write_text(json.dumps(config), encoding="utf-8")
            (root / MANIFEST).write_text(json.dumps(dict(manifest, members_completed=19)), encoding="utf-8")
            with self.assertRaisesRegex(ArtifactError, "20 miembros"):
                A22Artifacts(root)
            (root / MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
            np.savez_compressed(root / NORMALIZATION, **dict(arrays, grid=arrays["grid"][:-1]))
            with self.assertRaisesRegex(ArtifactError, "normalización A22: grid"):
                A22Artifacts(root)


if __name__ == "__main__":
    unittest.main()
