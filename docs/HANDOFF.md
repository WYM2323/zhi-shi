# OmniFood8K 学习项目交接文档

> 本文档写给接手本项目的任何新 agent / 协作者。阅读顺序：本文 → `docs/superpowers/specs/` 设计 → `docs/superpowers/plans/` 计划 → `notes/` 笔记 → `reports/OmniFood8K学习讲义.md`。

## 1. 项目一句话

复现并学习 CVPR 2026 Highlight 论文《OmniFood8K: Single-Image Nutrition Estimation via Hierarchical Frequency-Aligned Fusion》：从单张 RGB 食物照片回归预测 热量/质量/脂肪/碳水/蛋白质，已走完"读懂 → 复现 → Gradio demo"全流程。

## 2. 目录与状态

```
D:\我的文件夹\Codex\4.预测食品营养成分\
├── notes/            # 学习笔记（01-run-log / 02-paper / 03-freq / 04-depth / 05-code）
├── experiments/      # 深度图批量生成脚本、频域实验、输出
├── reports/          # 复现报告、组会大纲、讲义 md + pdf
├── demo/             # Gradio demo（app.py / test_app.py）
├── docs/superpowers/ # 设计文档、16 任务执行计划、PDF 生成计划
├── data/omnifood8k/  # 数据集（已解压 + 全部场景深度图已生成）
├── vendor/OmniFood8K-food/   # 官方代码（含本地修复，勿提交上游）
├── vendor/Depth-Anything-V2/ # 深度估计模型仓库
└── vendor/weights/   # 官方 ckpt、深度模型权重、主干预训练权重
```

git 仓库已初始化，提交链完整；提交者身份已配置（用户 wym）。

## 3. 环境

- conda 环境：`omnifood8k`（Python 3.10.20，torch 2.11.0+cu128）
- GPU：RTX 5070 Ti Laptop（12GB）；**cu128 是 Blackwell 必需**
- 关键依赖：transformers、timm、pytorch_wavelets（conda-forge 装）、open3d、gradio、pytest
- `depth_anything_v2` 已通过 site-packages 里的 `depth_anything.pth`（**GBK 编码**，勿改）全局可 import

## 4. 数据与权重（全部就绪）

| 资源 | 路径 |
|---|---|
| 数据集（解压） | `data/omnifood8k/0-OminiFood8k/`（8036 场景六视角图 + train/test txt） |
| 深度图 | 全部 8036 场景已有 `rgb-d.png`（Depth-Anything-V2 vitl，Inferno 配色） |
| 官方 OmniFood8K 权重 | `vendor/weights/omnifood8k/ckpt_best.pth`（3.24GB） |
| 深度模型权重 | `vendor/weights/depth_anything/depth_anything_v2_vitl.pth`（1.34GB） |
| Swin/ConvNeXt 主干预训练 | `vendor/OmniFood8K-food/pth/` |

txt 格式：`场景ID 质量 热量 蛋白质 脂肪 碳水`（train 5668 行 / test 2368 行）。

## 5. 官方代码的本地修复（重要，`git pull` 会冲突）

1. `vendor/OmniFood8K-food/utils/utils_data222.py`
   - `nutrition8K` 分支 `base_path` 原硬编码作者 Linux 路径 → 改为 `args.data_root`；图片目录 `1-data` → `8036`；
   - `num_workers=32` → `0`（Windows spawn 会让每个 worker 重新加载 3.24GB ckpt，内存爆炸闪退）。
2. `vendor/OmniFood8K-food/run.py`
   - 深度权重路径硬编码 → 相对脚本定位 `vendor/weights/depth_anything/`；
   - `--input-size` 默认 `[640,480]`（列表，接口要整数）→ `518`。
3. `vendor/OmniFood8K-food/train_nutrition.py`
   - swin/convnext 权重路径硬编码 → `./pth/...`。

## 6. 关键事实（防被二手信息误导）

- 任务是**回归**；论文指标是 **PMAE（%）**，不是 MAE（kcal）；网上 papernotes 解读的 165.8 等数字**不在论文中**。
- 消融（Table 5）是**增量式**添加模块：Mean PMAE 17.9→17.0→16.8→16.5，**FAFM 收益最大**；不是"SSRA 最重要"。
- Table 6：NutritionSynth-115K 预训练后 Mean 8.6→7.8。
- 复现结果：Calories PMAE 9.98%（论文预训练版 8.0%）；demo 场景 80 热量预测 1421.5 vs 真值 1337.3。
- 论文三模块公式：SSRA 为式 (1)(2)(3)（α·d+β、f_θ、相加），对应代码 `adapter.py` 的 alpha/beta/refine。

## 7. 已知问题 / 待办

- demo 对**数据集图片**预测良好，对**用户自定义照片**预测不准（单根胡萝卜预测 834 kcal）：主因是分布偏移（domain shift）+ 深度图失去尺度锚点，非预处理 bug；待自查 EXIF 旋转。
- 可做的下一步：① 验证 NutritionSynth-115K 预训练收益；② 对齐深度图预处理逼近论文数字；③ 扩展 demo（多视角/食材识别/批量）；④ 组会 PPT。
- `reports/.tool-test.txt` 为测试残留，可删。
- 本会话的执行工具曾长时间故障（exec 报 helper_unknown_error）——新 agent 开工前先自测。

## 8. 常用命令

```cmd
conda activate omnifood8k
:: 评估（cwd=vendor\OmniFood8K-food）
python test.py --dataset nutrition8K --ckpt ../../vendor/weights/omnifood8k/ckpt_best.pth --data_root ../../data/omnifood8k/0-OminiFood8k --log ./test_logs
:: 训练冒烟（cwd=项目根）
python vendor\OmniFood8K-food\train_nutrition.py --dataset nutrition8K --b 2 --epoch 1 --log experiments\outputs\logs_smoke --data_root data\omnifood8k\0-OminiFood8k
:: 批量深度图
python experiments\gen_depth_batch.py --split test|train
:: demo
python demo\app.py --ckpt vendor\weights\omnifood8k\ckpt_best.pth
```

## 9. 沟通约定

- 中文交流，面向本科小白讲解；先给结论再给过程；用词避免过度学术化。
- 每完成一步先自我验证（以命令输出为准）再汇报，不空口宣称完成。
- 官方 vendor 仓库只做本地适配，不提交上游；改动需在笔记/文档里记录。
