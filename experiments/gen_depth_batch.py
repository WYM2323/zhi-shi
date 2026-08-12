"""为 nutrition8K 的 train/test 场景批量生成 rgb-d.png（Depth-Anything-V2）。
用法: python experiments/gen_depth_batch.py --split test --data-root data/omnifood8k/0-OminiFood8k
"""
import argparse
import os
import sys

import cv2
import numpy as np
import torch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["train", "test"], default="test")
    ap.add_argument("--data-root", default="data/omnifood8k/0-OminiFood8k")
    ap.add_argument("--depth-ckpt", default="vendor/weights/depth_anything/depth_anything_v2_vitl.pth")
    ap.add_argument("--encoder", default="vitl")
    ap.add_argument("--input-size", type=int, default=518)
    ap.add_argument("--limit", type=int, default=0, help="0=处理全部")
    args = ap.parse_args()

    sys.path.insert(0, "vendor/Depth-Anything-V2")
    from depth_anything_v2.dpt import DepthAnythingV2

    configs = {
        "vits": {"encoder": "vits", "features": 64, "out_channels": [48, 96, 192, 384]},
        "vitb": {"encoder": "vitb", "features": 128, "out_channels": [96, 192, 384, 768]},
        "vitl": {"encoder": "vitl", "features": 256, "out_channels": [256, 512, 1024, 1024]},
        "vitg": {"encoder": "vitg", "features": 384, "out_channels": [1536, 1536, 1536, 1536]},
    }
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = DepthAnythingV2(**configs[args.encoder]).to(device).eval()
    model.load_state_dict(torch.load(args.depth_ckpt, map_location="cpu"))

    split_file = os.path.join(args.data_root, f"{args.split}_new333.txt")
    with open(split_file, "r", encoding="utf-8", errors="replace") as f:
        ids = [ln.split()[0] for ln in f if ln.strip()]

    done = 0
    for i, sid in enumerate(ids):
        if args.limit and i >= args.limit:
            break
        scene = os.path.join(args.data_root, "8036", sid)
        rgb = os.path.join(scene, "camera_4.jpg")
        out = os.path.join(scene, "rgb-d.png")
        if os.path.exists(out):
            continue
        raw = model.infer_image(cv2.imread(rgb), input_size=args.input_size)
        raw = (raw - raw.min()) / (raw.max() - raw.min() + 1e-8)
        gray = (raw * 255).astype(np.uint8)
        cv2.imwrite(out, cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO))
        done += 1
        if done % 100 == 0:
            print(f"generated {done}/{min(len(ids), args.limit) if args.limit else len(ids)}")

    print(f"done, generated {done} depth maps")


if __name__ == "__main__":
    main()