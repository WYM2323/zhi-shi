"""临时辅助：生成应用图标（绿色圆角方块 + 白色“食”字）。"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(os.path.dirname(HERE), "饮食健康管理系统", "webapp", "static")

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
]


def make(size, out):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(size * 0.22)
    # 绿色圆角方块
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=(15, 157, 88, 255))
    # 白色“食”字
    font = None
    for fp in FONT_CANDIDATES:
        if os.path.exists(fp):
            font = ImageFont.truetype(fp, int(size * 0.62))
            break
    if font is None:
        font = ImageFont.load_default()
    text = "食"
    bbox = d.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1]), text, font=font,
           fill=(255, 255, 255, 255))
    img.save(out)
    print("saved", out)


if __name__ == "__main__":
    make(192, os.path.join(STATIC, "icon-192.png"))
    make(512, os.path.join(STATIC, "icon-512.png"))
