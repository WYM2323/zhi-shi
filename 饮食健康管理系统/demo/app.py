import argparse, os, sys

import torch
import torchvision.transforms as T
from PIL import Image

REPO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor", "OmniFood8K-food")
sys.path.insert(0, REPO)

from model.myswinb import SwinTransformer
from model.convnext1 import convnext_small
from model import dual_swin_convnext
from modules.adapter import DepthAdapterV4
from modules.fusion import FeatureFusionNetwork222_Mask

MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]
RESIZE = 384  # 与 utils/utils_data222.py 中 nutrition8K 分支一致（518 或 384，以 Task 9 记录为准）


def build_models(ckpt_path, device="cpu"):
    net = SwinTransformer().to(device)
    net2 = convnext_small(pretrained=False, in_22k=False).to(device)
    net_cat = dual_swin_convnext.FusionNet_3Branch_UNet_FFT().to(device)
    adapter = DepthAdapterV4(in_ch=3, base_ch=32).to(device)
    heads = [
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.05).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
    ]
    ckpt = torch.load(ckpt_path, map_location=device)
    net.load_state_dict(ckpt["net"], strict=False)
    net2.load_state_dict(ckpt["net2"], strict=False)
    net_cat.load_state_dict(ckpt["net_cat"], strict=False)
    adapter.load_state_dict(ckpt["adapter"], strict=False)
    for i, head in enumerate(heads):
        head.load_state_dict(ckpt[f"pre_net{i + 1}"], strict=False)
    return {"net": net, "net2": net2, "net_cat": net_cat, "adapter": adapter, "heads": heads}


def predict_tensors(rgb, depth, models, device="cpu"):
    net, net2, net_cat, adapter, heads = (
        models["net"], models["net2"], models["net_cat"], models["adapter"], models["heads"])
    with torch.no_grad():
        r0, r1, r2, r3, r4 = net(rgb)
        d1, d2, d3, d4 = net2(adapter(depth))
        o1, o2, o3, o4 = net_cat([r1, r2, r3, r4], [d1, d2, d3, d4])
        return [head(o1, o2, o3, o4).squeeze() for head in heads]


def predict_file(rgb_path, depth_path, models, device="cpu"):
    tf = T.Compose([T.Resize((RESIZE, RESIZE)), T.ToTensor(), T.Normalize(MEAN, STD)])
    rgb = tf(Image.open(rgb_path).convert("RGB")).unsqueeze(0).to(device)
    depth = tf(Image.open(depth_path).convert("RGB")).unsqueeze(0).to(device)
    cal, mass, fat, carb, prot = predict_tensors(rgb, depth, models, device)
    return {
        "热量 (kcal)": round(cal.item(), 1),
        "质量 (g)": round(mass.item(), 1),
        "脂肪 (g)": round(fat.item(), 1),
        "碳水 (g)": round(carb.item(), 1),
        "蛋白质 (g)": round(prot.item(), 1),
    }


def make_depth(rgb_path, out_path, depth_ckpt, device="cpu", encoder="vitl"):
    """用 Depth-Anything-V2 为任意 RGB 图生成深度图（官方 Spectral_r 配色→BGR 保存）。

    配色对齐官方 run.py（matplotlib Spectral_r）：训练/评估口径一致，精度更高
    （详见 notes/06-depth-preproc.md：完整测试集 Calories PMAE 9.98%→8.46%）。
    """
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "vendor", "Depth-Anything-V2"))
    import cv2
    import numpy as np
    from depth_anything_v2.dpt import DepthAnythingV2
    configs = {
        "vits": {"encoder": "vits", "features": 64, "out_channels": [48, 96, 192, 384]},
        "vitb": {"encoder": "vitb", "features": 128, "out_channels": [96, 192, 384, 768]},
        "vitl": {"encoder": "vitl", "features": 256, "out_channels": [256, 512, 1024, 1024]},
        "vitg": {"encoder": "vitg", "features": 384, "out_channels": [1536, 1536, 1536, 1536]},
    }
    model = DepthAnythingV2(**configs[encoder]).to(device).eval()
    model.load_state_dict(torch.load(depth_ckpt, map_location="cpu"))
    raw = model.infer_image(cv2.imread(rgb_path), input_size=518)
    raw = (raw - raw.min()) / (raw.max() - raw.min()) * 255.0
    depth = raw.astype(np.uint8)
    import matplotlib
    cmap = matplotlib.colormaps.get_cmap("Spectral_r")
    depth = (cmap(depth)[:, :, :3] * 255)[:, :, ::-1].astype(np.uint8)  # RGB→BGR 保存
    cv2.imwrite(out_path, depth)
    return out_path


if __name__ == "__main__":
    import gradio as gr
    parser = argparse.ArgumentParser()
    parser.add_argument("--ckpt", default="vendor/weights/omnifood8k/ckpt_best.pth")
    parser.add_argument("--depth-ckpt", default="vendor/weights/depth_anything/depth_anything_v2_vitl.pth")
    parser.add_argument("--device", default="cuda:0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--share", action="store_true")
    args = parser.parse_args()

    models = build_models(args.ckpt, args.device)

    def run(rgb_path):
        import tempfile
        depth_path = make_depth(rgb_path, os.path.join(tempfile.gettempdir(), "demo_depth.png"),
                                args.depth_ckpt, args.device)
        return predict_file(rgb_path, depth_path, models, args.device)

    gr.Interface(
        fn=run,
        inputs=gr.Image(type="filepath", label="上传食物图片"),
        outputs=gr.JSON(label="营养预测"),
        title="OmniFood8K 营养估算 demo",
    ).launch(share=args.share)