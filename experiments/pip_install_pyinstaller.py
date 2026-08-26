"""临时辅助：在沙箱限制下安装 pyinstaller（把 pip 临时目录指到项目内可写位置）。"""
import os
import subprocess
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp = os.path.join(root, "experiments", "outputs", "pip_tmp")
os.makedirs(tmp, exist_ok=True)
os.environ["TMP"] = tmp
os.environ["TEMP"] = tmp
os.environ["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"

cmd = [
    sys.executable, "-m", "pip", "install",
    "--index-url", "https://pypi.org/simple",
    "--no-cache-dir",
    "pyinstaller",
]
sys.exit(subprocess.call(cmd, cwd=root))
