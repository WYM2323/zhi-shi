Task9
Step 1
| 文件/目录 | 一句话职责 |
|---|---|
| `train_nutrition.py` | 训练入口：加载数据、建模型、训练循环、保存权重 |
| `test.py` | 评估入口：加载权重、跑测试集、打印 MAE/PMAE |
| `mydataset.py` | 数据集类（Nutrition8k 等）：读图、读标签、预处理 |
| `run.py` | 用 Depth-Anything-V2 从 RGB 生成深度图 |
| `model/` | 主干网络：Swin、ConvNeXt、融合网络 FusionNet_3Branch_UNet_FFT |
| `modules/` | 三大核心模块：adapter（SSRA）、fusion（FAFM/MPH） |
| `utils/` | 工具：数据加载器、损失、日志 |

Step 3
flowchart LR
    A["RGB 图 camera_4.jpg"] --> B["SwinTransformer (net)"]
    C["深度图 rgb-d.png"] --> D["DepthAdapterV4 (adapter)"]
    D --> E["convnext_small (net2)"]
    B --> F["FusionNet_3Branch_UNet_FFT (net_cat)"]
    E --> F
    F --> G["5x FeatureFusionNetwork222_Mask"]
    G --> H["热量/质量/脂肪/碳水/蛋白质"]

Step 4
自测
1.每张样本的输入有几个张量？深度图是"预先算好"还是"实时算"的？
2.双分支分别是什么网络？融合发生在哪一步？
3.五个预测头各自输出什么？
答：
1.两个输入张量（RGB 图 + 深度图），标签不算输入；预先算好
2.一个是提取RGB图特征的SwinTransformer网络，另一个是提取深度图特征的convnext_small网络，深度分支是 adapter（SSRA 校正）→ convnext_small 两步；融合发生在outputs_feature = net_cat([r1, r2, r3, r4], [d1, d2, d3, d4])这一步
3.五个预测头分别输出热量/质量/脂肪/碳水/蛋白质

Task10
Step 1:SSRA —— 看 modules/adapter.py（只有 45 行）
输入 = 3 通道深度图；输出 = 校正后的深度图；参数 alpha/beta/refine 对应论文 α/β/f_θ。

Step 2: FAFM —— 只看类签名
输入 = [r1,r2,r3,r4]（Swin 四级特征）+ [d1,d2,d3,d4]（ConvNeXt 四级特征）；输出 = o1..o4（融合后的四级特征）。内部用了 pytorch_wavelets 的 DTCWT 小波 + FFT（知道这点即可，不用读实现）。

Step 3: MPH —— 只看类签名
输入 = 融合特征 o1..o4；输出 = 标量（squeeze 后）。ChannelMask 做通道选择、AttentionFusion 做空间注意力（对应论文"动态通道选择 + 区域感知注意力"）。

Step 4
| 模块 | 文件 | 关键类 | 输入 | 输出 | 一句话作用 |
|---|---|---|---|---|---|
| SSRA | modules/adapter.py | DepthAdapterV4 | 深度图 | 校正深度图 | 修全局尺度 + 局部细节 |
| FAFM | model/dual_swin_convnext.py | FusionNet_3Branch_UNet_FFT / MultiFreqFusion | RGB 4 级 + 深度 4 级特征 | 融合 4 级特征 | 频域对齐融合双模态 |
| MPH | modules/fusion.py | FeatureFusionNetwork222_Mask / ChannelMask / AttentionFusion | 融合特征 o1..o4 | 标量（5 个预测头各 1 个） | 通道选择 + 空间注意力后回归 |

Step 5 
自测
问：
不看代码，说出三个模块各自的输入、输出、所在文件。
答：
1.SSRA：输入深度图，输出对齐后的深度图，在modules/adapter.py
2.FAFM：输入RGB和深度特征，输出融合特征，在model/dual_swin_convnext.py
3.MPH：输入融合特征，每个预测头输出一个标量，5 个预测头 → 热量/质量/脂肪/碳水/蛋白质 5 个数值，在modules/fusion.py

Task11
Step 4
评估流程：解析参数➡️构建模型➡️加载checkpoint➡️构建测试dataloader➡️循环：前向 → 累加 L1 误差 → 打印 MAE/PMAE
训练流程：解析参数➡️构建模型+损失➡️构建测试/训练dataloader➡️训练循环：前向 → 多损失加权 → 反向 → 日志 → 定期保存 ckpt
损失清单：L1（营养值回归）、PercentageLoss、AutomaticWeightedLoss（多任务加权）、inter_modal_alignment_loss（跨模态对齐）

Step 5
自测
1.train 和 test 各自的流程有几个环节？
2.--epoch 默认 150 与论文"合成数据预训练 + 真实数据微调"怎么对应（提示：一个脚本可重复跑两个阶段）？
3.checkpoint 里存了哪些键（结合 Task 3 已见过的 ckpt）？
答：
1.train有四个环节，test有五个环节
2.同一个脚本可重复跑两个阶段，所以预训练和微调都用150即可
3.net、net2、adapter、net_cat、pre_net1~5、optimizer、epoch

Task12
Step 1
数据流：RGB+深度 → 双主干 → 融合 → 预测头
三大模块位置：SSRA: modules/adapter.py; FAFM: model/dual_swin_convnext.py; MPH: modules/fusion.py
训练入口：train_nutrition.py
评估入口：test.py

Step 2
输入：单张 RGB 食物照片（深度图预先由 Depth-Anything-V2 生成）
处理：SSRA 校正深度 → FAFM 频域融合 RGB/深度特征 → MPH 聚焦食材区域
输出：热量、质量、脂肪、碳水、蛋白质五个数值