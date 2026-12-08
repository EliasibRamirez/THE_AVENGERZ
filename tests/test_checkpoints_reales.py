import json
from pathlib import Path
import unittest

import numpy as np
import torch

from app.modelo.adaptador_a22 import A22Predictor
from app.modelo.arquitecturas import make_model
from app.modelo.artefactos import A22Artifacts, sha256_file
from app.modelo.contrato import ARCHS, BRANCHES, FINAL_SEEDS
from app.modelo.inferencia import A22Ensemble
from app.modelo.mezcla import validate_prediction
from app.modelo.preprocesamiento import prepare_inputs
from app.servicios_a22 import load_geography


ROOT = Path(__file__).resolve().parents[1]


class RealCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.predictor = A22Predictor.from_environment()
        if not cls.predictor.artifacts.is_file() or not cls.predictor.static.is_file():
            raise unittest.SkipTest("Se requieren los pesos del Release y static.npz autorizado.")
        cls.artifacts = A22Artifacts(cls.predictor.artifacts)
        load_geography(cls.predictor.static, cls.artifacts)
        torch.set_num_threads(2)

    def test_all_twenty_original_checkpoints_load_strictly_and_keep_hashes(self):
        manifest = json.loads((ROOT / "models/A22_CHECKPOINTS_SHA256.json").read_text(encoding="utf-8"))
        import hashlib
        loaded = []
        for branch in BRANCHES:
            for arch in ARCHS:
                for seed in FINAL_SEEDS:
                    name = f"models/{branch}_{arch}_s{seed}.pt"
                    self.assertEqual(hashlib.sha256(self.artifacts.read(name)).hexdigest(), manifest["files"][name])
                    model = make_model(self.artifacts.stats[branch], self.artifacts.grid, self.artifacts.geo, branch, arch)
                    self.artifacts.load_member(model, branch, arch, seed)
                    loaded.append(name)
        self.assertEqual(len(set(loaded)), 20)

    def test_real_inference_from_archived_gfs(self):
        path = ROOT / "app/salidas/a22/gfs_a22.npz"
        if not path.is_file():
            self.skipTest("No hay una consulta GFS archivada localmente.")
        before = sha256_file(path)
        with np.load(path, allow_pickle=False) as data:
            source, times = data["X"], data["times"]
        _, _, _, masks = prepare_inputs(source, times, times)
        targets = times[masks.all(axis=0)][:2]
        self.assertEqual(len(targets), 2)
        values = A22Ensemble(self.artifacts, device="cpu").predict(source, times, targets)
        validate_prediction(values, 2)
        self.assertEqual(values.shape, (2, 70, 35, 4))
        self.assertEqual(before, sha256_file(path))
