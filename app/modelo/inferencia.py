"""Predicción A22 con promedios por semilla y las mezclas del notebook."""

import numpy as np
import torch

from .arquitecturas import clip_physical, make_model
from .contrato import ALPHA_WIND, ARCHS, BRANCHES, FINAL_SEEDS, PRED_BATCH
from .mezcla import blend_architectures, mix_core_wind, validate_prediction
from .preprocesamiento import make_features, prepare_inputs, upsample_gfs


class A22Ensemble:
    def __init__(self, artifacts, device=None):
        self.artifacts = artifacts
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        if self.device.type == "cuda":
            torch.backends.cudnn.benchmark = False
            torch.backends.cudnn.deterministic = True
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True

    def predict_components(self, source, times, target_times):
        source, targets, ids, masks = prepare_inputs(source, times, target_times)
        current = upsample_gfs(source[ids[0]], self.artifacts.grid)
        hours = np.asarray(targets.hour, dtype=np.int64)
        branches = {}
        for branch in BRANCHES:
            stats = self.artifacts.stats[branch]
            features = make_features(source, ids, masks, targets, stats["mu"], stats["sd"])
            architectures = {}
            for arch in ARCHS:
                # Mismo orden y reducción que np.mean(np.stack(...), axis=0),
                # sin mantener una lista y una segunda copia de los cinco miembros.
                member_predictions = np.empty(
                    (len(FINAL_SEEDS), len(targets), 70, 35, 4), dtype=np.float32,
                )
                for member_index, seed in enumerate(FINAL_SEEDS):
                    model = make_model(stats, self.artifacts.grid, self.artifacts.geo, branch, arch)
                    self.artifacts.load_member(model, branch, arch, seed)
                    model.to(self.device).eval()
                    member_predictions[member_index] = self._predict_member(model, features, current, hours)
                    del model
                architectures[arch] = np.mean(member_predictions, axis=0).astype(np.float32)
                del member_predictions
            branches[branch] = blend_architectures(architectures["UNet"], architectures["FNO"])
        final = mix_core_wind(branches["core"], branches["wind"], ALPHA_WIND)
        for pred in (*branches.values(), final):
            validate_prediction(pred, len(targets))
        return {**branches, "prediction": final}

    def predict(self, source, times, target_times):
        return self.predict_components(source, times, target_times)["prediction"]

    @torch.inference_mode()
    def _predict_member(self, model, features, current, hours):
        predictions = []
        for start in range(0, len(hours), PRED_BATCH):
            batch = slice(start, start + PRED_BATCH)
            x = torch.as_tensor(features[batch], device=self.device)
            c = torch.as_tensor(current[batch], device=self.device)
            h = torch.as_tensor(hours[batch], device=self.device)
            predictions.append(clip_physical(model(x, c, h)).cpu().numpy())
        return np.concatenate(predictions, axis=0).astype(np.float32)
