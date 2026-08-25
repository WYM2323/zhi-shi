# 饮食健康管理系统 v2 设计文档（Web 版）

日期：2026-08-26
状态：已实现并运行（取代 v1 的 Gradio 多页签版，v1 见 `2026-08-25-diet-health-manager-design.md`）
运行入口：`python webapp/server.py`（默认 `http://127.0.0.1:8000`）

---

## 1. 演进说明

- **v1（Gradio 多页签）**：估算/打卡/仪表盘/历史/食物库/目标/建议 七页签。
- **v2（本设计）**：按用户反馈“太多、看不懂、Gradio 简陋”重做为**两模式对比 + 精美单页网页**：
  1. 只保留核心：单餐 / 三餐两种模式，与“标准目标”逐项对比，指出**偏高的指标**并给建议。
  2. 去掉冗余页签；**食物库功能移除**（`diet_manager/food_db.py` 模块保留，后续需要再启用）。
  3. 界面用 **FastAPI + 自写 HTML/CSS/JS**（无外部 CDN、离线可用），替代简陋的 Gradio。

## 2. 核心需求（用户原话要点）

1. 可切换模式：单餐（早餐/午餐/晚餐/加餐）或三餐。
2. 单餐：当前食物预测值 vs 预置标准，指出哪个数据大并给具体建议。
3. 三餐：三餐总和 vs 预置目标，同第 2 条。
4. 目标：预置标准（增肌/减脂/均衡）与自定义目标。
5. 记录功能可用（v1 曾有 bug：SQLite 连接跨线程 → 已修复，见 §7）。

## 3. 架构

```
webapp/
├─ server.py          # FastAPI：静态页 + API（复用 diet_manager 逻辑）
└─ static/
   ├─ index.html      # 精美单页（样式内嵌，无外部依赖）
   └─ app.js          # 前端交互（fetch API、状态、渲染）

diet_manager/         # 逻辑层（从 v1 保留）
├─ db.py              # Store（线程安全：check_same_thread=False + RLock）
├─ goals.py           # 目标预设（增肌/减脂/均衡/自定义）+ 三餐拆分比例
├─ advice.py          # 逐项对比（偏高↑/偏低↓/达标✓ + 建议）
├─ estimator.py       # 复用营养模型 + EXIF 修正（懒加载）
├─ analysis.py        # 汇总（保留，供后续扩展）
├─ food_db.py         # 食物库（本版未启用，保留）
└─ tests/             # 单测 + API 测试（TestClient）
```

## 4. API

| 端点 | 方法 | 说明 |
|---|---|---|
| `/` | GET | 返回前端页面 |
| `/api/presets` | GET | 预置目标列表（增肌/减脂/均衡 + 每日目标 + 三餐拆分比例） |
| `/api/estimate` | POST(multipart) | 上传图片 → 估算 热量/蛋白/脂肪/碳水/质量（懒加载模型，加锁串行） |
| `/api/report` | POST(json) | 单餐：用传入 actual 对比单餐标准；三餐：读取今日早/午/晚相加对比每日目标 → 返回逐项 {name,target,actual,status,advice} + 总体结论 + 备注 |
| `/api/record` | POST(json) | 把当前估算记录到今日某餐 |
| `/api/today` | GET | 今日已记录餐次与各餐汇总 |

## 5. 目标与标准

- 预置（`goals.PRESETS`）：
  - **均衡**：2000 kcal / 蛋白 70 / 脂肪 60 / 碳水 250
  - **增肌**：2600 kcal / 蛋白 130 / 脂肪 70 / 碳水 340
  - **减脂**：1500 kcal / 蛋白 90 / 脂肪 45 / 碳水 160
- 三餐拆分比例（每餐独立，无需合计为 1）：早餐 0.30 / 午餐 0.40 / 晚餐 0.30 / 加餐 0.15。
- **单餐标准 = 每日目标 × 对应比例**；**三餐标准 = 每日目标**。
- 自定义目标：填入每日热量/蛋白/脂肪/碳水，单餐按默认比例拆分。

## 6. 对比逻辑（advice.compare_metrics）

- 每项（热量/蛋白质/脂肪/碳水）判状态：
  - `实际 > 标准 × 1.10` → **偏高 ↑**（标红，重点提示）
  - `实际 < 标准 × 0.90` → **偏低 ↓**
  - 其余 → **达标 ✓**
- 每项给一句具体建议（如“脂肪偏高：减少油炸、肥肉、坚果过量”）。
- 总体结论：存在偏高 → 提示调整；全达标 → 表扬；否则提示均衡。
- 前端以“供能比圆环”（蛋白/脂肪/碳水 = 4/9/4 kcal/g）可视化。

## 7. 关键修复（v1 → v2）

- **记录功能 bug**：`Store` 的 SQLite 连接在主线程创建，而 Gradio/FastAPI 在**工作线程**调用 handler，
  报 `SQLite objects created in a thread can only be used in that same thread`。
  修复：`sqlite3.connect(..., check_same_thread=False)` + `RLock` 串行化读写；
  已在 `test_db.py::test_store_thread_safe` 与真实 HTTP 调用（gradio_client）双重验证。
- EXIF 旋转修正（`estimator`，手机照片方向归一化）。

## 8. 前端（精美单页，离线可用）

- 纯 HTML/CSS/JS（无 CDN），**白色扁平化几何风格**：白底、无渐变/硬阴影、1.5px 实线边框、
  小圆角（10px）、几何装饰（圆/方块/斜方），黑/绿/蓝/红高对比配色。
- 三步卡片流：① 选模式与目标（分段控件 + 预置 chips + 自定义输入）→ ② 上传照片
  （拖拽 + 预览，**手动点「开始计算」**执行估算）→ ③ 生成报告（指标表、状态标签、
  供能比圆环、建议、记录按钮）。
- **新手引导**：首次打开弹出“三步上手”遮罩（localStorage 记录已读），右上角“📖 如何使用”可随时重看。
- toast 提示；三餐模式展示今日已记录餐次汇总；app.js 带 `?v=` 版本参数防浏览器缓存旧脚本。

## 9. 测试与运行

- `pytest diet_manager`：全覆盖（存储/线程安全/目标/对比/三餐流程/API）。
- 启动：`python webapp/server.py --device cuda:0`（默认 `http://127.0.0.1:8000`）。
- 依赖：fastapi、uvicorn（Gradio 依赖自带）；前端零依赖、离线可用。

## 10. 已知限制与遗留

- **domain shift**：模型在数据集图表现好，用户随手拍的照片误差可能偏大（记录限制，不校准）。
- 旧 Gradio `diet_manager/ui.py`、`tests/test_ui.py` 及临时调试脚本已不再被引用，**待用户授权后删除**。
- food_db 模块保留待启用；后续可按需加回食物库/历史图表/多用户等。
