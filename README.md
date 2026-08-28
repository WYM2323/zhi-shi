# 智食 · 饮食健康管理（基于 OmniFood8K）

> 单图食物营养估算 + 每日饮食管理。底层复现自 CVPR 2026 Highlight 论文
> 《OmniFood8K: Single-Image Nutrition Estimation via Hierarchical Frequency-Aligned Fusion》。

## 功能

- 📷 **拍照估算**：上传一张食物照片 → 估算 热量/蛋白质/脂肪/碳水/质量
  （复用 OmniFood8K 官方权重 + Depth-Anything-V2 深度估计；自动处理 EXIF 旋转）。
- 🥣 **单餐 / 三餐模式**：单餐与该餐标准对比；三餐汇总今日早中晚与每日目标对比。
- 🎯 **目标预设**：增肌 / 减脂 / 均衡 / 自定义；单餐标准 = 每日目标 × 餐次比例。
- 📊 **逐项对比 + 建议**：每项指标 达标 ✓ / 偏高 ↑ / 偏低 ↓，附具体建议；供能比圆环展示。
- 🔍 **食物库候选匹配**：域外照片（如单根香蕉）给出 1~3 个候选食材，点选即按食物库数据计。
- 📅 **日期系统**：每日记录分开存储，可切换任意日期查看历史；支持保存每日快照。
- 🌙 **界面**：液态玻璃 + 动态线条背景 + 夜间模式（护眼霓虹）+ 新手引导。
- ⚡ **一键启动**：`启动应用.bat`（自动探测环境、校验权重、自动开浏览器）。

## 目录结构

```
饮食健康管理系统\    应用（webapp 后端+前端、diet_manager 核心逻辑、demo 模型封装）
vendor\              模型代码与权重（本地，不入库，见下方说明）
notes/ reports/ docs/  学习笔记、复现报告、设计/交接文档
CHANGELOG.md         版本变更日志
```

## 运行要求

- Windows 10/11；**NVIDIA 显卡（CUDA 12.8）**（无 GPU 会非常慢）；
- Python 3.10 + 依赖：`pip install -r 饮食健康管理系统/webapp/requirements.txt`
  （torch 需 cu128 版：`pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`）。

## 运行方式

```cmd
# 方式一：双击
饮食健康管理系统\启动应用.bat

# 方式二：命令行
python 饮食健康管理系统\webapp\launcher.py
```

首次使用自动打开 `http://127.0.0.1:8000`。

## ⚠️ 权重与数据（不在本仓库）

模型权重（约 4.6GB）与数据集不在仓库中，请从官方渠道获取后放入：

```
vendor/weights/omnifood8k/ckpt_best.pth
vendor/weights/depth_anything/depth_anything_v2_vitl.pth
```

- 论文/项目主页：https://yudongjian.github.io/OmniFood8K-food/
- 官方权重：https://huggingface.co/dongjianjjjj/OmniFood8k
- 深度模型：Depth-Anything-V2（HuggingFace `depth-anything/Depth-Anything-V2-Large`）

> 数据与权重的版权归原作者；本仓库仅含复现代码与学习记录。

## 更多文档

- 项目交接与常见坑：`docs/HANDOFF.md`
- 版本变更：`CHANGELOG.md`
- 学习讲义：`reports/OmniFood8K学习讲义.md`
- 设计文档：`docs/superpowers/specs/`
- **手机版使用与 APK 打包**：`docs/mobile-guide.md`（Fusion App 封装、局域网模式）
- **HBuilderX 打包 APK（推荐）**：`docs/hbuilderx-guide.md` + 模板 `mobile-app/zhi-shi-hbuilder/`

## 说明

健康建议仅供参考，不作为医学依据。上传自定义照片时模型可能存在域外误差（已知限制）。
