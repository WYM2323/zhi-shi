"""饮食健康管理 · 一键启动器。

- 自动定位项目根目录与权重；
- 检查依赖缺失并给出引导；
- 自动选择空闲端口（默认 8000 起）；
- 启动后自动打开浏览器；Ctrl+C 停止。
用法：python webapp/launcher.py [--host 127.0.0.1] [--port 0] [--no-browser]
"""

import argparse
import os
import socket
import sys
import threading
import webbrowser

# 冻结模式（PyInstaller exe）下：根目录 = exe 所在目录（vendor/、data/ 都放它旁边）
IFROZEN = getattr(sys, "frozen", False)
if IFROZEN:
    ROOT = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)  # 让相对路径（data/、vendor/）始终基于根目录
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
# 显式加入 vendor 代码目录（打包后不再依赖 site-packages 里的 .pth）
for _sub in ("vendor/OmniFood8K-food", "vendor/Depth-Anything-V2"):
    _p = os.path.join(ROOT, _sub)
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

REQUIRED_MODULES = ["fastapi", "uvicorn", "torch", "transformers",
                    "timm", "pytorch_wavelets", "cv2", "PIL"]
WEIGHTS = [
    "vendor/weights/omnifood8k/ckpt_best.pth",
    "vendor/weights/depth_anything/depth_anything_v2_vitl.pth",
]


def check_ready():
    missing = [m for m in REQUIRED_MODULES if not _importable(m)]
    if missing:
        print("[提示] 缺少依赖: " + ", ".join(missing))
        print("       请先安装: pip install -r webapp/requirements.txt")
        return False
    if not os.path.exists(WEIGHTS[0]) or not os.path.exists(WEIGHTS[1]):
        print("[提示] 缺少模型权重（vendor/weights/ 下）：")
        for w in WEIGHTS:
            print("       " + w)
        return False
    return True


def _importable(name):
    try:
        __import__(name)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"    [诊断] import {name} 失败: {type(e).__name__}: {e}")
        return False


def free_port(preferred=8000):
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return preferred + 20


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=0, help="0=自动选择")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    if not check_ready():
        input("按回车退出…")
        return

    import uvicorn
    from webapp.server import app

    port = args.port or free_port()
    url = f"http://{args.host}:{port}"
    print("=" * 46)
    print("  饮食健康管理 · 智食")
    print(f"  打开: {url}   （按 Ctrl+C 停止）")
    print("=" * 46)

    if not args.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()

    try:
        uvicorn.run(app, host=args.host, port=port, log_level="warning")
    except KeyboardInterrupt:
        print("\n已停止。")


if __name__ == "__main__":
    main()
