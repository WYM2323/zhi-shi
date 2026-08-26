# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 打包配置：把后端+前端+依赖打成 onedir 应用（模型权重 4.6GB 放在 exe 旁，不打进包内）
# 用法：python -m PyInstaller diet_app.spec --noconfirm
import os
import sys
from PyInstaller.utils.hooks import collect_all, copy_metadata

ROOT = os.path.abspath(".")

datas = [("webapp/static", "webapp/static")]
binaries = []
hiddenimports = [
    "depth_anything_v2.dpt",
    "pytorch_wavelets.dtcwt.coeffs",
]

# 包元数据（transformers 等运行时用 importlib.metadata 校验依赖版本）
for pkg in ("regex", "tokenizers", "safetensors", "transformers", "timm", "packaging"):
    records = copy_metadata(pkg)
    datas += records if isinstance(records, list) else list(records)

# 强制完整收集 cv2（默认只收集了 ffmpeg dll，包体缺失会报 config.py 错误）
cv2_data, cv2_bin, cv2_hid = collect_all("cv2")
datas += cv2_data
binaries += cv2_bin
hiddenimports += cv2_hid

# conda 环境的 Library/bin DLL（torch 依赖可能在其中，如 openmp/msvc 运行库）
conda_bin = os.path.join(sys.base_prefix, "Library", "bin")
if os.path.isdir(conda_bin):
    for f in os.listdir(conda_bin):
        if f.lower().endswith(".dll"):
            binaries.append((os.path.join(conda_bin, f), "Library/bin"))

a = Analysis(
    ["webapp/launcher.py"],
    pathex=[
        ROOT,
        os.path.join(ROOT, "vendor", "OmniFood8K-food"),
        os.path.join(ROOT, "vendor", "Depth-Anything-V2"),
    ],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=["packaging/pyi_rth_dllpaths.py"],
    excludes=["open3d", "gradio", "matplotlib", "tkinter", "pytest", "IPython"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="智食",
    debug=False,
    console=True,
    uac_admin=False,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="智食",
)
