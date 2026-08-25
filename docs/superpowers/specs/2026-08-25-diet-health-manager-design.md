# 饮食健康管理系统（Diet & Health Manager）设计文档

日期：2026-08-25
状态：已与用户确认（架构方案 A：轻量单用户 Gradio 网页版）
前置项目：OmniFood8K 单图营养估计复现（`demo/app.py`、`vendor/OmniFood8K-food`）

---

## 1. 背景与目标

底层是一个已跑通的**单图食物营养估计模型**：输入一张 RGB 食物照片，回归输出
热量(kcal)/质量(g)/脂肪(g)/碳水(g)/蛋白质(g)。本系统在此基础上做一个**轻量、本地、
单用户**的“饮食健康管理”网页应用，把“拍一餐 → 看几个数字”升级成
“记录 → 汇总 → 对照目标 → 看趋势 → 给建议”的完整闭环。

### 目标

- 能对一张食物照片估算营养，并**一键记入三餐/加餐**；
- 按天自动汇总摄入量，对照**每日目标**显示**达标度/剩余额度**；
- 可视化**历史趋势**（热量曲线、宏量营养素占比）；
- 内置**常见食物库**，不拍照也能快速记账；
- 基于当日摄入给出**简单、可解释的健康提示/预警**。

### 非目标（v1 明确不做）

- 不做多用户、登录、云端存储（后续可升级）。
- 不做真实的医学营养处方/疾病管理；建议仅为一般性提示。
- 不重新训练/微调营养模型；沿用现有官方权重与预处理。

---

## 2. 用户与使用场景

- **用户**：单个本地用户（项目作者，本科小白），在自己电脑上运行。
- **典型场景**：
  1. 拍了晚餐 → 上传照片 → 模型估算 → 选“晚餐”记入 → 当天仪表盘更新。
  2. 早餐没拍照 → 从食物库搜“鸡蛋” → 选份数 → 记入。
  3. 晚上看仪表盘：今天热量 vs 目标、剩余多少、三大营养素占比是否合理。
  4. 回看一周热量曲线，判断整体是否偏多/偏少。

---

## 3. 架构与技术选型

**分层原则**：逻辑与界面分离。每个模块单一职责、可独立测试；上层界面可替换。

```
diet_manager/                      # 新顶层包（独立于 demo/）
├─ db.py         存储层  SQLite schema + Repository（打卡/目标/食物库/设置）
├─ estimator.py  估算层  复用 demo 模型 + 深度生成 + EXIF 旋转修正
├─ analysis.py   分析层  按天汇总、宏量占比、历史查询
├─ advice.py     建议层  规则驱动健康提示/预警
├─ food_db.py    食物库  预设常见食物 + 增改
├─ ui.py         界面层  Gradio Blocks + 多页签
└─ tests/        单测    test_db / test_analysis / test_advice / test_estimator
```

- **界面**：Gradio `Blocks` + `Tabs`（Python 单进程，本地 `lo.launch()`）。复用现有 conda 环境。
- **存储**：SQLite（Python 内置 `sqlite3`，单文件本地库）。
- **图表**：像素/统计用 `matplotlib`（嵌入 Gradio 的 `gr.Plot`）；数据整理用 `pandas`。
- **推理**：直接复用 `demo/app.py` 的 `build_models`(ckpt) / `predict_file`(rgb, depth) / `make_depth`。
- **进度**：采用“逻辑先行”的内部顺序——先把 `db/analysis/advice/estimator` 写清并单测，
  再套 `ui`。这是方案 A 的内部组织方式，兼顾快与稳。

---

## 4. 数据模型（SQLite 表）

数据库文件：`data/diet_manager.db`（默认，可由 `--db` 指定；`data/` 已被 gitignore，
运行时生成，不提交）。

| 表 | 字段（简化） | 作用 |
|---|---|---|
| `food_db` | `id` PK, `name`, `calories`, `protein`, `fat`, `carb`, `mass`, `per`(单位, 默认/份) | 常见食物营养（每份）；`per` 如“个/碗/100g” |
| `meal_entries` | `id` PK, `ts`(ISO), `date`(YYYY-MM-DD), `meal_type`, `source`(photo/manual), `food_name`, `calories`, `protein`, `fat`, `carb`, `mass`, `note` | 每一条打卡 |
| `daily_goals` | `date` PK, `target_calories`, `target_protein`, `target_fat`, `target_carb` | 每日目标；缺省时回退到 `settings` 默认值 |
| `settings` | `key` PK, `value` | 全局默认目标、宏量供能比阈值等 |

- `meal_type` ∈ {早餐, 午餐, 晚餐, 加餐}。
- `date` 由 `ts` 派生，便于按日聚合；存一张冗余 `date` 便于查询。
- 目标允许按天覆盖：若 `daily_goals` 无该日记录，则取 `settings` 中的默认目标。

### 存储接口（`db.py`）

```python
class Store:
    def __init__(self, db_path): ...
    # 食物库
    def add_food(self, name, cal, pro, fat, carb, mass, per="份") -> int
    def list_foods(self, query="") -> list[dict]
    def update_food(self, fid, **fields) -> None
    # 打卡
    def add_meal(self, date, meal_type, source, food_name, cal, pro, fat, carb, mass, note="") -> int
    def delete_meal(self, meal_id) -> None
    def meals_on(self, date) -> list[dict]
    def meals_between(self, date_from, date_to) -> list[dict]
    # 目标
    def set_goal(self, date, cal, pro, fat, carb) -> None
    def get_goal(self, date) -> dict | None
    # 设置
    def set_setting(self, key, value) -> None
    def get_setting(self, key, default=None)
```

> 设计要点：`db.py` 只关心“读写”，不做营养计算；所有聚合/占比放在 `analysis.py`。

---

## 5. 估算层（`estimator.py`）

复用现有模型，带两个增强点，并保持接口稳定：

```python
def build_models(ckpt_path, device) -> dict          # 转调 demo.app.build_models
def make_depth(rgb_path, out_path, depth_ckpt, device) -> str  # 转调 demo.app.make_depth
def estimate_from_image(rgb_path, models, device) -> dict
#   内部: exif 修正 → make_depth → predict_file → 返回 {calories,mass,fat,carb,protein}
```

**增强点**：
1. **EXIF 旋转修正**：上传的手机照片常带方向信息，直接读会转错。先 `ImageOps.exif_transpose` 归一化方向再推理（对应 HANDOFF 已知问题）。
2. **输入统一**：图片统一转 RGB、按模型预处理（Resize 384 + ImageNet 归一化），与训练一致。

**边界（诚实标注，不掩饰）**：
- **domain shift**：模型在数据集图上表现好，用户随手拍的照片误差可能偏大；v1 记录该限制，不做额外校准。
- 上传图需存在对应深度生成能力；若深度权重缺失，估算失败并提示。

---

## 6. 分析层（`analysis.py`）

纯函数，输入为 `meal_entries` 列表 + （可选）目标，输出汇总结构：

```python
def daily_summary(meals: list[dict], goal: dict | None) -> dict
#   返回: {calories, protein, fat, carb, mass,           # 当日总量
#          by_meal: {早餐:{...}, 午餐:{...}, ...},        # 按餐次拆分
#          macro_pct: {protein_pct, fat_pct, carb_pct},   # 供能占比(%)
#          goal: {...}|None, remaining_calories,          # 与目标对比
#          calories_within_goal: bool, ...}
def history(store, date_from, date_to) -> dict
#   返回: 逐日 {date: summary} + 每日热量列表/宏量占比列表，供图表
```

**宏量供能比**（供能系数）：蛋白 4 kcal/g、碳水 4 kcal/g、脂肪 9 kcal/g。
`macro_pct` = 某种营养素贡献热量 / 总供能热量 × 100。

**空/边界处理**：当天无记录 → 总量为 0，`by_meal` 全 0，不报错；目标为空 → 只给总量不给达标度。

---

## 7. 建议层（`advice.py`）

规则驱动（v1 用简单、可解释的规则，后续可替换为更专业模型）。输入 `daily_summary`，输出 `list[str]`/`list[dict]`（含级别 info/warning）。

默认规则（阈值存放于 `settings`，可配置）：

| 条件 | 提示 |
|---|---|
| 热量在目标 ±10% | “今日摄入达标” |
| 热量 > 目标×1.10 | “热量超标，注意控制” |
| 热量 < 目标×0.90 | “今日摄入偏低，注意营养充足” |
| 蛋白供能比 < 10% | “蛋白质占比偏低” |
| 脂肪供能比 > 30% | “脂肪占比偏高” |
| 碳水供能比 > 60% | “碳水化合物占比偏高” |
| 某单餐热量 ≥ 当日目标×0.5 | “单餐偏大，建议三餐均衡分配” |
| 当天有记录但未设目标 | “请先设置每日目标以查看达标度” |

> 阈值仅供一般性参考，不构成医学建议。系统在界面标注“仅供参考”。

---

## 8. 界面设计（`ui.py`，Gradio Blocks + Tabs）

页签与交互：

1. **营养估算**：上传图 → 估算 → 显示 5 个营养值 → 选餐次 → “记入今日”。
2. **打卡**：食物库搜索 + 份数 + 餐次 → 添加；下方列出今日记录，可删除。
3. **仪表盘**：今日总量 vs 目标、剩余额度、宏量占比条、达标状态（卡片/进度条）。
4. **历史**：选择日期范围 → 热量折线、宏量占比饼图、每日明细表。
5. **食物库**：增/改/删常见食物。
6. **目标**：设置每日目标；可选基础代谢/活动量估算建议值（BMR：Mifflin-St Jeor + 活动系数）。
7. **建议**：当日健康提示/预警列表。

---

## 9. 测试策略（TDD 精神）

- `db.py`：建表、`food_db`/`meal_entries` CRUD、按天/餐次聚合、目标/设置读写。用内存 SQLite（`:memory:` 或临时文件）。
- `analysis.py`：每日汇总（含 0 记录、无目标）、宏量供能比、历史查询边界。
- `advice.py`：各规则命中/未命中阈值测试（达标/超标/不足/营养失衡/单餐偏大）。
- `estimator.py`：复用 `demo/test_app.py` 的思路做一次冒烟（模型可预测，返回 5 个有限值）；EXIF 用带方向的测试图片验证 `exif_transpose` 生效。
- 界面冒烟：`ui` 可构建、Tabs 存在（低成本；不强制端到端）。

---

## 10. 运行与部署

- 环境：复用现有 `omnifood8k` conda 环境（torch/transformers/timm/pytorch_wavelets/open3d/gradio 已有；新增 `pandas`、`matplotlib`，`sqlite3` 为内置）。
- 权重路径默认复用：`vendor/weights/omnifood8k/ckpt_best.pth`、`vendor/weights/depth_anything/depth_anything_v2_vitl.pth`。
- 启动：`python -m diet_manager.ui --ckpt vendor/weights/omnifood8k/ckpt_best.pth`，`--device cuda:0`（无 GPU 则 CPU，较慢）。
- 数据：`data/diet_manager.db`（gitignore，不提交）；食物库可提供 `seed` 脚本预置常见食物。

---

## 11. 风险与边界（诚实标注）

| 项 | 说明 |
|---|---|
| 自定义照片 domain shift | 模型在数据集图好、随手拍可能误差大；v1 记录限制，不校准 |
| 深度图依赖 | 上传图需能生成深度图；深度权重缺失则失败 |
| 健康建议非医学 | 仅为一般提示，界面注明“仅供参考” |
| GPU 占用 | 模型 ~3GB 权重 + 深度模型，单机推理可跑；CPU 慢 |
| 单人本地 | 数据无加密/备份，仅限本人机器使用 |

---

## 12. 验收标准

1. 启动应用后能打开 7 个页签。
2. 上传一张食物图，能显示 5 个营养值，并成功记入指定餐次。
3. 从食物库手动添加一条记录后，当日仪表盘总量与餐次拆分正确。
4. 设置每日目标后，仪表盘显示达标度/剩余额度；建议页生成对应提示。
5. 历史页能按日期范围展示热量与宏量占比图表。
6. `pytest diet_manager/tests` 全绿。

---

## 13. 后续规划（不在本设计范围）

- 多用户 / 登录 / 云端存储。
- 更专业的营养建议（与膳食指南/疾病管理结合）。
- 多视角输入、食材识别、批量上传。
- 可穿戴/运动数据整合；饮食-体重联动分析。
