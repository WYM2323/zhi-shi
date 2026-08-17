# Task 3 运行日志：官方权重评估

日期：2026-08-12

## 命令

```bash
python test.py --dataset nutrition8K --ckpt ../../vendor/weights/omnifood8k/ckpt_best.pth --data_root ../../data/omnifood8k/0-OminiFood8k --log ./test_logs
```

（工作目录为 `vendor/OmniFood8K-food`）

## 环境

- torch 2.11.0+cu128（RTX 5070 Ti Laptop GPU，12GB 显存）
- 数据集：OmniFood8K 测试集 2368 张（`test_new333.txt`），深度图为 Depth-Anything-V2 vitl 生成
- 官方权重：`ckpt_best.pth`（epoch 71，3.24GB）

## 结果

| 指标 | 复现 PMAE | 论文 Table 6（预训练版） | 说明 |
|---|---|---|---|
| Calories | 9.98% | 8.0% | 同量级 ✓ |
| Mass | 7.50% | 4.5% | 略高 |
| Fat | 11.18% | 9.0% | 略高 |
| Carb | 10.33% | 7.4% | 略高 |
| Protein | 13.23% | 10.0% | 略高 |

结论：复现跑通。**重要更正：论文 Table 3/4 的指标是 PMAE（%），不是 MAE（kcal）**；二手解读（papernotes.org）里的 165.8 等 MAE 数字经与论文原文核对不存在，不要引用。复现 Calories PMAE 9.98% 与论文预训练版 8.0% 同量级；其余指标略高，可能因为我们用 Depth-Anything-V2 生成的深度图配色与官方预处理不一致。

## 踩坑记录

### 闪退：DataLoader num_workers=32 导致内存爆炸

- 现象：`test.py` 运行约一半（tqdm 出现后不久）进程无报错直接退出。
- 根因：`utils/utils_data222.py` 中 train/test DataLoader 均为 `num_workers=32`。
  Windows 上 DataLoader worker 用 spawn 启动，每个 worker 会重新导入主脚本并执行模块级代码，
  即每个 worker 都重新构建全部模型并加载 3.24GB checkpoint（约 4–6GB 内存/worker），
  32 个 worker 同时加载导致内存耗尽，进程被系统静默杀死。
- 修复：本地将 `num_workers` 改为 `0`（推理单进程即可）。
- 验证：改为 0 后完整测试约 3 分钟跑完，结果如上。

### 其他本地适配（同样在 vendor 仓库内，不提交上游）

- `utils_data222.py` 的 `nutrition8K` 分支 `base_path` 原本硬编码作者机器 Linux 路径，
  已改为 `args.data_root`，图片目录改为 `8036`。
- 数据集 zip 不含 `rgb-d.png` 深度图，需先用 `experiments/gen_depth_batch.py` 生成。
- `run.py` 的权重路径原本硬编码作者机器 Linux 路径，已改为相对脚本定位
  `vendor/weights/depth_anything/`。
- `run.py` 的 `--input-size` 默认值原为列表 `[640,480]`（Depth-Anything-V2 接口要整数），已改为 `518`。
- 在 conda 环境 site-packages 放置 `depth_anything.pth`（**GBK 编码**，Python 3.10 的 site 模块用系统编码读取，
  UTF-8 中文路径会被乱码）指向 `vendor/Depth-Anything-V2`，全局 import 生效，无需 PYTHONPATH。
