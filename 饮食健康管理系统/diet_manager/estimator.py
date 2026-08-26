"""估算层：复用 demo 模型，加入 EXIF 旋转修正。"""

import os
import sys
import tempfile

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# vendor 定位：应用目录下的 vendor，回退到上一级（与复现项目共用权重/模型代码）
VENDOR = os.path.join(ROOT, "vendor")
if not os.path.isdir(VENDOR):
    parent_vendor = os.path.join(ROOT, "..", "vendor")
    if os.path.isdir(parent_vendor):
        VENDOR = os.path.abspath(parent_vendor)
for _sub in ("OmniFood8K-food", "Depth-Anything-V2"):
    _p = os.path.join(VENDOR, _sub)
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_CKPT = os.path.join(VENDOR, "weights", "omnifood8k", "ckpt_best.pth")
DEFAULT_DEPTH_CKPT = os.path.join(VENDOR, "weights", "depth_anything", "depth_anything_v2_vitl.pth")


def _load_demo():
    from demo.app import build_models as _b, make_depth as _m, predict_file as _p
    return _b, _m, _p


def build_models(ckpt_path, device):
    _b, _, _ = _load_demo()
    return _b(ckpt_path, device)


def _exif_corrected_temp(rgb_path):
    """读取图片并校正 EXIF 方向，返回经修正的临时 RGB 图路径。"""
    img = Image.open(rgb_path)
    # 自动应用方向信息（旋转/镜像），避免手机竖拍被理解成横图
    img = ImageOps.exif_transpose(img)
    if img.mode != "RGB":
        img = img.convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    tmp.close()
    img.save(tmp.name, quality=95)
    return tmp.name


def estimate_from_image(rgb_path, models, device, depth_ckpt=None):
    """对单张 RGB 食物图估算营养，返回 dict（calories/mass/fat/carb/protein）。"""
    depth_ckpt = depth_ckpt or os.environ.get("DIET_DEPTH_CKPT", DEFAULT_DEPTH_CKPT)
    _, make_depth, predict_file = _load_demo()
    corrected = _exif_corrected_temp(rgb_path)
    try:
        depth_path = make_depth(corrected, os.path.join(tempfile.gettempdir(), "diet_depth.png"),
                                depth_ckpt, device)
        result = predict_file(corrected, depth_path, models, device)
        return {
            "calories": float(result["热量 (kcal)"]),
            "mass": float(result["质量 (g)"]),
            "fat": float(result["脂肪 (g)"]),
            "carb": float(result["碳水 (g)"]),
            "protein": float(result["蛋白质 (g)"]),
        }
    finally:
        try:
            if os.path.exists(corrected):
                os.remove(corrected)
        except OSError:
            pass
