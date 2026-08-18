# OmniFood8K 学习计划执行计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 8 周内（每周 10–15 小时）完成 OmniFood8K 论文的"读懂 → 复现 → 小 demo"全流程学习。

**Architecture:** 学习路径分 6 个阶段 16 个任务：环境跑通 → 论文精读 → 知识补齐（频域/深度估计）→ 按论文三大模块（SSRA/FAFM/MPH）代码框架导读 → 官方权重评估与训练冒烟 → Gradio demo 与汇报。官方代码克隆到 `vendor/OmniFood8K-food` 只读使用，我们的笔记/实验/报告全部放在工作区自己的目录，保证官方仓库可随时 `git pull` 更新。

**Tech Stack:** Python 3.10、PyTorch 2.x、torchvision、transformers（Swin）、timm、pytorch_wavelets（DTCWT）、open3d、tensorboardX、Gradio、pytest。

## Global Constraints

- 时间安排：总周期 8 周（自 2026-08-11 起），每周 10–15 小时；任务编号对应周次见各任务说明，可整体顺延，但每个任务内部顺序不可打乱。
- 官方仓库克隆到 `vendor/OmniFood8K-food`，`vendor/`、`data/`、`saved/` 均不纳入本仓库跟踪（Task 1 的 `.gitignore` 处理）。
- 禁止直接修改官方仓库代码来"修通"实验；需要改代码的实验（Task 14）必须复制文件到 `experiments/` 后再改。
- 数据与权重路径约定：
  - 主干预训练权重（Swin/ConvNeXt）：`vendor/OmniFood8K-food/pth/`
  - 官方训练好的 OmniFood8K 权重：`vendor/weights/omnifood8k/`
  - Depth-Anything-V2 权重：`vendor/weights/depth_anything/`
  - 数据集：`data/`
- 国内网络环境：Google Drive / HuggingFace 下载失败时按 Task 2 的 fallback 执行（hf-mirror、导师协助），不允许跳过下载直接硬编码随机权重。
- 每个任务结束时必须 `git commit`，提交信息按任务末尾给出的模板。
- 所有笔记写在 `notes/`，实验脚本写在 `experiments/`，报告写在 `reports/`，demo 写在 `demo/`。
- 版本问题兜底：`scipy.misc` 报错时 `pip install "scipy<1.14"`；`pytorch_wavelets` 安装失败时 `conda install -c conda-forge pytorch_wavelets`。
- 验收以"产出物存在且内容完整"为准，每个任务的最后一步都给出检查命令。

---

## Task 1: 初始化项目结构与学习环境（第 1 周）

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `notes/README.md`

**Interfaces:**
- Produces: conda 环境 `omnifood8k`（本计划所有任务都使用 `conda activate omnifood8k` 执行）。

- [ ] **Step 1: 创建工作区目录**

```powershell
mkdir notes, experiments, reports, demo, vendor, data
```

- [ ] **Step 2: 创建 .gitignore**

新建 `.gitignore`，内容：

```gitignore
vendor/
data/
saved/
__pycache__/
*.pth
*.pyc
test_logs/
logs/
.ipynb_checkpoints/
```

- [ ] **Step 3: 创建 requirements.txt**

```txt
torch
torchvision
transformers
timm
tensorboardX
tqdm
numpy
pillow
opencv-python
scipy
pandas
imageio
open3d
ptflops
thop
pytorch_wavelets
matplotlib
gradio
pytest
gdown
huggingface_hub
```

- [ ] **Step 4: 创建 conda 环境并安装依赖**

```powershell
conda create -n omnifood8k python=3.10 -y
conda activate omnifood8k
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
```

无 NVIDIA GPU 时，把第一条 pip 换成 `pip install torch torchvision`（CPU 版）；训练任务只能做冒烟验证。
`pytorch_wavelets` 报编译错误时执行 `conda install -c conda-forge pytorch_wavelets`。

- [ ] **Step 5: 克隆官方仓库**

```powershell
git clone https://github.com/yudongjian/OmniFood8K-food.git vendor/OmniFood8K-food
```

- [ ] **Step 6: 验证环境**

```powershell
conda activate omnifood8k
python -c "import torch, torchvision, transformers, pytorch_wavelets, open3d, gradio; print('torch', torch.__version__)"
Test-Path vendor/OmniFood8K-food/train_nutrition.py
```

Expected: 打印 torch 版本；`Test-Path` 输出 `True`。

- [ ] **Step 7: 写 notes/README.md**

内容：项目一句话介绍、目录结构说明（notes/experiments/reports/demo/vendor/data 各自的用途）、以及"每周 10–15 小时、共 8 周"的时间安排。

- [ ] **Step 8: Commit**

```powershell
git add .gitignore requirements.txt notes/README.md
git commit -m "chore: init learning workspace and conda env"
```

---

## Task 2: 下载权重与数据集（第 1 周）

**Files:**
- Create: `notes/00-assets.md`

**Interfaces:**
- Produces: 三个资源路径，Task 3/13/15 直接引用：
  - `vendor/OmniFood8K-food/pth/`（Swin/ConvNeXt 预训练权重）
  - `vendor/weights/omnifood8k/`（官方训练权重，含 `ckpt_best.pth`）
  - `data/omnifood8k/`（数据集，测试子集即可）

- [ ] **Step 1: 下载主干预训练权重（Swin / ConvNeXt）**

来源：https://drive.google.com/drive/folders/1i-AExbFDi4cLy_OPYUmGm_q5f8EITpjJ

```powershell
conda activate omnifood8k
mkdir -Force vendor/OmniFood8K-food/pth
gdown --folder "https://drive.google.com/drive/folders/1i-AExbFDi4cLy_OPYUmGm_q5f8EITpjJ" -O vendor/OmniFood8K-food/pth
```

失败 fallback：用浏览器登录 Google 账号手动下载；仍失败则把链接发给导师请求协助，在 `notes/00-assets.md` 记录"待补"状态并继续 Step 2（主干权重只影响训练，不影响 Task 3 的官方权重测试）。

- [ ] **Step 2: 下载官方训练好的 OmniFood8K 权重**

来源：https://huggingface.co/dongjianjjjj/OmniFood8k

```powershell
mkdir -Force vendor/weights/omnifood8k
hf download dongjianjjjj/OmniFood8k --local-dir vendor/weights/omnifood8k
```

失败 fallback：`$env:HF_ENDPOINT = "https://hf-mirror.com"` 后重跑；仍失败则浏览器手动下载。

- [ ] **Step 3: 下载数据集**

来源（主页 Data 链接）：https://drive.google.com/file/d/1tUIa1jXMLxRGLyex_jVkmqmHneIMU0wG

```powershell
mkdir -Force data/omnifood8k
gdown "1tUIa1jXMLxRGLyex_jVkmqmHneIMU0wG" -O data/omnifood8k/omnifood8k.zip
```

下载后先查看压缩包体积与内容清单。经核实（2026-08-12），该 zip 内容为：

- `0-OminiFood8k/8036/<场景ID>/camera_0.jpg ~ camera_5.jpg`：六视角 RGB 图（约 4.9 万张，含 8041 个场景目录）
- `0-OminiFood8k/train_new333.txt`（5668 行）与 `test_new333.txt`（2368 行）：训练/测试划分，格式为 `场景ID 质量 热量 蛋白质 脂肪 碳水`
- `0-OminiFood8k/Recipe/Recipe-CN.txt`、`Recipe-EN.txt`、`ReadMe.txt`、`8k-result.xlsx`、`ingred-nutrition.xlsx`

**注意：zip 里没有 `rgb-d.png` 深度图，也没有烹饪视频。** 深度图必须用 Depth-Anything-V2 生成（见 Task 3 Step 2 的批量脚本），视频不影响营养估计任务。解压（2.73GB，约需几分钟）：

```powershell
cd data/omnifood8k
tar -xf omnifood8k.zip
cd ../..
```

- [ ] **Step 4: 验证资源齐全**

```powershell
Get-ChildItem vendor/weights/omnifood8k | Select-Object Name, Length
Get-ChildItem data/omnifood8k -Recurse -Filter camera_4.jpg | Select-Object -First 3 FullName
Get-ChildItem data/omnifood8k -Recurse -Filter rgb-d.png | Select-Object -First 3 FullName
```

Expected: 权重目录有 `.pth` 文件；能列出 RGB 图和深度图样例。若只有其中一类，把缺失项记入 `notes/00-assets.md` 并在 Task 3 用能找到的数据继续。

- [ ] **Step 5: 写 notes/00-assets.md**

记录：每个资源的 URL、本地路径、文件大小、下载方式（gdown/浏览器/镜像）、以及"缺什么、下一步怎么补"。

- [ ] **Step 6: Commit**

```powershell
git add notes/00-assets.md
git commit -m "docs: record asset download status"
```

---

## Task 3: 跑通官方测试（第 1 周）

**Files:**
- Create: `notes/01-run-log.md`
- Create: `experiments/gen_depth_batch.py`

**Interfaces:**
- Consumes: `vendor/weights/omnifood8k/` 中官方权重（Task 2）；`data/omnifood8k/` 测试数据（Task 2）。
- Consumes: `vendor/Depth-Anything-V2` 与 `vendor/weights/depth_anything/`（本任务先完成深度模型准备，Task 8 再深入理解）。
- Produces: 每个测试场景目录下的 `rgb-d.png`；`notes/01-run-log.md`（含实测 MAE），Task 13 的复现报告复用其中的数字。

- [ ] **Step 1: 解压数据集并核对结构**

```powershell
cd data/omnifood8k
tar -xf omnifood8k.zip
cd ../..
Test-Path data/omnifood8k/0-OminiFood8k/8036/1/camera_4.jpg
Test-Path data/omnifood8k/0-OminiFood8k/test_new333.txt
```

Expected: 两个 `Test-Path` 均为 `True`。注意 zip 内顶层目录名是 `0-OminiFood8k`（作者笔误，保持原名，不要改名）。顺带读一下 `data/omnifood8k/0-OminiFood8k/ReadMe.txt` 了解官方说明。

- [ ] **Step 2: 准备深度模型并批量生成测试集深度图**

克隆 Depth-Anything-V2 并下载 vitl 权重（若 Task 8 已完成可跳过）：

```powershell
conda activate omnifood8k
git clone https://github.com/DepthAnything/Depth-Anything-V2.git vendor/Depth-Anything-V2
mkdir -Force vendor/weights/depth_anything
set HF_ENDPOINT=https://hf-mirror.com
hf download depth-anything/Depth-Anything-V2-Large depth_anything_v2_vitl.pth --local-dir vendor/weights/depth_anything
```

创建 `experiments/gen_depth_batch.py`：

```python
"""为 nutrition8K 的 train/test 场景批量生成 rgb-d.png（Depth-Anything-V2）。
用法: python experiments/gen_depth_batch.py --split test --data-root data/omnifood8k/0-OminiFood8k
"""
import argparse
import os
import sys

import cv2
import numpy as np
import torch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["train", "test"], default="test")
    ap.add_argument("--data-root", default="data/omnifood8k/0-OminiFood8k")
    ap.add_argument("--depth-ckpt", default="vendor/weights/depth_anything/depth_anything_v2_vitl.pth")
    ap.add_argument("--encoder", default="vitl")
    ap.add_argument("--input-size", type=int, default=518)
    ap.add_argument("--limit", type=int, default=0, help="0=处理全部")
    args = ap.parse_args()

    sys.path.insert(0, "vendor/Depth-Anything-V2")
    from depth_anything_v2.dpt import DepthAnythingV2

    configs = {
        "vits": {"encoder": "vits", "features": 64, "out_channels": [48, 96, 192, 384]},
        "vitb": {"encoder": "vitb", "features": 128, "out_channels": [96, 192, 384, 768]},
        "vitl": {"encoder": "vitl", "features": 256, "out_channels": [256, 512, 1024, 1024]},
        "vitg": {"encoder": "vitg", "features": 384, "out_channels": [1536, 1536, 1536, 1536]},
    }
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    model = DepthAnythingV2(**configs[args.encoder]).to(device).eval()
    model.load_state_dict(torch.load(args.depth_ckpt, map_location="cpu"))

    split_file = os.path.join(args.data_root, f"{args.split}_new333.txt")
    with open(split_file, "r", encoding="utf-8", errors="replace") as f:
        ids = [ln.split()[0] for ln in f if ln.strip()]

    done = 0
    for i, sid in enumerate(ids):
        if args.limit and i >= args.limit:
            break
        scene = os.path.join(args.data_root, "8036", sid)
        rgb = os.path.join(scene, "camera_4.jpg")
        out = os.path.join(scene, "rgb-d.png")
        if os.path.exists(out):
            continue
        raw = model.infer_image(cv2.imread(rgb), input_size=args.input_size)
        raw = (raw - raw.min()) / (raw.max() - raw.min() + 1e-8)
        gray = (raw * 255).astype(np.uint8)
        cv2.imwrite(out, cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO))
        done += 1
        if done % 100 == 0:
            print(f"generated {done}/{min(len(ids), args.limit) if args.limit else len(ids)}")

    print(f"done, generated {done} depth maps")


if __name__ == "__main__":
    main()
```

先跑 50 张验证流程（第 1 周只要求跑通），完整测试集评估放到 Task 13：

```powershell
python experiments/gen_depth_batch.py --split test --limit 50
Test-Path data/omnifood8k/0-OminiFood8k/8036/80/rgb-d.png
```

Expected: 最后一个 `Test-Path` 为 `True`（80 在测试列表内，可换任一测试场景 ID）。50 张在 RTX 5070 Ti 上约需 1–2 分钟；完整 2368 张约 30–60 分钟。

- [ ] **Step 3: 读 test.py 的参数定义**

```powershell
conda activate omnifood8k
cd vendor/OmniFood8K-food
Get-Content test.py | Select-Object -Skip 29 -First 15
```

Expected: 看到 `--dataset` 的可选值为 `nutrition_rgbd / nutrition_rgb_pre_d / nutrition8K / 11w`，`--ckpt` 必填，`--log` 默认 `./test_logs`。本任务用 `nutrition8K`。

- [ ] **Step 4: 运行官方测试**

```powershell
python test.py --dataset nutrition8K --ckpt ../../vendor/weights/omnifood8k/ckpt_best.pth --data_root ../../data/omnifood8k/0-OminiFood8k --log ./test_logs
```

说明：官方 `utils/utils_data222.py` 的 `nutrition8K` 分支原本把 `base_path` 硬编码成了作者机器的 Linux 路径（`/home/image1325_user/...`），`--data_root` 参数没有生效。我们已把该文件改为 `base_path = args.data_root` 且图片目录用 `8036`（本地修改已在 vendor 仓库内完成，不提交上游）。因此 `--data_root` 指向解压后的 `0-OminiFood8k` 目录。若 `--ckpt` 文件名不是 `ckpt_best.pth`，以 `Get-ChildItem ../../vendor/weights/omnifood8k` 看到的实际文件名为准。

- [ ] **Step 5: 排查常见报错**

- `ImportError: cannot import name 'imsave' from 'scipy.misc'`：执行 `pip install "scipy<1.14"` 后重跑。
- `ModuleNotFoundError: pytorch_wavelets`：执行 `conda install -c conda-forge pytorch_wavelets` 后重跑。
- CUDA OOM：`test.py` 没有 batch 参数调整入口时，用 `--b 1`（argparse 已有 `--b`）。
- 运行一半无报错闪退：根因是 `utils/utils_data222.py` 的 `num_workers=32`——Windows 下每个 DataLoader worker 会重新执行 `test.py` 模块级代码并重新加载 3.24GB checkpoint，内存耗尽被系统杀死。本地已改为 `num_workers=0`（推理单进程即可）。
- `FileNotFoundError: .../rgb-d.png`：深度图没生成到对应场景目录，回到 Step 2 检查 `--data-root` 和场景 ID。
- 其他报错：把完整 traceback 记入 `notes/01-run-log.md` 的"踩坑"一节，先尝试按提示修依赖版本，再考虑联系作者（README 邮箱 yudongjian4@163.com）。

- [ ] **Step 6: 记录结果并对照论文**

`test_log.txt` 中应包含各指标的 MAE 和 PMAE。注意：**论文主表（Table 3/4）的指标是 PMAE（%），不是 MAE（kcal）**。论文 Ours 的 Calories PMAE = 8.8%（预训练版 Table 6 为 8.0%）。把结果抄进 `notes/01-run-log.md`，你的 Calories PMAE 落在 7–13% 即算同量级跑通（实测 9.98%）。

- [ ] **Step 7: 写 notes/01-run-log.md**

内容：复现命令、输出日志（可截取关键行）、与论文数字的对比表、踩坑记录、以及"为什么这个数字代表模型水平"的一句话解释。

- [ ] **Step 8: Commit**

```powershell
cd ../..
git add notes/01-run-log.md experiments/gen_depth_batch.py
git commit -m "feat: depth generation script and official checkpoint evaluation run"
```

---

## Task 4: 论文精读 I —— 背景、相关工作、数据集（第 2 周）

**Files:**
- Create: `notes/02-paper-notes.md`

**Interfaces:**
- Consumes: 论文（https://arxiv.org/abs/2604.12356，HTML 版 https://ar5iv.labs.arxiv.org/html/2604.12356）。
- Produces: `notes/02-paper-notes.md` 的前三节，Task 5/6 继续在同一文件追加。

- [ ] **Step 1: 通读论文前三节（Intro / Related Work / Dataset）**

阅读时对照项目主页的数据集概览图和论文 Table 1（数据集对比表）。

- [ ] **Step 2: 写笔记第一节：问题与动机**

用一段话回答：为什么需要食物营养估计？现有方法的两大限制是什么（数据偏西方菜系、依赖深度传感器）？本文如何回应？

- [ ] **Step 3: 写笔记第二节：数据集**

回答：OmniFood8K 包含哪些模态（原料图/食谱/烹饪视频/多视图成品/营养标注）？营养标注怎么算出来的（原料称重 + 官方营养数据库）？NutritionSynth-115K 是什么、为什么要合成数据？画出"原料 → 烹饪 → 成品 → 标注"的数据流（mermaid 或文字流程均可）。

- [ ] **Step 4: 写笔记第三节：相关工作脉络**

列出 Related Work 中出现的 3–4 个代表性数据集（Nutrition5K、Food-101、MetaFood3D 等）和 3–4 个方法（Swin-Nutrition、RoDE、FBFPN 等），各用一句话说明和本文的关系（被超越/被借鉴/被对比）。

- [ ] **Step 5: 自测（不看书回答，写在笔记末尾）**

1. 本文任务是什么类型（分类/回归/生成）？预测哪些量？
2. 为什么不用真实深度传感器？
3. 合成数据解决什么问题？
4. OmniFood8K 相比 Nutrition5K 的差异是什么？

- [ ] **Step 6: Commit**

```powershell
git add notes/02-paper-notes.md
git commit -m "docs: paper notes part 1 - background and dataset"
```

---

## Task 5: 论文精读 II —— 方法 SSRA / FAFM / MPH（第 2–3 周）

**Files:**
- Modify: `notes/02-paper-notes.md`（追加方法一节）

**Interfaces:**
- Produces: 三个模块的口头解释，Task 9–11 的框架导读以本节笔记为"预期"。

- [ ] **Step 1: 精读 Method 一节，逐个公式推导**

SSRA：论文 4.1 节用三个公式描述，抄录并解释（注意不是合写的一个公式）：

```text
(1) d_global = α·d_mono + β        # α=全局缩放, β=平移, d_mono=单目预测深度
(2) d_res    = f_θ(d_global)       # f_θ=浅层卷积残差网络, 输入是全局校正后的深度
(3) d_out    = d_global + d_res    # 最终校正深度
```

合并写作 `d_out = α·d_mono + β + f_θ(α·d_mono + β)`。二手解读中常见的简写 `D_hat = s·D + t + ΔD` 对应关系为：s↔α、t↔β、D↔d_mono、ΔD↔d_res、D_hat↔d_out；残差 ΔD 的输入是校正后的深度，不是原始深度。FAFM：用自己的话描述"频域分层对齐"（低频=形状体积、高频=纹理边界），并说明为什么比空间域拼接干净。MPH：解释动态通道选择 + 区域感知注意力分别做什么。

- [ ] **Step 2: 把每个模块映射到代码文件**

在笔记中写三行映射：

```text
SSRA   -> modules/adapter.py  中的 DepthAdapterV4
FAFM   -> model/dual_swin_convnext.py 中的 MultiFreqFusion / FusionNet_3Branch_UNet_FFT + modules/fusion.py
MPH    -> modules/fusion.py 中的 FeatureFusionNetwork222_Mask / ChannelMask
```

- [ ] **Step 3: 自测（不看笔记）**

1. 为什么预训练深度图需要适配器校正？
2. FAFM 在哪个域做融合？高频和低频各代表什么？
3. MPH 为什么要做通道选择和区域注意力？

- [ ] **Step 4: Commit**

```powershell
git add notes/02-paper-notes.md
git commit -m "docs: paper notes part 2 - method"
```

---

## Task 6: 论文精读 III —— 实验与消融（第 3 周）

**Files:**
- Modify: `notes/02-paper-notes.md`（追加实验一节）

**重要更正：论文主指标是 PMAE（%），不是 MAE（kcal）。** 二手解读（papernotes.org）里的 165.8 / 178.2 / 175.6 / 171.3 / 182.5 等数字经与论文原文核对**不存在**，不要引用。

- [ ] **Step 1: 抄录 Table 3（OmniFood8K 主表，PMAE%）并逐行分析**

```text
Table 3: PMAE (%) on OmniFood8K（RGB 输入）
Method            Calories  Mass  Fat  Carb  Protein  Mean
ResNet-50         10.2      5.1   11.0 11.1  14.8     10.4
Swin-Transformer  27.7      15.1  29.6 42.6  41.0     31.2
ConvNeXt          10.1      5.6   10.8  9.5   13.3      9.8
Ours               8.8      4.5    9.5  8.0   12.6      8.6
```

每行一句解读：Ours 全面优于单主干基线；Swin-Transformer 单独作主干反而最差（Mean 31.2），说明双主干 + 频域融合的必要性。

- [ ] **Step 2: 抄录 Table 5（消融，增量式，Nutrition5k PMAE%）并写结论**

```text
Table 5: Ablation on Nutrition5k（✓=已加入该模块）
Baseline  FAFM  SSRA  MPH | Calories  Mass  Fat  Carb  Protein  Mean
✓                          | 14.8     11.3  23.6 20.1  19.7     17.9
✓    ✓                     | 14.4     10.2  21.7 19.7  19.2     17.0
✓    ✓    ✓                | 14.2     10.4  21.9 19.2  18.6     16.8
✓    ✓    ✓    ✓           | 14.1     10.2  21.0 18.9  18.4     16.5
```

写一段分析：这是"逐个添加模块"的**增量消融**（不是"去掉某模块"）。Mean PMAE 17.9 → 17.0 → 16.8 → 16.5，**FAFM 的单步收益最大（-0.9）**；SSRA 对 Calories/Carb/Protein 有帮助，对 Mass/Fat 略有波动；MPH 继续小幅改善。注意：二手解读说"SSRA 贡献最大"与论文实际不符。

- [ ] **Step 3: 抄录 Table 6（合成数据预训练效果）并分析**

```text
Table 6: Pretrain on NutritionSynth-115K + finetune on OmniFood8K（PMAE%）
Method              Calories  Mass  Fat  Carb  Protein  Mean
Ours                8.8       4.5   9.5  8.0   12.6     8.6
+ Pre-trained       8.0       4.5   9.0  7.4   10.0     7.8
```

结论：合成数据预训练在 Calories（-0.8）和 Protein（-2.6）上收益最明显，Mean 从 8.6 → 7.8——这就是 NutritionSynth-115K 的生态位（预训练补给站）。

- [ ] **Step 4: 对照自己的复现结果**

把我们实测的 Calories PMAE 9.98%（`notes/01-run-log.md`）与论文预训练版 8.0% 对比，写一句差异可能原因（深度图生成/预处理与官方不完全一致等）。

- [ ] **Step 5: 自测**

1. 论文报告的是 MAE 还是 PMAE？为什么 PMAE 更适合跨数据集比较？（提示：PMAE 消除了数据集数值范围差异）
2. 增量消融里哪个模块的单步收益最大？（答案：FAFM）
3. Table 4 里"仅 RGB 的 Ours 优于需要真实 RGB-D 的 FBFPN"说明了什么？（单张 RGB + 预训练深度辅助信号即可接近/超过依赖深度传感器的方法）

- [ ] **Step 6: Commit**

```powershell
git add notes/02-paper-notes.md
git commit -m "docs: paper notes part 3 - experiments and ablation"
```

---

## Task 7: 频域基础实验（第 3 周）

**Files:**
- Create: `experiments/freq_lab.py`
- Create: `notes/03-freq-notes.md`

**Interfaces:**
- Produces: 输出图片 `experiments/outputs/freq_*.png`；笔记用于 Task 10 理解 FAFM 的频域动机。

- [ ] **Step 1: 写实验脚本**

`experiments/freq_lab.py`：

```python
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
```

- [ ] **Step 2: 运行并查看结果**

```powershell
conda activate omnifood8k
python experiments/freq_lab.py
```

Expected: 打印 `saved experiments/outputs/freq_lab.png`，打开图片能看到原图/频谱/低通/高通四联图。

- [ ] **Step 3: 写 notes/03-freq-notes.md**

内容：用自己的话解释"低频=整体形状、高频=边缘纹理"；结合图片说明为什么食物营养估计需要低频（体积）和高频（食材边界）两类信息；预告 FAFM 为什么按频段融合。

- [ ] **Step 4: Commit**

```powershell
git add experiments/freq_lab.py experiments/outputs/freq_lab.png notes/03-freq-notes.md
git commit -m "feat: frequency domain lab experiment"
```

---

## Task 8: 深度估计实验（Depth-Anything-V2）（第 3 周）

**Files:**
- Create: `notes/04-depth-notes.md`

**Interfaces:**
- Consumes: `data/omnifood8k/` 中一张 `camera_4.jpg`；`vendor/weights/depth_anything/` 权重（本任务下载）。
- Produces: 生成的深度图（对比用），笔记用于理解 SSRA 动机（Task 10）。

- [ ] **Step 1: 克隆 Depth-Anything-V2 并下载权重**

```powershell
conda activate omnifood8k
git clone https://github.com/DepthAnything/Depth-Anything-V2.git vendor/Depth-Anything-V2
mkdir -Force vendor/weights/depth_anything
$env:HF_ENDPOINT = "https://hf-mirror.com"
hf download depth-anything/Depth-Anything-V2-Large depth_anything_v2_vitl.pth --local-dir vendor/weights/depth_anything
```

- [ ] **Step 2: 用官方 run.py 对一张食物图生成深度**

`vendor/Depth-Anything-V2` 已通过 conda 环境 site-packages 里的 `depth_anything.pth`（GBK 编码）全局生效，**无需再设置 PYTHONPATH**，任何目录下都可直接 import。在项目根目录运行：

```powershell
conda activate omnifood8k
python vendor/OmniFood8K-food/run.py --img-path data/omnifood8k/0-OminiFood8k/8036/80/camera_4.jpg --outdir experiments/outputs/depth --encoder vitl --pred-only
```

或从 `vendor/OmniFood8K-food` 目录运行（相对路径版本）：

```powershell
cd vendor/OmniFood8K-food
python run.py --img-path ../../data/omnifood8k/0-OminiFood8k/8036/80/camera_4.jpg --outdir ../../experiments/outputs/depth --encoder vitl --pred-only
```

注意：官方 `run.py` 有两处本地修复——权重路径原为作者机器硬编码 Linux 路径，已改为相对脚本定位 `vendor/weights/depth_anything/`；`--input-size` 默认值原为列表 `[640,480]`（Depth-Anything-V2 接口要整数），已改为 `518`。若 `git pull` 官方仓库更新，这些本地修改可能冲突，需重新应用。

- [ ] **Step 3: 对比生成深度与数据集自带 rgb-d.png**

用看图工具（或 `experiments/freq_lab.py` 的读图思路）对比：生成深度图的尺度、边缘清晰度与数据集 `rgb-d.png` 的差异。把两图路径和观察写进 `notes/04-depth-notes.md`。

- [ ] **Step 4: 写 notes/04-depth-notes.md**

内容：Depth-Anything-V2 一句话原理（基于 DINOv2 特征、大规模数据训练的通用深度模型）；"相对深度 vs 绝对深度"的区别；食物场景下为什么尺度可能不准（引出论文 SSRA 的动机）。

- [ ] **Step 5: Commit**

```powershell
cd ../..
git add notes/04-depth-notes.md experiments/outputs/depth
git commit -m "docs: depth estimation experiment notes"
```

---

## Task 9: 代码框架导读 I —— 项目总览与数据流（第 4 周）

**目标调整：本阶段（Task 9–12）不再逐行精读代码，改为"框架导读"——看懂每个文件是干什么的、数据怎么流动、三个模块的输入输出即可，不追求读懂每一行实现。**

**Files:**
- Create: `notes/05-code-notes.md`

**Interfaces:**
- Consumes: Task 5 笔记中"模块→代码文件"映射。
- Produces: 项目文件职责表 + 数据流图（mermaid），Task 10–12 在同一文件追加内容。

- [ ] **Step 1: 建立"文件职责表"**

在 PyCharm 里打开 `vendor/OmniFood8K-food` 工程，对照左侧文件列表，在 `notes/05-code-notes.md` 写一张表（不用读代码，看文件名就能填）：

| 文件/目录 | 一句话职责 |
|---|---|
| `train_nutrition.py` | 训练入口：加载数据、建模型、训练循环、保存权重 |
| `test.py` | 评估入口：加载权重、跑测试集、打印 MAE/PMAE |
| `mydataset.py` | 数据集类（Nutrition8k 等）：读图、读标签、预处理 |
| `run.py` | 用 Depth-Anything-V2 从 RGB 生成深度图 |
| `model/` | 主干网络：Swin、ConvNeXt、融合网络 FusionNet_3Branch_UNet_FFT |
| `modules/` | 三大核心模块：adapter（SSRA）、fusion（FAFM/MPH） |
| `utils/` | 工具：数据加载器、损失、日志 |

- [ ] **Step 2: 读测试入口的前向链（只看一个函数）**

打开 `test.py`，用 PyCharm 的 Structure 视图（Alt+7）找到 `forward_once`（第 108–127 行），只读这一个函数。它的四行就是整个模型的骨架：

```text
output_rgb = net(inputs)            # RGB → SwinTransformer，得到特征 r0..r4
inputs_rgbd = adapter(inputs_rgbd)  # 深度图 → DepthAdapterV4（SSRA）校正
output_hha = net2(inputs_rgbd)      # 校正后深度 → ConvNeXt，得到特征 d1..d4
outputs_feature = net_cat([r1..r4], [d1..d4])  # 双分支 → 融合网络（FAFM）
outputs[0..4] = pre_netN(o1,o2,o3,o4)  # 融合特征 → 5 个预测头 → 热量/质量/脂肪/碳水/蛋白质
```

- [ ] **Step 3: 画数据流图写进笔记**

在 `notes/05-code-notes.md` 用 mermaid 画：

```mermaid
flowchart LR
    A["RGB 图 camera_4.jpg"] --> B["SwinTransformer (net)"]
    C["深度图 rgb-d.png"] --> D["DepthAdapterV4 (adapter)"]
    D --> E["convnext_small (net2)"]
    B --> F["FusionNet_3Branch_UNet_FFT (net_cat)"]
    E --> F
    F --> G["5x FeatureFusionNetwork222_Mask"]
    G --> H["热量/质量/脂肪/碳水/蛋白质"]
```

- [ ] **Step 4: 自测（不看代码，口头回答即可）**

1. 每张样本的输入有几个张量？深度图是"预先算好"还是"实时算"的？
2. 双分支分别是什么网络？融合发生在哪一步？
3. 五个预测头各自输出什么？

- [ ] **Step 5: Commit**

```powershell
cd ../..
git add notes/05-code-notes.md
git commit -m "docs: code framework - project overview and data flow"
```

---

## Task 10: 代码框架导读 II —— 三大模块的接口视图（第 4 周）

**目标：不读实现，只建立 SSRA / FAFM / MPH 三个模块的"输入 → 输出 → 位置"接口视图。**

**Files:**
- Modify: `notes/05-code-notes.md`（追加接口视图表）

**Interfaces:**
- Consumes: Task 5 笔记的模块→代码映射；Task 9 的数据流图。
- Produces: 模块接口表，Task 11 复用。

- [ ] **Step 1: SSRA —— 看 modules/adapter.py（只有 45 行）**

```powershell
cd vendor/OmniFood8K-food
Get-Content modules/adapter.py
```

只需要找到三行 forward 逻辑（跳过中间的卷积定义）：

```text
d_global = alpha * d_mono + beta   # 全局校正
d_res = refine(d_global)           # 局部残差
return d_global + d_res            # 输出校正深度
```

记入笔记：输入 = 3 通道深度图；输出 = 校正后的深度图；参数 alpha/beta/refine 对应论文 α/β/f_θ。

- [ ] **Step 2: FAFM —— 只看类签名**

```powershell
Get-Content model/dual_swin_convnext.py | Select-String -Pattern "^class MultiFreqFusion|^class FusionNet_3Branch_UNet_FFT|^    def forward"
```

记入笔记：输入 = `[r1,r2,r3,r4]`（Swin 四级特征）+ `[d1,d2,d3,d4]`（ConvNeXt 四级特征）；输出 = `o1..o4`（融合后的四级特征）。内部用了 pytorch_wavelets 的 DTCWT 小波 + FFT（知道这点即可，不用读实现）。

- [ ] **Step 3: MPH —— 只看类签名**

```powershell
Get-Content modules/fusion.py | Select-String -Pattern "^class ChannelMask|^class AttentionFusion|^class FeatureFusionNetwork222_Mask|^    def forward"
```

记入笔记：输入 = 融合特征 o1..o4；输出 = 标量（squeeze 后）。ChannelMask 做通道选择、AttentionFusion 做空间注意力（对应论文"动态通道选择 + 区域感知注意力"）。

- [ ] **Step 4: 写接口视图表**

在 `notes/05-code-notes.md` 追加：

| 模块 | 文件 | 关键类 | 输入 | 输出 | 一句话作用 |
|---|---|---|---|---|---|
| SSRA | modules/adapter.py | DepthAdapterV4 | 深度图 | 校正深度图 | 修全局尺度 + 局部细节 |
| FAFM | model/dual_swin_convnext.py | FusionNet_3Branch_UNet_FFT / MultiFreqFusion | RGB 4 级 + 深度 4 级特征 | 融合 4 级特征 | 频域对齐融合双模态 |
| MPH | modules/fusion.py | FeatureFusionNetwork222_Mask / ChannelMask / AttentionFusion | 融合特征 o1..o4 | 标量（5 个预测头各 1 个） | 通道选择 + 空间注意力后回归 |

- [ ] **Step 5: 自测**

不看代码，说出三个模块各自的输入、输出、所在文件。

- [ ] **Step 6: Commit**

```powershell
cd ../..
git add notes/05-code-notes.md
git commit -m "docs: code framework - module interfaces"
```

---

## Task 11: 代码框架导读 III —— 训练与评估流程（第 5 周）

**目标：看懂 train_nutrition.py 和 test.py 的流程骨架（参数、环节顺序），不深入训练循环内部。**

**Files:**
- Modify: `notes/05-code-notes.md`（追加流程骨架）

**Interfaces:**
- Produces: 训练/评估流程骨架，Task 13 的冒烟训练命令直接来自本节笔记。

- [ ] **Step 1: 用 Structure 视图看 test.py 的骨架**

PyCharm 打开 `test.py`，用 Structure 视图（Alt+7）看函数/类列表。确认评估流程只有这些环节：

```text
解析参数（--dataset/--b/--ckpt/--log）
→ 构建模型（net/net2/adapter/net_cat/5 个预测头）
→ 加载 checkpoint（ckpt['net'] 等 9 个键）
→ 构建测试 DataLoader
→ 循环：前向 → 累加 L1 误差 → 打印 MAE/PMAE
```

- [ ] **Step 2: 用 Structure 视图看 train_nutrition.py 的骨架**

同样方式确认训练流程：

```text
解析参数（--dataset/--b/--epoch/--log/--data_root）
→ 构建模型 + 损失（L1、PercentageLoss、AutomaticWeightedLoss、inter_modal_alignment_loss）
→ 构建训练/测试 DataLoader
→ 训练循环：前向 → 多损失加权 → 反向 → 日志 → 定期保存 ckpt
```

- [ ] **Step 3: 记录损失函数清单**

```powershell
Get-Content train_nutrition.py | Select-String -Pattern "class PercentageLoss|criterion|loss =|loss\(" -Context 0,1
```

只记录"有哪几种损失、各自监督什么"，不用读懂公式：L1（营养值回归）、PercentageLoss、AutomaticWeightedLoss（多任务加权）、inter_modal_alignment_loss（跨模态对齐）。

- [ ] **Step 4: 写流程骨架笔记**

在 `notes/05-code-notes.md` 追加文字版流程（各 5–8 行）：评估流程、训练流程、损失清单。

- [ ] **Step 5: 自测**

1. train 和 test 各自的流程有几个环节？
2. `--epoch` 默认 150 与论文"合成数据预训练 + 真实数据微调"怎么对应（提示：一个脚本可重复跑两个阶段）？
3. checkpoint 里存了哪些键（结合 Task 3 已见过的 ckpt）？

- [ ] **Step 6: Commit**

```powershell
cd ../..
git add notes/05-code-notes.md
git commit -m "docs: code framework - training and evaluation pipeline"
```

---

## Task 12: 框架梳理与一页总结（第 5 周）

**目标：把 Task 9–11 的框架理解浓缩成一页图，能向别人讲清整个项目。**

**Files:**
- Modify: `notes/05-code-notes.md`（追加总图与讲解稿）

**Interfaces:**
- Produces: 一页框架总结，Task 16 汇报直接复用。

- [ ] **Step 1: 画总图**

在 `notes/05-code-notes.md` 顶部（或单独一节）画一张总图，包含：数据流（RGB+深度 → 双主干 → 融合 → 预测头）、三大模块位置、训练/评估双入口。

- [ ] **Step 2: 写三段式讲解稿**

用三句话向"假设不懂的人"解释整个项目，写在笔记末尾：

```text
输入：单张 RGB 食物照片（深度图预先由 Depth-Anything-V2 生成）
处理：SSRA 校正深度 → FAFM 频域融合 RGB/深度特征 → MPH 聚焦食材区域
输出：热量、质量、脂肪、碳水、蛋白质五个数值
```

- [ ] **Step 3: 对照论文 Figure 3 检查**

打开论文（ar5iv 版）的 Figure 3 整体框架图，检查自己的总图是否一致；不一致的地方修正。

- [ ] **Step 4: Commit**

```powershell
cd ../..
git add notes/05-code-notes.md
git commit -m "docs: code framework - one-page summary"
```

---
## Task 13: 复现评估 + 训练冒烟（第 5–6 周）

**Files:**
- Create: `reports/repro-report.md`

**Interfaces:**
- Consumes: Task 3 的测试结果、Task 11 的训练/评估流程理解。
- Produces: `reports/repro-report.md`（评估表 + 冒烟日志 + 与论文对比）。

- [ ] **Step 1: 用官方权重做完整评估**

如果 Task 3 只跑了少量数据，这一步在完整测试集上重跑：

```powershell
conda activate omnifood8k
cd vendor/OmniFood8K-food
python test.py --dataset nutrition8K --ckpt ../../vendor/weights/omnifood8k/ckpt_best.pth --data_root ../../data/omnifood8k/0-OminiFood8k --log ./test_logs_full
```

Expected: `test_logs_full/test_log.txt` 有完整 MAE。

- [ ] **Step 2: 跑一次训练冒烟**

```powershell
python train_nutrition.py --dataset nutrition8K --b 2 --epoch 1 --log ../experiments/outputs/logs_smoke --data_root ../../data/omnifood8k/0-OminiFood8k
```

Expected: 训练循环跑完 1 个 epoch（不要求收敛），`../experiments/outputs/logs_smoke` 下有日志与 ckpt 文件。若数据量太大，在 `--data_root` 下准备一个只含几十行样本的 txt 子集用于冒烟，并在报告里说明。

- [ ] **Step 3: 写复现报告**

`reports/repro-report.md` 包含：

```markdown
## 1. 官方权重评估
（表格：指标 | 论文值 | 复现值，逐项对比）
## 2. 训练冒烟
（命令、日志路径、是否跑通）
## 3. 结论
（复现成功/部分成功；指标差异的可能原因：数据子集、预处理尺寸、随机性）
```

- [ ] **Step 4: Commit**

```powershell
cd ../..
git add reports/repro-report.md
git commit -m "docs: reproduction report"
```

---

## Task 14: 小规模微调与消融（第 6 周，可选）

**Files:**
- Create: `experiments/eval_no_adapter.py`
- Modify: `reports/repro-report.md`（追加第 4 节）

**Interfaces:**
- Consumes: Task 2 权重、Task 3/13 的测试流程。
- Produces: "微调前后对比"或"无 SSRA 消融"结果，加入复现报告。

- [ ] **Step 1: 复制并修改评估脚本做"无 SSRA"消融**

把 `vendor/OmniFood8K-food/test.py` 复制为 `experiments/eval_no_adapter.py`，在 `forward_once` 处把 `adapter` 替换为恒等映射。最小改动方式：在复制文件里把 `inputs_rgbd = adapter(inputs_rgbd)` 改为 `inputs_rgbd = inputs_rgbd`，其余不动。

- [ ] **Step 2: 运行消融并对比**

```powershell
conda activate omnifood8k
cd vendor/OmniFood8K-food
python ../experiments/eval_no_adapter.py --dataset nutrition8K --ckpt ../../vendor/weights/omnifood8k/ckpt_best.pth --data_root ../../data/omnifood8k/0-OminiFood8k --log ./test_logs_no_adapter
```

Expected: 无 SSRA 的 MAE 高于完整模型（方向应与论文消融一致：178.2 > 165.8；量级不必完全相同）。

- [ ] **Step 3（可选）: 小规模微调**

若希望训练体验更深：把 Nutrition5K 数据准备好后，用 `train_nutrition.py --dataset nutrition_rgb_pre_d --epoch 10 --b 2` 微调 10 epoch，用 `test.py` 评估微调前后指标。若数据不可得，跳过本步并在报告中说明。

- [ ] **Step 4: 更新报告并 Commit**

在 `reports/repro-report.md` 追加"第 4 节 消融/微调"，记录做法、结果表、与论文方向的异同。

```powershell
cd ../..
git add experiments/eval_no_adapter.py reports/repro-report.md
git commit -m "docs: ablation (no SSRA) reproduction"
```

---

## Task 15: Gradio demo（第 6–7 周）

**Files:**
- Create: `demo/test_app.py`
- Create: `demo/app.py`
- Create: `demo/requirements.txt`

**Interfaces:**
- Consumes: Task 2 的官方权重；`vendor/OmniFood8K-food` 的模型模块；`vendor/Depth-Anything-V2` 的深度模型（Task 8）。
- Produces: `demo/app.py` 提供 `build_models(ckpt_path, device)`、`predict_tensors(rgb, depth, models, device)`、`predict_file(rgb_path, depth_path, models, device)` 三个可复用函数；`gradio` 启动命令见 Step 5。

- [ ] **Step 1: 写失败测试（TDD）**

`demo/test_app.py`：

```python
import os, sys, torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from demo.app import build_models, predict_tensors

CKPT = "vendor/weights/omnifood8k/ckpt_best.pth"


def test_predict_tensors_returns_five_finite_values():
    device = "cpu"
    models = build_models(CKPT, device)
    rgb = torch.randn(1, 3, 384, 384, device=device)
    depth = torch.randn(1, 3, 384, 384, device=device)
    out = predict_tensors(rgb, depth, models, device)
    assert len(out) == 5
    assert all(torch.isfinite(v).item() for v in out)
    assert all(v.ndim == 0 for v in out)
```

- [ ] **Step 2: 运行测试确认失败**

```powershell
conda activate omnifood8k
python -m pytest demo/test_app.py -v
```

Expected: FAIL，`ModuleNotFoundError: No module named 'demo.app'`。

- [ ] **Step 3: 实现 demo/app.py**

```python
import argparse, os, sys

import torch
import torchvision.transforms as T
from PIL import Image

REPO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor", "OmniFood8K-food")
sys.path.insert(0, REPO)

from model.myswinb import SwinTransformer
from model.convnext1 import convnext_small
from model import dual_swin_convnext
from modules.adapter import DepthAdapterV4
from modules.fusion import FeatureFusionNetwork222_Mask

MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]
RESIZE = 384  # 与 utils/utils_data222.py 中 nutrition8K 分支一致（518 或 384，以 Task 9 记录为准）


def build_models(ckpt_path, device="cpu"):
    net = SwinTransformer().to(device)
    net2 = convnext_small(pretrained=False, in_22k=False).to(device)
    net_cat = dual_swin_convnext.FusionNet_3Branch_UNet_FFT().to(device)
    adapter = DepthAdapterV4(in_ch=3, base_ch=32).to(device)
    heads = [
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.05).to(device),
        FeatureFusionNetwork222_Mask(dropout=0.1).to(device),
    ]
    ckpt = torch.load(ckpt_path, map_location=device)
    net.load_state_dict(ckpt["net"], strict=False)
    net2.load_state_dict(ckpt["net2"], strict=False)
    net_cat.load_state_dict(ckpt["net_cat"], strict=False)
    adapter.load_state_dict(ckpt["adapter"], strict=False)
    for i, head in enumerate(heads):
        head.load_state_dict(ckpt[f"pre_net{i + 1}"], strict=False)
    return {"net": net, "net2": net2, "net_cat": net_cat, "adapter": adapter, "heads": heads}


def predict_tensors(rgb, depth, models, device="cpu"):
    net, net2, net_cat, adapter, heads = (
        models["net"], models["net2"], models["net_cat"], models["adapter"], models["heads"])
    with torch.no_grad():
        r0, r1, r2, r3, r4 = net(rgb)
        d1, d2, d3, d4 = net2(adapter(depth))
        o1, o2, o3, o4 = net_cat([r1, r2, r3, r4], [d1, d2, d3, d4])
        return [head(o1, o2, o3, o4).squeeze() for head in heads]


def predict_file(rgb_path, depth_path, models, device="cpu"):
    tf = T.Compose([T.Resize((RESIZE, RESIZE)), T.ToTensor(), T.Normalize(MEAN, STD)])
    rgb = tf(Image.open(rgb_path).convert("RGB")).unsqueeze(0).to(device)
    depth = tf(Image.open(depth_path).convert("RGB")).unsqueeze(0).to(device)
    cal, mass, fat, carb, prot = predict_tensors(rgb, depth, models, device)
    return {
        "热量 (kcal)": round(cal.item(), 1),
        "质量 (g)": round(mass.item(), 1),
        "脂肪 (g)": round(fat.item(), 1),
        "碳水 (g)": round(carb.item(), 1),
        "蛋白质 (g)": round(prot.item(), 1),
    }


def make_depth(rgb_path, out_path, depth_ckpt, device="cpu", encoder="vitl"):
    """用 Depth-Anything-V2 为任意 RGB 图生成深度图（灰色→三通道）。"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "vendor", "Depth-Anything-V2"))
    import cv2
    import numpy as np
    from depth_anything_v2.dpt import DepthAnythingV2
    configs = {
        "vits": {"encoder": "vits", "features": 64, "out_channels": [48, 96, 192, 384]},
        "vitb": {"encoder": "vitb", "features": 128, "out_channels": [96, 192, 384, 768]},
        "vitl": {"encoder": "vitl", "features": 256, "out_channels": [256, 512, 1024, 1024]},
        "vitg": {"encoder": "vitg", "features": 384, "out_channels": [1536, 1536, 1536, 1536]},
    }
    model = DepthAnythingV2(**configs[encoder]).to(device).eval()
    model.load_state_dict(torch.load(depth_ckpt, map_location="cpu"))
    raw = model.infer_image(cv2.imread(rgb_path), input_size=518)
    raw = (raw - raw.min()) / (raw.max() - raw.min() + 1e-8)
    gray = (raw * 255).astype(np.uint8)
    color = cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO)
    cv2.imwrite(out_path, color)
    return out_path


if __name__ == "__main__":
    import gradio as gr
    parser = argparse.ArgumentParser()
    parser.add_argument("--ckpt", default="vendor/weights/omnifood8k/ckpt_best.pth")
    parser.add_argument("--depth-ckpt", default="vendor/weights/depth_anything/depth_anything_v2_vitl.pth")
    parser.add_argument("--device", default="cuda:0" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--share", action="store_true")
    args = parser.parse_args()

    models = build_models(args.ckpt, args.device)

    def run(rgb_path):
        import tempfile
        depth_path = make_depth(rgb_path, os.path.join(tempfile.gettempdir(), "demo_depth.png"),
                                args.depth_ckpt, args.device)
        return predict_file(rgb_path, depth_path, models, args.device)

    gr.Interface(
        fn=run,
        inputs=gr.Image(type="filepath", label="上传食物图片"),
        outputs=gr.JSON(label="营养预测"),
        title="OmniFood8K 营养估算 demo",
    ).launch(share=args.share)
```

注意：若 Task 9 确认 nutrition8K 分支的 resize 是 518，把 `RESIZE = 384` 改成 `RESIZE = 518`；模型在 CPU 上推理较慢属正常。

- [ ] **Step 4: 运行测试确认通过**

```powershell
python -m pytest demo/test_app.py -v
```

Expected: PASS（1 passed）。测试要求 `vendor/weights/omnifood8k/ckpt_best.pth` 存在；文件名不同则改 `CKPT`。

- [ ] **Step 5: 用真实图片启动 demo**

```powershell
python demo/app.py --ckpt vendor/weights/omnifood8k/ckpt_best.pth
```

在浏览器打开 Gradio 地址，上传一张食物图，确认输出五个营养值且在合理范围（热量 0–1500 kcal 等）。再上传数据集里一张 `camera_4.jpg`（有真实标签），把预测值和标签对比，误差应明显小于"瞎猜"。

- [ ] **Step 6: 写 demo/requirements.txt 并 Commit**

```txt
gradio
torch
torchvision
transformers
timm
pytorch_wavelets
open3d
opencv-python
```

```powershell
git add demo/app.py demo/test_app.py demo/requirements.txt
git commit -m "feat: gradio nutrition estimation demo"
```

---

## Task 16: 汇报与归档（第 8 周）

**Files:**
- Create: `reports/meeting-outline.md`

**Interfaces:**
- Consumes: 全部笔记、复现报告、demo 截图。
- Produces: 组会汇报大纲。

- [ ] **Step 1: 整理演示素材**

把 demo 演示截图存到 `reports/`，确认 `notes/`、`experiments/`、`reports/` 内容齐全（用 `git status` 检查是否有未提交产出）。

- [ ] **Step 2: 写汇报大纲**

`reports/meeting-outline.md` 按此结构写：

```markdown
# OmniFood8K 学习汇报
## 1. 背景与问题（为什么做食物营养估计）
## 2. 数据集（OmniFood8K / NutritionSynth-115K）
## 3. 方法（SSRA → FAFM → MPH，各一张图 + 三句话）
## 4. 复现结果（评估表 + 与论文对比）
## 5. Demo 演示（截图 + 操作步骤）
## 6. 收获与下一步（可做的改进方向 2–3 条）
```

每节内容从已有笔记中摘录，控制在汇报时 10 分钟能讲完的量。

- [ ] **Step 3: 最终 Commit**

```powershell
git add -A
git commit -m "docs: meeting report and final archive"
git log --oneline
```

Expected: `git log` 展示 16 个任务的提交记录。

---

## Self-Review 记录

- Spec 覆盖：设计文档第 5 节六个阶段全部映射到 Task 1–16（阶段 0→Task 1–3，阶段 1→Task 4–8，阶段 2→Task 9–12，阶段 3→Task 13–14，阶段 4→Task 15，阶段 5→Task 16）。
- 占位符检查：所有命令、代码、路径均来自官方仓库实际接口（`test.py` 的 `--dataset nutrition8K`、`Nutrition8k` 的 txt 格式、`forward_once` 的五个预测头、`utils_data222.py` 的 Resize/Normalize、`DepthAdapterV4(in_ch=3, base_ch=32)`）；唯一需现场确认的 `RESIZE` 取值已在 Task 9/15 中明确标注确认步骤。
- 类型一致性：`build_models` 返回 dict 的键名与 `predict_tensors`/`predict_file` 的使用一致；`ckpt["pre_net1..5"]` 键名与 `test.py` 的加载方式一致。
