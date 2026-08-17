import numpy as np
import torch
import torch.fft as fft
from PIL import Image
import matplotlib.pyplot as plt
import os

os.makedirs("experiments/outputs", exist_ok=True)

# 用数据集里一张 RGB 图（找不到就用任意本地图片）
img_path = None
for root, _, files in os.walk("data/omnifood8k"):
    for f in files:
        if f.endswith("camera_4.jpg"):
            img_path = os.path.join(root, f)
            break
    if img_path:
        break
if img_path is None:
    raise FileNotFoundError("data/omnifood8k 下没有 camera_4.jpg，请先完成 Task 2")

img = np.array(Image.open(img_path).convert("L").resize((256, 256)), dtype=np.float32)
t = torch.from_numpy(img)
F = fft.fft2(t)
Fshift = fft.fftshift(F)
magnitude = torch.log(torch.abs(Fshift) + 1.0)

# 高低通滤波
h, w = t.shape
cy, cx = h // 2, w // 2
mask_low = torch.zeros_like(Fshift)
mask_low[cy-30:cy+30, cx-30:cx+30] = 1.0
low = fft.ifft2(fft.ifftshift(Fshift * mask_low)).real
mask_high = 1.0 - mask_low
high = fft.ifft2(fft.ifftshift(Fshift * mask_high)).real

fig, axes = plt.subplots(1, 4, figsize=(16, 4))
axes[0].imshow(img, cmap="gray"); axes[0].set_title("original")
axes[1].imshow(magnitude, cmap="gray"); axes[1].set_title("fft magnitude (log)")
axes[2].imshow(low, cmap="gray"); axes[2].set_title("low-pass (shape/volume)")
axes[3].imshow(high, cmap="gray"); axes[3].set_title("high-pass (texture/edges)")
for ax in axes:
    ax.axis("off")
plt.tight_layout()
plt.savefig("experiments/outputs/freq_lab.png", dpi=120)
print("saved experiments/outputs/freq_lab.png")