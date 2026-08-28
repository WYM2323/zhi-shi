# OmniFood8K 食物营养估计：从论文到 Demo 的完整讲义

> 一份面向小白的教学与复习讲义，带你从零读懂 CVPR 2026 论文
> 《OmniFood8K: Single-Image Nutrition Estimation via Hierarchical Frequency-Aligned Fusion》

---

## 目录

- 第 1 章 背景与任务：我们到底在解决什么问题
- 第 2 章 数据集：OmniFood8K 与 NutritionSynth-115K
- 第 3 章 方法总览：一张图看懂整个模型
- 第 4 章 SSRA：给"不太准"的深度图做校正
- 第 5 章 FAFM：在频域里做特征融合
- 第 6 章 MPH 与预测头：聚焦食材、输出营养值
- 第 7 章 训练与评估：代码骨架怎么跑起来
- 第 8 章 复现实践：我们踩过的坑（新手必看）
- 第 9 章 实验结果：论文数字与我们的复现
- 第 10 章 总结与下一步
- 附录 A 常用命令速查
- 附录 B 术语表

---

## 第 1 章 背景与任务：我们到底在解决什么问题

### 1.1 为什么要做"食物营养估计"

每天吃进去多少热量、蛋白质、脂肪、碳水，直接关系到肥胖、糖尿病、心血管疾病等慢性病的预防。但传统做法靠营养师人工估算或自己查表记录，又慢又不准。于是研究者想让**计算机看一眼食物的照片，就自动报出营养值**——这就是"食物营养估计"。

### 1.2 现有方法的两大限制

论文指出此前的方法有两个致命问题：

1. **数据偏西方菜系**：像 Nutrition5K 这类数据集以汉堡、沙拉等西餐为主，中式菜肴（炖、炒、蒸，食材堆叠复杂）覆盖严重不足；
2. **依赖深度传感器**：很多先进方法需要"深度相机"拍出深度图（带距离信息的图）才能估算体积和热量，但日常大家用手机拍的是普通 RGB 照片，没有深度信息，这些方法在真实场景根本用不了。

**本文的回答**：① 建一个覆盖中式菜肴的多模态数据集 OmniFood8K + 大规模合成数据集 NutritionSynth-115K；② 提出一套**只用单张 RGB 照片**就能预测营养的端到端框架（SSRA + FAFM + MPH）。

### 1.3 任务类型：回归（Regression），不是分类

这是最容易搞混的概念，先讲清楚：

- **分类**：输出是"类别"，比如"这是宫保鸡丁还是麻婆豆腐"（离散的）；
- **回归**：输出是"数值"，比如"热量 800 千卡"（连续的）。

本文任务是**回归**：输入一张图，输出五个连续数值——**热量（kcal）、质量（g）、脂肪（g）、碳水（g）、蛋白质（g）**。模型用一个线性层输出标量，损失函数用 L1 Loss。

### 1.4 评价指标：MAE 和 PMAE

- **MAE（平均绝对误差）**：预测值和真值之差的绝对值取平均。MAE 越小越好。
- **PMAE（百分比平均绝对误差）**：MAE 除以该指标的真值总和再乘 100%。因为不同数据集热量范围不同（有的几百、有的几千），用百分比更方便跨数据集比较。

> 论文主表用的是 **PMAE（%）**，不是 MAE（kcal）。这一点我们后来核对原文时纠正过——网上有些二手解读把数字写错了，学习时一定要以原文为准。

### 本章小结

- 任务 = 回归，输出 5 个营养数值；
- 论文解决"数据缺中式菜"和"依赖深度传感器"两个问题；
- 评价看 PMAE（%）。

---

## 第 2 章 数据集：OmniFood8K 与 NutritionSynth-115K

### 2.1 OmniFood8K：真实世界的中式菜品数据集

包含 **8,036 个真实烹饪场景**，每个场景覆盖完整链路：

| 模态 | 说明 |
|---|---|
| 原料称重图 | 每种食材单独称重并拍照（这是营养标注的源头） |
| 食谱 | 结构化中文/英文菜谱文本 |
| 烹饪视频 | 完整烹饪过程 |
| 六视角成品图 | 从 6 个角度拍成品菜（我们只用其中 `camera_4.jpg`） |
| 营养标注 | 热量/蛋白质/脂肪/碳水/质量 |

**营养标注怎么来的**：真实称重得到每种食材质量 → 查官方营养数据库 → 按配方加总计算。所以标注是"称出来的"，不是猜的，精度高。

### 2.2 NutritionSynth-115K：合成数据的"生态位"

**它是什么**：论文 3.5 节写明——对 OmniFood8K 的成品图做**前景分割**，把分割出的食物按原始比例**裁剪/重组**，生成 11.5 万张"新图"。因为是按比例重组的，营养标签可以精确换算。

**它的作用**：不是拿来考试的，是拿来**练手的**。模型先在这 11.5 万张合成图上预训练（见识更多样的食材组合和份量），再在真实数据上微调。类比：

> OmniFood8K = 真题试卷（考场）；NutritionSynth-115K = 海量练习题（预训练补给站）。

论文 Table 6 证明预训练确实有用：Mean PMAE 从 8.6% 降到 7.8%。

### 2.3 数据文件格式（复现时必须懂）

下载解压后，顶层目录叫 `0-OminiFood8k`（作者笔误，保持原名）。里面：

```text
0-OminiFood8k/
├── 8036/<场景ID>/camera_0.jpg ... camera_5.jpg   # 六视角图
├── train_new333.txt   # 5668 行训练划分
├── test_new333.txt    # 2368 行测试划分
├── Recipe/            # 食谱文本
└── ReadMe.txt
```

txt 每行格式（**注意顺序**）：

```text
场景ID  质量  热量  蛋白质  脂肪  碳水
80      173.5 1337.3 13.3   21.5  18.6
```

> 坑：数据集压缩包里**没有深度图** `rgb-d.png`，需要自己用 Depth-Anything-V2 生成（见第 8 章）。

### 本章小结

- OmniFood8K = 真实数据，称重标注，用于评测与微调；
- NutritionSynth-115K = 合成数据，前景分割重组，用于预训练；
- 训练/测试划分在两个 txt 文件里，列顺序是 质量/热量/蛋白质/脂肪/碳水。

---

## 第 3 章 方法总览：一张图看懂整个模型

### 3.1 端到端框架的含义

"端到端"指从原始输入（一张照片）到最终输出（五个营养值）的**整条链路一起训练**，中间不需要人工特征工程。推理时只需一张 RGB 图。

### 3.2 整体数据流

```mermaid
flowchart LR
    A["RGB 图 camera_4.jpg"] --> B["SwinTransformer (net)"]
    C["深度图 rgb-d.png"] --> D["DepthAdapterV4 (adapter)  = SSRA"]
    D --> E["convnext_small (net2)"]
    B --> F["FusionNet_3Branch_UNet_FFT (net_cat)  = FAFM"]
    E --> F
    F --> G["5x FeatureFusionNetwork222_Mask  = MPH"]
    G --> H["热量/质量/脂肪/碳水/蛋白质"]
```

用文字翻译一遍：

1. RGB 图喂给 **SwinTransformer**（Transformer 视觉主干），抽出一组特征 `r1~r4`（不同层级的特征图）；
2. 预先生成的深度图先经过 **SSRA（adapter）** 校正，再喂给 **ConvNeXt**（卷积主干），抽出特征 `d1~d4`；
3. 两组特征在 **FAFM（net_cat）** 里融合，得到融合特征 `o1~o4`；
4. 五个 **MPH 预测头**分别从融合特征回归出热量/质量/脂肪/碳水/蛋白质。

### 3.3 三个创新模块的一句话总结

| 模块 | 一句话 |
|---|---|
| SSRA | 把预训练深度图"校准"到食物场景可用（修尺度 + 修细节） |
| FAFM | 让 RGB 和深度特征在频域里各取所长地融合 |
| MPH | 先选"哪些特征通道有用"，再看"哪些区域是食物"，最后回归 |

### 本章小结

双主干（Swin + ConvNeXt）→ 频域融合（FAFM）→ 掩码预测头（MPH），深度分支前有 SSRA 校正。

---

## 第 4 章 SSRA：给"不太准"的深度图做校正

### 4.1 动机：为什么深度图需要校正

深度图是用预训练模型 **Depth-Anything-V2**（基于 DINOv2 特征、大规模数据训练的单目深度模型）从 RGB 图"猜"出来的。它有两个毛病：

1. **整体尺度不对**：它输出的是"相对深度"（谁前谁后、大致比例），没有绝对单位，同一盘菜可能整体偏大或偏小；
2. **局部结构糊**：盘沿、堆叠食材这些细节容易失真。

SSRA 就针对这两类问题各修一块。

### 4.2 论文公式（4.1 节，编号 (1)(2)(3)）

```text
(1) d_global = α · d_mono + β     # 全局校正：缩放 + 平移
(2) d_res    = f_θ(d_global)      # 局部残差：浅层卷积网络修细节
(3) d_out    = d_global + d_res   # 最终校正深度
```

合并写就是：

```text
d_out = α · d_mono + β + f_θ(α · d_mono + β)
```

注意：残差网络的**输入是全局校正后的深度**，不是原始深度。网上常见的简写 `D_hat = s·D + t + ΔD` 只是符号换名：s↔α、t↔β、D↔d_mono、ΔD↔d_res。

### 4.3 代码逐行解释（modules/adapter.py）

```python
class DepthAdapterV4(nn.Module):
    def __init__(self, in_ch=1, base_ch=16):
        super().__init__()
        # α：全局缩放系数，初始为 1（先不缩放）
        self.alpha = nn.Parameter(torch.ones(1))
        # β：全局平移系数，初始为 0（先不平移）
        self.beta = nn.Parameter(torch.zeros(1))
        # f_θ：一个三层小卷积网络，负责逐像素残差
        self.refine = nn.Sequential(
            nn.Conv2d(in_ch, base_ch, 3, padding=1),  # 3x3 卷积
            nn.ReLU(inplace=True),
            nn.Conv2d(base_ch, base_ch, 3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(base_ch, 1, 3, padding=1),      # 输出单通道残差
        )

    def forward(self, d_mono):
        d_global = self.alpha * d_mono + self.beta   # 公式(1)
        d_res = self.refine(d_global)                 # 公式(2)
        return d_global + d_res                       # 公式(3)
```

**新手解释**：
- `nn.Parameter` = 会被梯度更新的可学习参数，和普通变量不同；
- `alpha * d_mono + beta`：把整张深度图乘一个数再加一个数，等于整体调亮/调暗、调大小——对应"修全局尺度"；
- `refine`：一个小 CNN 逐像素预测"该加多少修正量"——对应"修局部细节"；
- 最终 `d_global + d_res`：校正后的深度图。

> 验证小技巧：加载官方 checkpoint 后，`ckpt['adapter']` 里的键就是 `alpha`、`beta`、`refine.*`，和代码一一对应。

### 本章小结

SSRA = 全局仿射（α、β）+ 局部残差（小 CNN），把预训练深度图校准到食物场景可用。

---

## 第 5 章 FAFM：在频域里做特征融合

### 5.1 频域基础（第 7 个学习任务的实验）

任何图像/特征都可以用**傅里叶变换（FFT）**拆成不同频率的成分：

- **低频**：变化缓慢的部分 = 整体形状、体积、大轮廓；
- **高频**：变化剧烈的部分 = 边缘、纹理细节。

我们在实验中把一张食物照片做 FFT 再高低通滤波，直观看到：低通图"糊成一团"只剩体积感，高通图只剩边缘线条。

### 5.2 为什么要在频域融合

RGB 特征带着颜色纹理，深度特征带着几何形状。如果直接在**空间域**拼接/相加，两类信号会互相干扰——就像把两个人的声音录进同一个声道。FAFM 的做法：**把两类特征各自分解到频段，低频对低频、高频对高频地"对齐"后再融合**——形状归形状、纹理归纹理，各取所长。

### 5.3 官方实现用了什么

论文文字写的是"频率对齐融合"，官方代码更具体：

- 用 **pytorch_wavelets 的 DTCWT（双树复小波变换）** 做多尺度频域分解；
- 配合 **FFT** 分支；
- 相关类：`MultiFreqFusion`、`FusionNet_3Branch_UNet_FFT`（在 `model/dual_swin_convnext.py`）。

框架导读阶段不需要读懂小波实现，只需要知道：

```text
输入：[r1,r2,r3,r4]（Swin 四级特征）+ [d1,d2,d3,d4]（ConvNeXt 四级特征）
输出：o1..o4（融合后的四级特征）
```

### 本章小结

低频=形状体积、高频=纹理边界；FAFM 把 RGB 和深度特征分频段对齐融合，避免空间域拼接的模态冲突。

---

## 第 6 章 MPH 与预测头：聚焦食材、输出营养值

### 6.1 问题：一张图里大部分像素不是食物

照片里盘子、桌面、背景都是噪声，不同食材的营养密度也不同。如果对整张图平均池化直接回归，等于把无关信息也算进去了。MPH 做两件事**收窄注意力**：

### 6.2 动态通道选择（ChannelMask）

```python
class ChannelMask(nn.Module):
    def __init__(self, channels):
        super().__init__()
        # 每个通道一个可学习权重，初始为 1
        self.mask = nn.Parameter(torch.ones(1, channels, 1, 1))

    def forward(self, x):
        # sigmoid 压到 0~1，再乘回特征 → 有用的通道保留，没用的压低
        return x * torch.sigmoid(self.mask)
```

解释：特征图有 C 个通道（可以理解为 C 种"视角"），模型学会给每种视角打分，**保留信息量大的通道、压低噪声通道**。这是沿着"通道维度"选。

### 6.3 区域感知注意力（AttentionFusion）

```python
class AttentionFusion(nn.Module):
    def __init__(self, in_channels):
        super().__init__()
        self.attention = nn.Sequential(
            nn.Conv2d(in_channels, in_channels // 4, kernel_size=1),  # 降维
            nn.ReLU(),
            nn.Conv2d(in_channels // 4, in_channels, kernel_size=1),  # 升维
            nn.Sigmoid()   # 输出 0~1 权重图
        )

    def forward(self, x):
        attn = self.attention(x)   # 每个空间位置一个权重
        return x * attn            # 乘回：食物区域权重高，背景压低
```

解释：1×1 卷积不改变空间尺寸，所以输出一张和特征图**同尺寸的权重图**——每个格子（空间位置）一个 0~1 的权重。**含食物的格子权重高、背景格子权重低**。这是沿着"空间维度"选。最后 global average pooling 聚合时，贡献主要来自食物区域。

> 一句话区分：通道选择决定"看哪些特征"，区域注意力决定"看哪里"。

### 6.4 五个预测头

`FeatureFusionNetwork222_Mask` 每个输出一个标量，论文训练了 **5 个**，分别预测热量/质量/脂肪/碳水/蛋白质。代码里每个头 dropout 略有不同（碳水那个头用 0.05）。

### 6.5 损失函数

训练时用了四种损失：

| 损失 | 作用 |
|---|---|
| L1Loss | 营养值回归的主损失（对应 MAE） |
| PercentageLoss | 自定义百分比损失（对应 PMAE 口径） |
| AutomaticWeightedLoss | 多个任务损失自动加权，不用手工调权重 |
| inter_modal_alignment_loss | 让 RGB 与深度特征的表示更一致（跨模态对齐） |

### 本章小结

MPH = 通道选择（选特征）+ 空间注意力（选位置）+ 五个回归头；配合多损失训练。

---

## 第 7 章 训练与评估：代码骨架怎么跑起来

### 7.1 数据预处理（必须和训练时一致）

nutrition8K 分支的预处理（`utils/utils_data222.py`）：

```text
Resize((384, 384)) → ToTensor() → Normalize(mean=[0.485,0.456,0.406],
                                             std=[0.229,0.224,0.225])
```

中间那组 mean/std 是 ImageNet 统计值。**推理（demo）时必须用一模一样的预处理**，否则预测会偏。

### 7.2 评估流程（test.py）

骨架只有五步：

```text
解析参数 → 构建模型（net/net2/adapter/net_cat/5 个预测头）
→ 加载 checkpoint（9 个键）→ 构建测试 DataLoader
→ 循环：前向 → 累加 L1 误差 → 打印 MAE/PMAE
```

其中**整个模型的骨架**在 `forward_once` 一个函数里：

```python
def forward_once(inputs, inputs_rgbd):
    output_rgb = net(inputs)                  # RGB → Swin
    r0, r1, r2, r3, r4 = output_rgb
    inputs_rgbd = adapter(inputs_rgbd)        # 深度 → SSRA 校正
    output_hha = net2(inputs_rgbd)            # 校正深度 → ConvNeXt
    d1, d2, d3, d4 = output_hha
    outputs_feature = net_cat([r1, r2, r3, r4], [d1, d2, d3, d4])  # FAFM
    o1, o2, o3, o4 = outputs_feature
    outputs = [pre_netN(o1, o2, o3, o4).squeeze() for ...]          # 5 个头
    return outputs   # 热量/质量/脂肪/碳水/蛋白质
```

### 7.3 checkpoint 里有什么

加载官方权重时打印出的顶层键：

```text
net、net2、adapter、net_cat、pre_net1~5、optimizer、epoch
```

对应：Swin、ConvNeXt、SSRA、融合网络、五个预测头、优化器状态、训练轮数。

### 7.4 训练流程（train_nutrition.py）

```text
解析参数（--dataset / --b / --epoch / --log / --data_root / --seed / --resume）
→ 构建模型 + 损失 → 构建训练/测试 DataLoader
→ 训练循环：前向 → 多损失加权 → 反向 → 日志 → 定期保存 ckpt
```

论文的"预训练 → 微调"就是**同一个脚本跑两遍**：先 `--dataset 11w`（合成数据）预训练，再 `--dataset nutrition8K`（真实数据）微调。

### 本章小结

训练/评估都是固定骨架：预处理（384 + ImageNet 归一化）→ 双主干 → 融合 → 预测头 → 多损失；ckpt 存 9 类键。

---

## 第 8 章 复现实践：我们踩过的坑（新手必看）

### 8.1 环境

- Python 3.10 + PyTorch 2.11（**cu128**，RTX 50 系显卡必须用 cu128 以上，cu121 不支持 Blackwell）；
- 依赖：transformers、timm、pytorch_wavelets、open3d、gradio 等；
- `pytorch_wavelets` 编译失败时用 `conda install -c conda-forge pytorch_wavelets`；
- `scipy.misc` 报错时 `pip install "scipy<1.14"`。

### 8.2 下载与国内网络

- HuggingFace 用镜像：`set HF_ENDPOINT=https://hf-mirror.com` 后用 `hf download ...`；
- Google Drive 用 `gdown`，不行就浏览器手动下载。

### 8.3 深度图生成

数据包里没有深度图，需要批量生成（`experiments/gen_depth_batch.py`）：

```cmd
python experiments\gen_depth_batch.py --split test
python experiments\gen_depth_batch.py --split train   # 训练冒烟前必须跑
```

脚本做的事：读每个场景的 `camera_4.jpg` → Depth-Anything-V2 推断 → 归一化 → Inferno 伪彩 → 存成 `rgb-d.png`。

### 8.4 四个真实踩坑记录

| 坑 | 现象 | 原因 | 解决 |
|---|---|---|---|
| ① 训练/测试闪退 | 无报错直接退出 | `num_workers=32`，Windows 每个 worker 重新加载 3.24GB checkpoint，内存爆炸 | 改为 `num_workers=0` |
| ② 文件找不到 | 报 `/home/image1325_user/...` 路径 | 官方代码硬编码了作者机器的 Linux 路径（共 3 处：`utils_data222.py`、`run.py` 权重、`train_nutrition.py` 权重） | 改成相对本机的路径 |
| ③ import 失败 | `No module named 'depth_anything_v2'` | PYTHONPATH 不跨窗口；.pth 中文路径用 UTF-8 会被 Python 3.10 按 GBK 读乱 | site-packages 放 GBK 编码的 .pth |
| ④ 训练一启动就崩 | `TypeError: NoneType` | 只给测试集生成了深度图，训练集场景缺 `rgb-d.png` | 给 train 划分也批量生成深度图 |

> 教训：跑通别人的开源项目，一半时间在和环境、路径、编码作斗争——这正是工程能力训练的一部分。

---

## 第 9 章 实验结果：论文数字与我们的复现

### 9.1 论文主表（Table 3，OmniFood8K，PMAE%）

| 方法 | Calories | Mass | Fat | Carb | Protein | Mean |
|---|---|---|---|---|---|---|
| ResNet-50 | 10.2 | 5.1 | 11.0 | 11.1 | 14.8 | 10.4 |
| Swin-Transformer（单主干） | 27.7 | 15.1 | 29.6 | 42.6 | 41.0 | 31.2 |
| ConvNeXt | 10.1 | 5.6 | 10.8 | 9.5 | 13.3 | 9.8 |
| **Ours** | **8.8** | **4.5** | **9.5** | **8.0** | **12.6** | **8.6** |

看点：Swin 单主干反而最差（Mean 31.2），说明"双主干 + 频域融合"这套架构设计是有效的。

### 9.2 消融（Table 5，Nutrition5k，增量式添加模块）

Mean PMAE：Baseline 17.9 → +FAFM 17.0 → +SSRA 16.8 → +MPH 16.5。

**FAFM 的单步收益最大（-0.9）**；SSRA 对部分指标有帮助但对 Mass/Fat 略有波动；MPH 继续小幅改善。

> 注意：网上某些二手解读说"SSRA 贡献最大"，与论文实际消融不符——以原文为准。

### 9.3 合成数据预训练（Table 6）

Mean 8.6% → **7.8%**，Calories 8.8→8.0、Protein 12.6→10.0 收益最明显——这就是 NutritionSynth-115K 的价值。

### 9.4 我们的复现

用官方权重在官方测试集（2368 张）上评估：

| 指标 | 复现 PMAE | 论文（预训练版） |
|---|---|---|
| Calories | 9.98% | 8.0% |
| Mass | 7.50% | 4.5% |
| Fat | 11.18% | 9.0% |
| Carb | 10.33% | 7.4% |
| Protein | 13.23% | 10.0% |

同量级、略高，差异主要来自**深度图生成方式与官方预处理不完全一致**（我们用自己的 Depth-Anything-V2 流程生成 rgb-d.png）。

### 9.5 Demo 实测（场景 80）

| 指标 | 预测 | 真值 |
|---|---|---|
| 热量 | 1421.5 | 1337.3（误差 6.3%）|
| 质量 | 160.4 | 173.5 |
| 脂肪 | 22.4 | 21.5 |
| 碳水 | 16.7 | 18.6 |
| 蛋白质 | 14.0 | 13.3 |

单张图预测误差在合理范围，demo 正常工作。

---

## 第 10 章 总结与下一步

### 10.1 这一路学到的知识

1. **任务理解**：营养估计是回归任务，用 MAE/PMAE 评价；
2. **数据科学**：真实数据（称重标注）与合成数据（前景分割重组）各自的生态位；
3. **模型设计**：预训练深度估计 + 适配器校正（SSRA）、频域特征融合（FAFM）、掩码预测头（MPH）；
4. **工程能力**：环境搭建、GPU 兼容、国内镜像、路径/编码/多进程踩坑、复现与对照实验。

### 10.2 可做的下一步

1. **验证预训练收益**：用 NutritionSynth-115K 预训练再微调，对比 Table 6 的 8.6→7.8；
2. **对齐深度图预处理**：试不同配色/输入尺寸，看能否从 9.98% 逼近论文 8.0%；
3. **扩展 demo**：多视角输入、食材识别、批量上传。

---

## 附录 A 常用命令速查

```cmd
:: 环境
conda activate omnifood8k

:: 评估（工作目录 vendor\OmniFood8K-food）
python test.py --dataset nutrition8K --ckpt ../../vendor/weights/omnifood8k/ckpt_best.pth --data_root ../../data/omnifood8k/0-OminiFood8k --log ./test_logs

:: 训练冒烟（项目根目录）
python vendor\OmniFood8K-food\train_nutrition.py --dataset nutrition8K --b 2 --epoch 1 --log experiments\outputs\logs_smoke --data_root data\omnifood8k\0-OminiFood8k

:: 批量生成深度图（项目根目录）
python experiments\gen_depth_batch.py --split test
python experiments\gen_depth_batch.py --split train

:: 单张深度图（项目根目录）
python vendor\OmniFood8K-food\run.py --img-path data\omnifood8k\0-OminiFood8k\8036\80\camera_4.jpg --outdir experiments\outputs\depth --encoder vitl --pred-only

:: 启动 demo
python demo\app.py --ckpt vendor\weights\omnifood8k\ckpt_best.pth
```

## 附录 B 术语表

| 术语 | 含义 |
|---|---|
| 回归 (Regression) | 预测连续数值的任务 |
| 特征 (Feature) | 网络提取的图像表示，可理解为"从多个视角理解图像"的矩阵 |
| FFT / 频域 | 把信号按频率分解；低频=整体、高频=细节 |
| DTCWT | 双树复小波变换，一种更稳定的多尺度频域分解工具 |
| 注意力 (Attention) | 给不同位置/通道分配权重的机制 |
| Checkpoint | 训练过程中保存的模型权重文件（.pth） |
| MAE | 平均绝对误差 |
| PMAE | 百分比平均绝对误差 = MAE / 真值总和 × 100% |
| 预训练 → 微调 | 先在大数据上学通用知识，再在小数据上适配具体任务 |
| 端到端 | 从原始输入到最终输出整条链路一起训练 |
| RGB 图 | 普通彩色照片（红绿蓝三通道） |
| 深度图 | 记录场景远近信息的图，通常用伪彩色显示 |

---

*讲义完。祝组会汇报顺利！*
