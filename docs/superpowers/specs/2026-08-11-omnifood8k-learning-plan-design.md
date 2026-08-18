# OmniFood8K 学习计划设计文档

日期：2026-08-11
状态：已与用户确认

## 1. 目标

用户是本科生，正在跟随导师做项目，需要系统学习 CVPR 2026 Highlight 论文
《OmniFood8K: Single-Image Nutrition Estimation via Hierarchical Frequency-Aligned Fusion》。

学习目标按优先级排列：

1. 读懂论文：能独立讲清数据集、方法（SSRA / FAFM / MPH）、实验结论。
2. 复现：跑通官方代码，验证关键实验数字，理解训练/评估流程。
3. 做一个小 demo：用训练好的模型对单张食物图片预测营养值并可视化。

用户基线（已确认）：

- 每周可投入 10–15 小时，总周期约 8 周。
- 理解 Transformer 和 CLIP 的原理；学习过 SAM2；写过简单的 DNN 代码；会一点 PyTorch。
- 不需要零基础内容，但需要补齐论文特有的知识块（单目深度估计、频域融合、回归评估）。

## 2. 项目背景速览

- 任务：从单张 RGB 食物图像回归预测热量、蛋白质、脂肪、碳水（回归任务）。
- 数据集：OmniFood8K（8036 个中式菜品场景，含原料称重图、食谱、烹饪视频、六视角成品图、营养标注）；
  NutritionSynth-115K（11.5 万合成样本，用于预训练）。
- 方法（端到端，推理时仅需 RGB）：
  1. 预训练深度估计模型（Depth-Anything-V2）从 RGB 预测深度图；
  2. SSRA（Scale-Shift Residual Adapter）：全局仿射 sD+t + 逐像素残差 ΔD 校正深度；
  3. FAFM（Frequency-Aligned Fusion Module）：在频域分层对齐融合 RGB 与深度特征；
  4. MPH（Mask-based Prediction Head）：动态通道选择 + 区域感知注意力，回归营养值。
- 训练策略：先在合成数据上预训练，再在真实数据上微调；标准回归损失 + 多任务加权。
- 关键数字：热量 MAE 165.8（仅 RGB），优于需要真实深度的 FBFPN（172.4）；
  消融显示 SSRA 贡献最大（去掉后 MAE 约 +12）。

## 3. 官方资源

- 论文：https://arxiv.org/abs/2604.12356
- 项目主页：https://yudongjian.github.io/OmniFood8K-food/
- 代码：https://github.com/yudongjian/OmniFood8K-food
- 数据集：Google Drive（主页链接）
- 预训练主干权重（Swin / ConvNeXt）：Google Drive，放入项目 `pth/` 目录
- 官方训练好的权重：HuggingFace `dongjianjjjj/OmniFood8k`
- 代码结构：`train_nutrition.py`（训练）、`test.py`（测试）、`mydataset.py`（数据加载）、
  `run.py`（深度图生成）、`model/`（双 Swin + ConvNeXt 主干）、
  `modules/`（adapter=SSRA、fusion=FAFM、AFPN 等）、`utils/`（含 AutomaticWeightedLoss）。

## 4. 总体方案

采用"模块化项目制"：理解与动手始终交织，每个阶段有明确产出。

| 阶段 | 时间 | 核心任务 | 产出 |
|---|---|---|---|
| 0. 环境与跑通 | 第 1 周 | 搭环境、下载权重、用官方权重跑通 test | 跑通日志 + 环境笔记 |
| 1. 论文精读 | 第 2–3 周 | 逐章精读 + 补齐频域/深度估计等知识 | 精读笔记 + 频域实验 |
| 2. 代码框架导读 | 第 4–5 周 | 看懂文件职责、数据流、三大模块接口视图与训练/评估流程 | 框架笔记（职责表 + 数据流图 + 接口表） |
| 3. 完整复现 | 第 5–6 周 | 评估官方权重、跑通训练流程 | 复现报告 |
| 4. 小 demo | 第 6–7 周 | Gradio 网页 demo | 可运行 demo |
| 5. 收尾汇报 | 第 8 周 | 组会汇报材料 | 汇报 PPT/文档 |

三条设计原则：

1. 理解与动手交织：不允许出现"读了两个月没跑过一行代码"。
2. 复现不追求从头重训：完整重训 11.5 万合成 + 8036 真实样本对本科生 GPU 不现实，
   用"官方权重测试 + 小规模微调验证"替代，同样覆盖全部流程。
3. demo 建立在模块理解之上：复用阶段 2 的可视化能力（深度图、融合特征、预测结果）。

## 5. 各阶段详细内容

### 阶段 0：环境与跑通（第 1 周，约 10–12 小时）

- 搭建 conda 环境：Python 3.10 + PyTorch 2.x + CUDA；克隆官方仓库。
- 下载权重与数据：
  - Swin / ConvNeXt 预训练权重 → 项目 `pth/` 目录；
  - 官方 OmniFood8K 训练权重（HuggingFace）；
  - 数据集（Google Drive）——先确认体积，必要时只下载测试子集。
- 用官方权重跑通 `test.py`，对若干食物图推理，比较预测值与真实营养值。
- 产出：环境笔记（版本与踩坑记录）+ 跑通日志。

### 阶段 1：论文精读 + 知识补齐（第 2–3 周，约 20 小时）

论文逐章精读，每章产出约一页笔记：

- Intro / Related Work：领域背景、现有数据集（Food-101、Nutrition5K 等）对比。
- Dataset：数据收集流程、营养标注方法、NutritionSynth-115K 合成数据如何保证标注精确。
- Method：SSRA / FAFM / MPH 逐个公式推导。
- Experiments：主实验表、消融表逐项分析。

知识补齐（每块配一个小练习）：

1. 单目深度估计：读 Depth-Anything-V2 原理，理解"相对深度 vs 绝对深度"，
   以及为什么预训练深度在食物场景尺度不准（引出 SSRA 动机）。
2. 频域基础：傅里叶变换、2D FFT、高低频语义；用 numpy/torch 对图片 FFT + 滤波可视化。
3. 特征融合：早期/中期/晚期融合、空间域拼接的模态冲突；结合 CLIP 的对齐思想理解。
4. 回归与评估：MAE/MSE、营养值分布、多任务损失加权（AutomaticWeightedLoss）。

### 阶段 2：代码框架导读（第 4–5 周，约 12 小时）

按用户基础调整为"框架导读"：不逐行读代码，只建立骨架理解。

1. 项目总览与数据流（第 4 周）：文件职责表（train/test/mydataset/run/model/modules/utils）、
   `test.py` 的 `forward_once` 前向链、mermaid 数据流图。
2. 三大模块接口视图（第 4 周）：SSRA（`modules/adapter.py` 的 DepthAdapterV4）、
   FAFM（`model/dual_swin_convnext.py` 的 FusionNet_3Branch_UNet_FFT/MultiFreqFusion）、
   MPH（`modules/fusion.py` 的 FeatureFusionNetwork222_Mask/ChannelMask/AttentionFusion），
   每个只记录"输入 → 输出 → 所在文件 → 一句话作用"。
3. 训练与评估流程骨架（第 5 周）：`test.py` 与 `train_nutrition.py` 的环节顺序、损失函数清单。
4. 一页总结（第 5 周）：总图 + 三段式讲解稿，对照论文 Figure 3。

产出：一份框架笔记（文件职责表 + 数据流图 + 模块接口表 + 流程骨架 + 一页总结）。

### 阶段 3：完整复现（第 5–6 周，约 20 小时）

- 必做：用官方权重在测试集上评估，指标与论文表格对比（量级一致即达标）。
- 必做：跑通训练脚本（小 batch、少量数据，验证流程可运行）。
- 选做：小规模微调（如 Nutrition5K 上微调约 10 epoch，对比前后指标）；
  复现一个消融（如去掉 FAFM 改为直接拼接）。
- 产出：复现报告（评估表 + 训练曲线 + 与论文对比）。

### 阶段 4：小 demo（第 6–7 周，约 12 小时）

- 首选：Gradio 网页 demo——上传食物图片，显示热量/蛋白质/脂肪/碳水，同时展示深度图。
- 备选：命令行脚本 demo（输入图片路径，输出营养值）。
- 产出：可运行 demo + 演示截图。

### 阶段 5：收尾（第 8 周，约 8 小时）

- 组会汇报：背景 → 数据集 → 三个模块 → 复现结果 → demo 演示 → 下一步方向。
- 全部学习笔记归档到项目 docs 目录。

## 6. 风险与应对

| 风险 | 应对 |
|---|---|
| Google Drive / HuggingFace 下载受限 | 使用 hf-mirror 镜像、请导师协助、或先跑通 Nutrition5K 权重 |
| GPU 资源有限 | 以官方权重测试为主，训练只做小规模验证 |
| 数据集体积过大 | 先确认体积，只下载测试集/部分类别 |
| 代码注释少 | 对照论文公式逐行读；必要时邮件联系作者（README 有邮箱） |
| 时间被占用导致进度落后 | 模块实验降级为"读代码 + 可视化"，保住最小产出 |

## 7. 验收标准

- 阶段 0：`test.py` 成功输出预测结果。
- 阶段 1：能不看笔记讲清每个模块的作用（自测或讲给同学听）。
- 阶段 2：能讲清每个文件的职责、数据流和三大模块的输入输出。
- 阶段 3：复现报告中评估指标与论文量级一致。
- 阶段 4：demo 能对任意一张食物图片预测营养。

## 8. 范围说明

- 本计划覆盖"读懂 → 复现 → demo"全过程，不含零基础 ML 教学。
- 不做从头完整重训（11.5 万合成数据 + 8036 真实样本），除非用户提供充足 GPU 资源后另行调整。
- 下一步：将本设计转化为可执行的周级任务计划（writing-plans）。
