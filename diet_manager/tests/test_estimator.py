import os

from diet_manager.estimator import estimate_from_image, build_models


def test_build_models_and_estimate_smoke():
    """冒烟：仅当设置了权重/图片环境变量时跑真推理，否则跳过（视为通过）。"""
    ckpt = os.environ.get("DIET_CKPT", "vendor/weights/omnifood8k/ckpt_best.pth")
    rgb = os.environ.get("DIET_TEST_RGB", "")
    if not ckpt or not rgb or not os.path.exists(ckpt) or not os.path.exists(rgb):
        return
    import torch
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    models = build_models(ckpt, device)
    out = estimate_from_image(rgb, models, device)
    for k in ("calories", "mass", "fat", "carb", "protein"):
        assert k in out
        assert isinstance(out[k], float)
