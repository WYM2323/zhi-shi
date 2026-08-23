import os, sys, torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from demo.app import build_models, predict_tensors

CKPT = "vendor/weights/omnifood8k/ckpt_best.pth"


def test_predict_tensors_returns_five_finite_values():
    device = "cpu"
    models = build_models(CKPT, device)
    rgb = torch.randn(1, 3, 384, 384, device=device)
    depth = torch.randn(1, 3, 384, 384, device=device)
    out = predict_tensors(rgb, depth, models, device)
    assert len(out) == 5
    assert all(torch.isfinite(v).item() for v in out)
    assert all(v.ndim == 0 for v in out)