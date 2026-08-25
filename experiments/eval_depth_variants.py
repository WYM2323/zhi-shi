"""在自定义深度图目录上复现 nutrition8K 测试评估，输出 PMAE。

用法（项目根目录）:
  # 用 data 下已有 rgb-d.png（当前 Inferno 配色）测前 300 个测试场景
  python experiments/eval_depth_variants.py --limit 300

  # 用指定配色的深度图目录测前 300 个测试场景
  python experiments/eval_depth_variants.py --limit 300 --depth-dir experiments/outputs/depth_variants/spectral

评估与 vendor/OmniFood8K-food/test.py 一致：预处理 Resize(384,384)+ImageNet 归一化，
PMAE = 绝对误差和 / 标签和。
"""
import argparse
import os
import sys

import numpy as np
import torch
import torch.nn.functional as F
from torchvision import transforms
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.join(ROOT, "vendor", "OmniFood8K-food")
sys.path.insert(0, REPO)

from model import dual_swin_convnext
from model.convnext1 import convnext_small
from model.myswinb import SwinTransformer
from modules.fusion import FeatureFusionNetwork222_Mask
from modules.adapter import DepthAdapterV4

MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]
RESIZE = 384


def build_models(ckpt_path, device):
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
    for i, h in enumerate(heads):
        h.load_state_dict(ckpt[f"pre_net{i + 1}"], strict=False)
    return net, net2, net_cat, adapter, heads


def forward_once(net, net2, net_cat, adapter, heads, inputs, inputs_rgbd):
    output_rgb = net(inputs)
    r0, r1, r2, r3, r4 = output_rgb
    inputs_rgbd = adapter(inputs_rgbd)
    output_hha = net2(inputs_rgbd)
    d1, d2, d3, d4 = output_hha
    outputs_feature = net_cat([r1, r2, r3, r4], [d1, d2, d3, d4])
    o1, o2, o3, o4 = outputs_feature
    preds = []
    for i in range(5):
        out = heads[i](o1, o2, o3, o4)
        p = out.squeeze(-1)
        if p.ndim == 0:
            p = p.unsqueeze(0)
        preds.append(p)
    return preds


def load_subset(args):
    split_file = os.path.join(args.data_root, "test_new333.txt")
    with open(split_file, "r", encoding="utf-8", errors="replace") as f:
        lines = [ln.strip().split() for ln in f if ln.strip()]
    lines = lines[:args.limit]

    tf = transforms.Compose([transforms.Resize((RESIZE, RESIZE)),
                             transforms.ToTensor(),
                             transforms.Normalize(MEAN, STD)])

    samples = []
    for ln in lines:
        sid = ln[0]
        mass = float(ln[1])
        calories = float(ln[2])
        protein = float(ln[3])
        fat = float(ln[4])
        carb = float(ln[5])
        rgb_path = os.path.join(args.data_root, "8036", sid, "camera_4.jpg")
        if args.depth_dir:
            depth_path = os.path.join(args.depth_dir, sid, "rgb-d.png")
        else:
            depth_path = os.path.join(args.data_root, "8036", sid, "rgb-d.png")
        rgb_t = tf(Image.open(rgb_path).convert("RGB"))
        depth_t = tf(Image.open(depth_path).convert("RGB"))
        samples.append((sid, rgb_t, depth_t,
                        np.array([calories, mass, fat, carb, protein], dtype=np.float64)))
    return samples


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="vendor/weights/omnifood8k/ckpt_best.pth")
    ap.add_argument("--data-root", default="data/omnifood8k/0-OminiFood8k")
    ap.add_argument("--depth-dir", default=None)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--device", default="cuda:0" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()

    samples = load_subset(args)
    device = args.device
    net, net2, net_cat, adapter, heads = build_models(args.ckpt, device)
    net.eval(); net2.eval(); net_cat.eval(); adapter.eval()
    for h in heads:
        h.eval()

    # 指标顺序: cal, mass, fat, carb, protein
    ae = np.zeros(5)
    sum_gt = np.zeros(5)
    n = 0
    for i in range(0, len(samples), args.batch_size):
        batch = samples[i:i + args.batch_size]
        ids = [b[0] for b in batch]
        rgb = torch.stack([b[1] for b in batch]).to(device)
        depth = torch.stack([b[2] for b in batch]).to(device)
        labels = np.stack([b[3] for b in batch])  # (b,5)
        with torch.no_grad():
            preds = forward_once(net, net2, net_cat, adapter, heads, rgb, depth)
        for j in range(5):
            pred = preds[j].detach().cpu().numpy()
            ae[j] += np.abs(pred - labels[:, j]).sum()
            sum_gt[j] += labels[:, j].sum()
        n += len(batch)

    pmae = ae / sum_gt * 100.0
    mean_pmae = pmae.mean()
    print("\n================ Depth variant eval ================")
    print(f"dataset      : nutrition8K (subset first {len(samples)})")
    print(f"depth_dir    : {args.depth_dir or '(data/.../rgb-d.png, Inferno)'}")
    print(f"n_samples    : {len(samples)}")
    for name, v in zip(["Calories", "Mass", "Fat", "Carb", "Protein"], pmae):
        print(f"{name:10s} PMAE : {v:.4f} %")
    print(f"Mean PMAE    : {mean_pmae:.4f} %")
    print("====================================================\n")


if __name__ == "__main__":
    main()
