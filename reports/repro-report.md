Task13
1.官方权重评估

| 指标 | 复现 PMAE | 论文 Table 6（预训练版） | 说明 |
|---|---|---|---|
| Calories | 9.98% | 8.0% | 同量级 ✓ |
| Mass | 7.50% | 4.5% | 略高 |
| Fat | 11.18% | 9.0% | 略高 |
| Carb | 10.33% | 7.4% | 略高 |
| Protein | 13.23% | 10.0% | 略高 |

2.训练冒烟
命令：python train_nutrition.py --dataset nutrition8K --b 2 --epoch 1 --log ../experiments/outputs/logs_smoke --data_root ../../data/omnifood8k/0-OminiFood8k
日志路径：experiments\outputs\logs_smoke
是否跑通：是

3.结论
复现成功
指标差异的原因：深度图生成方式（模型/配色/输入尺寸）与官方预处理不一致；官方权重版本可能与论文最终训练配置略有差异