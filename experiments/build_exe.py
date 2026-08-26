"""临时辅助：解压 PyInstaller 系 wheel 到项目内目录，并在同一进程内运行打包。"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
WHEELS = os.path.join(ROOT, "experiments", "outputs", "pywheels")
LIBS = os.path.join(ROOT, "experiments", "outputs", "pylibs")
os.makedirs(LIBS, exist_ok=True)

for name in sorted(os.listdir(WHEELS)):
    if name.endswith(".whl"):
        with zipfile.ZipFile(os.path.join(WHEELS, name)) as z:
            z.extractall(LIBS)
        print("extracted", name)

sys.path.insert(0, LIBS)
import PyInstaller  # noqa: E402

print("PyInstaller version:", PyInstaller.__version__)
from PyInstaller.__main__ import run  # noqa: E402

sys.argv = ["pyinstaller", "diet_app.spec", "--noconfirm"]
run(sys.argv[1:])
