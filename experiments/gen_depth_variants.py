"""为 nutrition8K 测试集子集批量生成不同配色的 rgb-d.png，复刻官方 run.py 配方。

用法（项目根目录）:
  python experiments/gen_depth_variants.py --variant spectral --limit 300
  python experiments/gen_depth_variants.py --variant gray --limit 300

variant 说明:
  spectral : 官方 run.py 使用 matplotlib Spectral_r（源码 cmap = 'Spectral_r'，BGR 保存）
  gray     : 纯灰度（深度值复制到 3 通道）
"""
import argparse
import os
import sys

import cv2
import numpy as np
import torch


def make_model(encoder, depth_ckpt, device):
    sys.path.insert(0, "vendor/Depth-Anything-V2")
    from depth_anything_v2.dpt import DepthAnythingV2
    configs = {
        "vits": {"encoder": "vits", "features": 64, "out_channels": [48, 96, 192, 384]},
        "vitb": {"encoder": "vitb", "features": 128, "out_channels": [96, 192, 384, 768]},
        "vitl": {"encoder": "vitl", "features": 256, "out_channels": [256, 512, 1024, 1024]},
        "vitg": {"encoder": "vitg", "features": 384, "out_channels": [1536, 1536, 1536, 1536]},
    }
    model = DepthAnythingV2(**configs[encoder]).to(device).eval()
    model.load_state_dict(torch.load(depth_ckpt, map_location="cpu"))
    return model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["spectral", "gray"], default="spectral")
    ap.add_argument("--data-root", default="data/omnifood8k/0-OminiFood8k")
    ap.add_argument("--depth-ckpt", default="vendor/weights/depth_anything/depth_anything_v2_vitl.pth")
    ap.add_argument("--encoder", default="vitl")
    ap.add_argument("--input-size", type=int, default=518)
    ap.add_argument("--limit", type=int, default=300, help="处理前 N 个测试场景")
    ap.add_argument("--out-root", default="experiments/outputs/depth_variants")
    args = ap.parse_args()

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = make_model(args.encoder, args.depth_ckpt, device)

    split_file = os.path.join(args.data_root, "test_new333.txt")
    with open(split_file, "r", encoding="utf-8", errors="replace") as f:
        ids = [ln.split()[0] for ln in f if ln.strip()]
    ids = ids[:args.limit]

    import matplotlib
    cmap = matplotlib.colormaps.get_cmap("Spectral_r")

    out_root = os.path.join(args.out_root, args.variant)
    os.makedirs(out_root, exist_ok=True)

    done = 0
    for sid in ids:
        scene = os.path.join(args.data_root, "8036", sid)
        rgb = os.path.join(scene, "camera_4.jpg")
        out = os.path.join(out_root, sid, "rgb-d.png")
        if os.path.exists(out):
            done += 1
            continue
        depth = model.infer_image(cv2.imread(rgb), input_size=args.input_size)
        depth = (depth - depth.min()) / (depth.max() - depth.min()) * 255.0
        depth = depth.astype(np.uint8)
        if args.variant == "gray":
            depth = np.repeat(depth[..., np.newaxis], 3, axis=-1)
        else:
            depth = (cmap(depth)[:, :, :3] * 255)[:, :, ::-1].astype(np.uint8)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        cv2.imwrite(out, depth)
        done += 1
        if done % 50 == 0:
            print(f"generated {done}/{len(ids)}")
    print(f"done, {done} depth maps for variant={args.variant} -> {out_root}")


if __name__ == "__main__":
    main()
