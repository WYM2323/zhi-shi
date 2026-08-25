# Task B：对齐深度图预处理，逼近论文 8.0%（Calories PMAE）

日期：2026-08-（本会话）
目标：把复现的 Calories PMAE 从 9.98% 尽量逼近论文预训练版 8.0%（Table 6）。

## 背景与假设

- 复现基线（官方权重 + 官方测试集 2368 张）：Calories PMAE 9.98%。
- 论文预训练版为 8.0%，差异主因是“深度图生成/预处理与官方不完全一致”。
- 已定位一处明确差异（HANDOFF/运行日志也提到）：
  - 我们的批量生成脚本 `experiments/gen_depth_batch.py` 用 **cv2 COLORMAP_INFERNO** 给深度图上色。
  - 官方 `vendor/OmniFood8K-food/run.py` 用 **matplotlib `Spectral_r`** 给深度图上色（`cmap = matplotlib.colormaps.get_cmap('Spectral_r')`，保存前 `[:, :, ::-1]` 转 BGR）。
- 模型把 `rgb-d.png` 当作 3 通道 RGB 伪彩图输入（`mydataset.Nutrition8k` 用 cv2.imread → BGR2RGB → Resize(384,384)+ImageNet 归一化）。因此**伪彩配色不一致会直接改变喂给模型的分布**，影响预测。

## 实验设计

- 用测试集前 N 个场景做**子集对照**（子集内 PMAE 不能和完整测试集 9.98% 直接比，但同一子集内比 Inferno vs Spectral_r 的方向有效）。
- 生成脚本：`experiments/gen_depth_variants.py`（复刻官方 run.py 配方：input_size=518、逐图 min-max 到 uint8、`Spectral_r` 上色、BGR 保存）。
- 评估脚本：`experiments/eval_depth_variants.py`（与 vendor/test.py 一致的预处理与前向，可指定 `--depth-dir` 指向不同配色的深度目录）。

## 结果

同一子集（测试集前 300 个场景）内对照：

| 深度配色 | 子集大小 | Calories PMAE | Mass | Fat | Carb | Protein | Mean |
|---|---|---|---|---|---|---|---|
| Inferno（现状） | 60 | 9.3950 | 5.3095 | 9.8521 | 8.6415 | 10.9134 | 8.8223 |
| Inferno（现状） | 300 | 7.3434 | 5.9951 | 7.7557 | 9.0163 | 11.2497 | 8.2720 |
| Spectral_r（官方配方） | 300 | 7.0356 | 4.8784 | 7.1227 | 8.2001 | 10.7284 | 7.5930 |

结论（子集级）：**固定同一个 300 子集，Spectral_r 全面优于 Inferno**——Calories 7.04% vs 7.34%（-0.31），Mean 7.59% vs 8.27%（-0.68），其余 4 项全部下降。说明官方 `run.py` 的 `Spectral_r` 伪彩配色确实是“官方预处理”的一部分，改用它能拉近与论文的距离。

> 注意：子集 PMAE 与完整测试集的 9.98% 不可直接比较（前 300 个场景难度更低），只能在同一子集内比 Inferno vs Spectral_r。

## 完整测试集验证（已完成）

已生成全量 2368 个测试场景的 Spectral_r 深度图（`experiments/outputs/depth_variants/spectral/`），并跑完整测试集评估。同一评估脚本在 Inferno（现状数据）下复现了既有基线 9.9823%（与 vendor/test.py 的 9.98% 一致），口径可信。

| 指标 | Inferno（原基线） | Spectral_r（官方配方） | 论文（预训练版） |
|---|---|---|---|
| Calories | 9.9823% | 8.4628% | 8.0% |
| Mass | 7.5001% | 4.5753% | 4.5% |
| Fat | 11.1779% | 9.8242% | 9.0% |
| Carb | 10.3278% | 7.2588% | 7.4% |
| Protein | 13.2313% | 12.0585% | 10.0% |
| Mean | 10.4439% | 8.4359% | 7.8% |

## 结论

- **已定位并修复一处关键预处理偏差**：官方 `run.py` 用 `Spectral_r` 伪彩给深度图上色，而我们的批量脚本用 `cv2.COLORMAP_INFERNO`。模型把 `rgb-d.png` 当 3 通道 RGB 输入，配色不同 = 输入分布不同，直接压低预测精度。
- **改用官方 Spectral_r 后**：完整测试集 Calories PMAE 9.98% → **8.46%**（距论文 8.0% 只剩 0.46）；Mean 10.44% → **8.44%**；Mass 7.50%→4.58%（接近论文 4.5%），Carb 10.33%→7.26%（非常接近论文 7.4%）。
- **剩余差异**（8.46% vs 8.0%）不大，可能来自：深度估计的 input-size/模型版本细节、或官方在训练集上的深度图生成方式与我们不完全一致；可作为后续继续排查方向。
- **落地建议**：要让 `data/` 里的 `rgb-d.png` 与官方一致，应把 `experiments/gen_depth_batch.py` 的上色从 `COLORMAP_INFERNO` 改为官方 `Spectral_r` 配方（并重新生成本地深度图），训练/评估都会受益。

## 本地适配说明

- 官方仓库 `vendor/OmniFood8K-food/run.py` 未做改动；为对比不同配色，我们在 `experiments/` 下新增了两个实验脚本（不改 vendor 源码、不提交上游）。
- 生成/评估脚本与结论在此记录。
