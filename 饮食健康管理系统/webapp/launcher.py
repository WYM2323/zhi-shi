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

# vendor 位置：应用目录下的 vendor，回退到上一级（与复现项目共用权重/模型代码）
VENDOR = os.path.join(ROOT, "vendor")
if not os.path.isdir(VENDOR):
    parent_vendor = os.path.join(ROOT, "..", "vendor")
    if os.path.isdir(parent_vendor):
        VENDOR = os.path.abspath(parent_vendor)
# 显式加入 vendor 代码目录（不再依赖 site-packages 里的 .pth）
for _sub in ("OmniFood8K-food", "Depth-Anything-V2"):
    _p = os.path.join(VENDOR, _sub)
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)
# 让权重路径对 server/estimator 生效
os.environ.setdefault("DIET_CKPT", os.path.join(VENDOR, "weights", "omnifood8k", "ckpt_best.pth"))
os.environ.setdefault("DIET_DEPTH_CKPT",
                      os.path.join(VENDOR, "weights", "depth_anything", "depth_anything_v2_vitl.pth"))

REQUIRED_MODULES = ["fastapi", "uvicorn", "torch", "transformers",
                    "timm", "pytorch_wavelets", "cv2", "PIL"]
WEIGHTS = [
    os.path.join(VENDOR, "weights", "omnifood8k", "ckpt_best.pth"),
    os.path.join(VENDOR, "weights", "depth_anything", "depth_anything_v2_vitl.pth"),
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
    # 端口预检：若已被占用（通常是有实例已在运行），给出友好提示而不是 10048 报错
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe.bind((args.host, port))
    except OSError:
        print(f"[提示] 端口 {port} 已被占用 —— 应用可能已经在运行。")
        print("       请直接使用已有窗口 / 浏览器访问；本窗口可以关闭。")
        input("按回车退出…")
        return
    finally:
        probe.close()

    lan_mode = args.host in ("0.0.0.0", "::")
    url = f"http://{args.host}:{port}"
    print("=" * 46)
    print("  饮食健康管理 · 智食")
    if lan_mode:
        # 局域网模式：给手机打印真实访问地址，本地仍开 127.0.0.1 的浏览器
        local_url = f"http://127.0.0.1:{port}"
        print(f"  本机打开: {local_url}")
        print(f"  手机访问: http://{_lan_ip()}:{port}")
        print("  （请确保手机与本机连接同一 Wi-Fi；防火墙需允许）")
        open_url = local_url
    else:
        print(f"  打开: {url}   （按 Ctrl+C 停止）")
        open_url = url
    print("=" * 46)

    if not args.no_browser:
        threading.Thread(target=_open_browser_when_ready,
                         args=(open_url, "127.0.0.1", port),
                         daemon=True).start()

    try:
        uvicorn.run(app, host=args.host, port=port, log_level="warning")
    except KeyboardInterrupt:
        print("\n已停止。")


def _lan_ip():
    """尽力获取本机局域网 IP（UDP 探测，不实际发包）。"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def _open_browser_when_ready(url, host, port):
    """等服务端口就绪后打开默认浏览器；失败时兜底并给出提示。"""
    import time
    for _ in range(40):  # 最多约 20 秒
        try:
            with socket.create_connection((host, port), timeout=0.5):
                break
        except OSError:
            time.sleep(0.5)
    opened = False
    try:
        opened = webbrowser.open(url)
    except Exception:  # noqa: BLE001
        opened = False
    if not opened:
        try:
            if hasattr(os, "startfile"):     # Windows：最可靠的方式
                os.startfile(url)
                opened = True
        except Exception:  # noqa: BLE001
            opened = False
    if not opened:
        print(f"[提示] 未能自动打开浏览器，请手动访问: {url}")


if __name__ == "__main__":
    main()
