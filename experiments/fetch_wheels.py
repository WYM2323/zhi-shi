"""临时辅助：从 pypi.org（带重试）下载 PyInstaller 系 wheel 最新版。"""
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "experiments", "outputs", "pywheels")
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}

WANT = {
    "pyinstaller": ["win_amd64"],
    "altgraph": ["py3-none-any"],
    "pefile": ["py3-none-any"],
    "pywin32-ctypes": ["py3-none-any"],
    "pyinstaller-hooks-contrib": ["py3-none-any"],
}


def get(url, tries=8, timeout=90):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout).read()
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise last


def main():
    base = "https://pypi.org/simple/"
    for pkg, need in WANT.items():
        page_url = base + pkg + "/"
        page = get(page_url, timeout=30).decode("utf-8", "replace")
        links = re.findall(r'href="([^"]+\.whl[^"]*)"', page)
        pick = None
        for href in links:
            href = href.split("#")[0]
            if all(c in href for c in need) and "pp3" not in href:
                pick = href
        if not pick:
            print("NO_WHEEL", pkg)
            continue
        url = urllib.parse.urljoin(page_url, pick)
        name = url.rsplit("/", 1)[-1]
        data = get(url)
        with open(os.path.join(OUT, name), "wb") as f:
            f.write(data)
        print("OK", pkg, name, len(data), "bytes")


if __name__ == "__main__":
    main()
