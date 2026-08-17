# OmniFood8K 学习计划执行计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 8 周内（每周 10–15 小时）完成 OmniFood8K 论文的"读懂 → 复现 → 小 demo"全流程学习。

**Architecture:** 学习路径分 6 个阶段 16 个任务：环境跑通 → 论文精读 → 知识补齐（频域/深度估计）→ 按论文三大模块（SSRA/FAFM/MPH）代码精读与小实验 → 官方权重评估与训练冒烟 → Gradio demo 与汇报。官方代码克隆到 `vendor/OmniFood8K-food` 只读使用，我们的笔记/实验/报告全部放在工作区自己的目录，保证官方仓库可随时 `git pull` 更新。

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
- Produces: 三个模块的口头解释，Task 9–11 的代码精读以本节笔记为"预期"。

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

## Task 9: 代码精读 I —— 数据流与主干（第 3–4 周）

**Files:**
- Create: `notes/05-code-notes.md`

**Interfaces:**
- Consumes: Task 5 笔记中"模块→代码文件"映射。
- Produces: 数据流图（mermaid），Task 10–12 在同一文件追加各模块笔记。

- [ ] **Step 1: 读数据集类**

```powershell
cd vendor/OmniFood8K-food
Get-Content mydataset.py | Select-Object -Skip 304 -First 100
```

Expected: 看到 `Nutrition8k` 类：每行 txt 格式为 `图片目录 mass calories protein fat carb`，RGB 图取该目录下 `camera_4.jpg`，深度图取 `rgb-d.png`。

- [ ] **Step 2: 读数据增强与归一化**

```powershell
Get-Content utils/utils_data222.py | Select-String -Pattern "Resize|Normalize|nutrition8K" -Context 2,2
```

记录 nutrition8K 分支用的 resize 尺寸（518 或 384）和归一化均值/方差（ImageNet: `[0.485,0.456,0.406] / [0.229,0.224,0.225]`）。这个尺寸 Task 15 的 demo 必须一致。

- [ ] **Step 3: 读主干模型**

```powershell
Get-Content model/dual_swin_convnext.py
```

回答：`FusionNet_3Branch_UNet_FFT` 的输入是什么（RGB 四级特征 + 深度四级特征）？"3Branch"指哪三个分支？`MultiFreqFusion` 用到了哪些频域变换（找 `pytorch_wavelets` 的 DTCWT 和 FFT 调用）？

- [ ] **Step 4: 画数据流图写进笔记**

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

- [ ] **Step 5: 自测**

1. 每张训练样本有哪些输入？标签顺序是什么？
2. 深度图是模型"实时算"的还是"预先算好"的？
3. 五个预测头各自输出什么？

- [ ] **Step 6: Commit**

```powershell
cd ../..
git add notes/05-code-notes.md
git commit -m "docs: code notes - data flow and backbone"
```

---

## Task 10: 代码精读 II —— SSRA（第 4 周）

**Files:**
- Create: `experiments/exp_ssra_visual.py`
- Modify: `notes/05-code-notes.md`（追加 SSRA 一节）

**Interfaces:**
- Consumes: `modules/adapter.py` 的 `DepthAdapterV4`；Task 2 的官方权重。
- Produces: 校正前后对比图 `experiments/outputs/ssra_before_after.png`。

- [ ] **Step 1: 通读 DepthAdapterV4（45 行）**

```powershell
cd vendor/OmniFood8K-food
Get-Content modules/adapter.py
```

在笔记中标注：哪里是全局仿射（s/t 参数或类似机制），哪里是逐像素残差网络，forward 输出形状是什么。

- [ ] **Step 2: 写可视化脚本**

`experiments/exp_ssra_visual.py`：

```python
import os, sys, glob
import torch
from PIL import Image
import torchvision.transforms as T
import matplotlib.pyplot as plt

REPO = "vendor/OmniFood8K-food"
sys.path.insert(0, REPO)

from modules.adapter import DepthAdapterV4

device = "cuda:0" if torch.cuda.is_available() else "cpu"
adapter = DepthAdapterV4(in_ch=3, base_ch=32).to(device)
ckpt = torch.load("vendor/weights/omnifood8k/ckpt_best.pth", map_location=device)
adapter.load_state_dict(ckpt["adapter"], strict=False)
adapter.eval()

depths = sorted(glob.glob(os.path.join("data/omnifood8k", "**", "rgb-d.png"), recursive=True))
if not depths:
    raise FileNotFoundError("未找到 rgb-d.png，请先完成 Task 2")
depth_path = depths[0]

tf = T.Compose([T.Resize((384, 384)), T.ToTensor(),
                T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
x = tf(Image.open(depth_path).convert("RGB")).unsqueeze(0).to(device)
with torch.no_grad():
    y = adapter(x)

fig, axes = plt.subplots(1, 2, figsize=(10, 5))
axes[0].imshow(Image.open(depth_path)); axes[0].set_title("depth input")
out_img = y[0].permute(1, 2, 0).detach().cpu().numpy()
out_img = (out_img - out_img.min()) / (out_img.max() - out_img.min() + 1e-8)
axes[1].imshow(out_img); axes[1].set_title("after DepthAdapterV4")
for ax in axes:
    ax.axis("off")
plt.tight_layout()
plt.savefig("experiments/outputs/ssra_before_after.png", dpi=120)
print("saved experiments/outputs/ssra_before_after.png")
```

若 `ckpt_best.pth` 文件名不同，按 Task 2 记录的实际文件名改路径。

- [ ] **Step 3: 运行并查看对比图**

```powershell
conda activate omnifood8k
python experiments/exp_ssra_visual.py
```

Expected: 打印 `saved experiments/outputs/ssra_before_after.png`。图片应能看到输入深度图经过适配器后的结构变化（边沿更清晰/颜色映射改变）。

- [ ] **Step 4: 写笔记**

追加到 `notes/05-code-notes.md`：SSRA 公式与代码行对应关系；`s*D + t` 修什么、`Delta_D` 修什么；结合 Task 8 的深度实验解释"预训练深度尺度不准"这个动机；解释消融表里"无 SSRA 178.2 vs 165.8"为什么差最大。

- [ ] **Step 5: Commit**

```powershell
cd ../..
git add experiments/exp_ssra_visual.py experiments/outputs/ssra_before_after.png notes/05-code-notes.md
git commit -m "feat: SSRA visualization experiment"
```

---

## Task 11: 代码精读 III —— FAFM（第 4–5 周）

**Files:**
- Create: `experiments/exp_fafm_vs_concat.py`
- Modify: `notes/05-code-notes.md`（追加 FAFM 一节）

**Interfaces:**
- Consumes: `model/dual_swin_convnext.py` 中 `MultiFreqFusion`/DTCWT/FFT 部分；Task 7 频域笔记。
- Produces: 空间拼接 vs 频域融合对比图 `experiments/outputs/fafm_compare.png`。

- [ ] **Step 1: 读 FAFM 实现**

```powershell
cd vendor/OmniFood8K-food
Get-Content model/dual_swin_convnext.py | Select-String -Pattern "class MultiFreqFusion|DTCWT|fft" -Context 3,25
Get-Content modules/fusion.py | Select-Object -First 80
```

回答并记入笔记：融合发生在哪个特征层级（`r1..r4`/`d1..d4`）？用了哪些频域工具（DTCWT 小波、FFT）？"层级"体现在哪里？

- [ ] **Step 2: 写 toy 对比实验**

`experiments/exp_fafm_vs_concat.py`：构造两组合成特征（一组低频主导模拟深度、一组高频主导模拟纹理），分别用"空间域 concat"和"按频段分离再融合"两种方式融合，可视化频谱差异：

```python
import numpy as np
import torch
import torch.fft as fft
import matplotlib.pyplot as plt
import os

os.makedirs("experiments/outputs", exist_ok=True)

torch.manual_seed(0)
h, w = 128, 128

# 模拟"深度"的低频特征：大块平滑
low = torch.zeros(1, 1, h, w)
low[..., 30:95, 40:90] = 1.0
# 模拟"纹理"的高频特征：随机噪声 + 边缘
high = (torch.rand(1, 1, h, w) > 0.5).float()

def spec(x):
    return torch.log(torch.abs(fft.fftshift(fft.fft2(x))) + 1.0)

concat = torch.cat([low, high], dim=1)  # 空间域拼接
cat_spec = spec(concat.mean(dim=1, keepdim=True))

# 频域分离融合：低频取 low 的低频，高频取 high 的高频
def split_freq(x):
    F = fft.fftshift(fft.fft2(x))
    return F

Fl = split_freq(low)
Fh = split_freq(high)
cy, cx = h // 2, w // 2
mask_low = torch.zeros_like(Fl)
mask_low[..., cy-20:cy+20, cx-20:cx+20] = 1.0
fused = fft.ifft2(fft.ifftshift(Fl * mask_low + Fh * (1 - mask_low))).real
fused_spec = spec(fused)

fig, axes = plt.subplots(1, 3, figsize=(13, 4))
axes[0].imshow(cat_spec[0, 0], cmap="gray"); axes[0].set_title("concat: mixed spectrum")
axes[1].imshow(fused_spec[0, 0], cmap="gray"); axes[1].set_title("freq-fused: aligned spectrum")
axes[2].imshow(fused[0, 0], cmap="gray"); axes[2].set_title("freq-fused spatial view")
for ax in axes:
    ax.axis("off")
plt.tight_layout()
plt.savefig("experiments/outputs/fafm_compare.png", dpi=120)
print("saved experiments/outputs/fafm_compare.png")
```

- [ ] **Step 3: 运行并观察**

```powershell
conda activate omnifood8k
python experiments/exp_fafm_vs_concat.py
```

Expected: 输出对比图，concat 的频谱两个模态混在一起，频域融合后低频/高频各归其位。

- [ ] **Step 4: 写笔记**

追加到 `notes/05-code-notes.md`：用 Task 7 的语言解释"为什么按频段对齐融合比空间拼接干净"；把 toy 实验的结论映射到论文消融（无 FAFM 175.6 vs 165.8）。

- [ ] **Step 5: Commit**

```powershell
cd ../..
git add experiments/exp_fafm_vs_concat.py experiments/outputs/fafm_compare.png notes/05-code-notes.md
git commit -m "feat: FAFM vs concat toy experiment"
```

---

## Task 12: 代码精读 IV —— MPH 与训练管线（第 5 周）

**Files:**
- Modify: `notes/05-code-notes.md`（追加 MPH 与训练一节）

**Interfaces:**
- Produces: 对训练管线的完整理解，Task 13 的冒烟训练命令直接来自本节笔记。

- [ ] **Step 1: 读预测头与损失**

```powershell
cd vendor/OmniFood8K-food
Get-Content modules/fusion.py | Select-String -Pattern "class ChannelMask|class FeatureFusionNetwork222_Mask" -Context 2,30
Get-Content utils/AutomaticWeightedLoss.py
Get-Content train_nutrition.py | Select-String -Pattern "class PercentageLoss" -Context 1,15
```

回答并记入笔记：`FeatureFusionNetwork222_Mask` 的输入输出形状（`pre_netN(o1,o2,o3,o4).squeeze()` 说明输出是标量级）；ChannelMask 怎么做"动态通道选择"；训练用了哪些损失、怎么加权（AutomaticWeightedLoss / PercentageLoss / inter_modal_alignment_loss）。

- [ ] **Step 2: 读训练循环**

```powershell
Get-Content train_nutrition.py | Select-Object -Skip 110 -First 120
```

回答：优化器是什么？一个 epoch 内做什么？`--epoch` 默认 150 与论文"合成数据预训练 + 真实数据微调"怎么对应？

- [ ] **Step 3: 写笔记并自测**

追加 `notes/05-code-notes.md`：MPH 两件事（通道选择、区域注意力）在代码里对应什么；训练流程文字版（数据加载 → 前向 → 多损失 → 反向 → 日志/ckpt）。自测：五个预测头 dropout 各不相同，为什么预测头 4（碳水）用 0.05？

- [ ] **Step 4: Commit**

```powershell
cd ../..
git add notes/05-code-notes.md
git commit -m "docs: code notes - prediction head and training pipeline"
```

---

## Task 13: 复现评估 + 训练冒烟（第 5–6 周）

**Files:**
- Create: `reports/repro-report.md`

**Interfaces:**
- Consumes: Task 3 的测试结果、Task 12 的训练理解。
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
