"""Configuración congelada del notebook A22 Final Refit."""

import numpy as np

VERSION = "A22_Acore_WindIntegrated_FinalRefit"


VARS = ["RH", "T", "U", "V"]


ARCHS = ["UNet", "FNO"]


BRANCHES = ["core", "wind"]


FINAL_SEEDS = [123, 1132, 2141, 3150, 4159]


LAGS = [0, 1, 2, -1, -2, 6]


PRED_BATCH = 24


W15 = np.array([0.44175246357917786, 0.6129471063613892,
                0.6989137530326843, 0.5718318819999695], dtype=np.float32)


SCREENING_SIGNATURE = "221dee3d68fec4f1de9166f3fbd3d4557bc8715c1e564580443f327135117fed"


ALPHA_WIND = np.array(
    [0.0, 0.0, 0.38758773253941603, 0.29463337655239796],
    dtype=np.float32
)


EXPECTED_HASHES = {
    "train.npz": "f5120b7a7cf5661e8e4143a726f2d22d13905d11d878afb60c8ff5cd02444844",
    "test.npz": "97894492e5caae72e45b09f0d4d8bd87e03c12e5029f33d276b353870aa5c0bd",
    "static.npz": "0e181ff372a9a33fdbbcede81da6ddd2da8208f15b94594d78d3f10464852165",
    "sample_submission.csv": "507d20c815b09f253b43696dc611312355672f1552d2b313e940b32f7f0ca6a7",
}

W15.setflags(write=False)
ALPHA_WIND.setflags(write=False)
