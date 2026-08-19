Task9
Step1
| 文件/目录 | 一句话职责 |
|---|---|
| `train_nutrition.py` | 训练入口：加载数据、建模型、训练循环、保存权重 |
| `test.py` | 评估入口：加载权重、跑测试集、打印 MAE/PMAE |
| `mydataset.py` | 数据集类（Nutrition8k 等）：读图、读标签、预处理 |
| `run.py` | 用 Depth-Anything-V2 从 RGB 生成深度图 |
| `model/` | 主干网络：Swin、ConvNeXt、融合网络 FusionNet_3Branch_UNet_FFT |
| `modules/` | 三大核心模块：adapter（SSRA）、fusion（FAFM/MPH） |
| `utils/` | 工具：数据加载器、损失、日志 |

Step3
flowchart LR
    A["RGB 图 camera_4.jpg"] --> B["SwinTransformer (net)"]
    C["深度图 rgb-d.png"] --> D["DepthAdapterV4 (adapter)"]
    D --> E["convnext_small (net2)"]
    B --> F["FusionNet_3Branch_UNet_FFT (net_cat)"]
    E --> F
    F --> G["5x FeatureFusionNetwork222_Mask"]
    G --> H["热量/质量/脂肪/碳水/蛋白质"]

Step4
自测
1.每张样本的输入有几个张量？深度图是"预先算好"还是"实时算"的？
2.双分支分别是什么网络？融合发生在哪一步？
3.五个预测头各自输出什么？
答：
1.两个；预先算好
2.一个是提取RGB图特征的SwinTransformer网络，另一个是提取深度图特征的convnext_small网络；融合发生在outputs_feature = net_cat([r1, r2, r3, r4], [d1, d2, d3, d4])这一步
3.五个预测头分别输出热量/质量/脂肪/碳水/蛋白质