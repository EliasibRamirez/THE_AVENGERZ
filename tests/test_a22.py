from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import torch

from app.ejemplo_producto import alerta_heladas
from app.gfs_forecast import LATS, LONS, get_gfs_forecast
from app.modelo.arquitecturas import clip_physical, make_model
from app.modelo.artefactos import A22Artifacts, ArtifactError, STAT_SHAPES, member_name
from app.modelo.contrato import ALPHA_WIND, ARCHS, BRANCHES, FINAL_SEEDS, W15
from app.modelo.mezcla import blend_architectures, mix_core_wind, validate_prediction
from app.modelo.preprocesamiento import make_features, prepare_inputs, upsample_gfs
from app.servicios_a22 import CoverageError, validate_coverage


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


if __name__ == "__main__":
    unittest.main()
