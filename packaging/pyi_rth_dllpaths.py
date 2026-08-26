# -*- mode: python ; coding: utf-8 -*-
# PyInstaller runtime hook：优先把 torch/lib 与 conda Library/bin 加入 DLL 搜索路径，
# 避免打包版 c10.dll 等找不到依赖 DLL（WinError 1114）。
import os
import sys

base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
for sub in ("torch/lib", "Library/bin"):
    p = os.path.join(base, sub)
    if os.path.isdir(p):
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(p)
            except OSError:
                pass
        path = os.environ.get("PATH", "")
        os.environ["PATH"] = p + os.pathsep + path
