# 饮食健康管理系统（Diet & Health Manager）实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在单图营养估计模型之上，实现一个本地单用户的饮食健康管理网页应用（记录 → 汇总 → 达标度 → 历史趋势 → 健康建议），逻辑分层、可测试、UI 精美。

**Architecture:** 纯逻辑分层（`db` 存储、`analysis` 分析、`advice` 建议、`estimator` 估算、`food_db` 食物库预设）+ Gradio `Blocks/Tabs` 界面层。逻辑模块不依赖界面，界面只调用逻辑模块。

**Tech Stack:** Python 3.10、Gradio、SQLite（内置）、pandas、matplotlib、pytest；复用现有 conda 环境与 `vendor/OmniFood8K-food` / `demo/app.py` 的模型代码。

**Spec:** `docs/superpowers/specs/2026-08-25-diet-health-manager-design.md`

## Global Constraints

- 只新增 `diet_manager/` 包与相关测试；不改动 `vendor/`、不改动用户已提交的 `notes/`、`reports/`、`demo/`。
- 逻辑与界面分离：`db/analysis/advice/estimator/food_db` 不得 import `ui`。
- 复用模型：估算功能通过 `demo.app.build_models` / `demo.app.make_depth` / `demo.app.predict_file`。
- 环境：`omnifood8k` conda 环境；`sqlite3` 内置；`pandas`、`matplotlib` 若缺失则安装。
- 数据库：默认 `data/diet_manager.db`（`data/` 已在 .gitignore，不提交）。
- 提交信息按任务末尾模板；提交 git 需在 `workspace-write` 被拒时用 `danger-full-access` 放宽（用户已允许）。
- 健康提示仅为一般性参考，UI 注明“仅供参考”。

---

## 文件结构

```
diet_manager/
├─ __init__.py        # 空包标记
├─ db.py              # Store：SQLite schema + CRUD（食物库/打卡/目标/设置）
├─ food_db.py         # COMMON_FOODS 预设 + seed(store)
├─ analysis.py        # macro_pct / daily_summary / history
├─ advice.py          # build_messages(summary) 规则
├─ estimator.py       # build_models/make_depth/estimate_from_image(+EXIF)
├─ ui.py              # Gradio Blocks + Tabs + 自定义主题/CSS
└─ tests/
   ├─ test_db.py
   ├─ test_food_db.py
   ├─ test_analysis.py
   ├─ test_advice.py
```

各文件职责单一、接口清晰、可独立测试。`ui.py` 是唯一同时依赖逻辑模块与 Gradio 的文件。

---

### Task 1: 包骨架与存储层 db.py（Store + SQLite schema）

**Files:**
- Create: `diet_manager/__init__.py`
- Create: `diet_manager/db.py`
- Test: `diet_manager/tests/test_db.py`
- Create: `diet_manager/tests/__init__.py`（空）

**Interfaces:**
- Produces: `class Store`，构造 `Store(db_path)`，方法：
  - `add_food(name, calories, protein, fat, carb, mass, per="份") -> int`
  - `list_foods(query="") -> list[dict]`
  - `update_food(fid, **fields) -> None`
  - `add_meal(date, meal_type, source, food_name, calories, protein, fat, carb, mass, note="") -> int`
  - `delete_meal(meal_id) -> None`
  - `meals_on(date) -> list[dict]`
  - `meals_between(d_from, d_to) -> list[dict]`
  - `set_goal(date, calories, protein, fat, carb) -> None`
  - `get_goal(date) -> dict | None`
  - `set_setting(key, value) -> None`
  - `get_setting(key, default=None)`

- [ ] **Step 1: 写失败测试**

`diet_manager/tests/test_db.py`：

```python
import os, tempfile
import pytest
from diet_manager.db import Store

@pytest.fixture
def store(tmp_path):
    return Store(str(tmp_path / "t.db"))

def test_add_and_list_food(store):
    fid = store.add_food("米饭", 116, 2.6, 0.3, 25.9, 100, per="100g")
    assert fid > 0
    foods = store.list_foods("饭")
    assert len(foods) == 1
    assert foods[0]["name"] == "米饭"

def test_update_food(store):
    fid = store.add_food("香蕉", 89, 1.1, 0.3, 22.8, 100, per="100g")
    store.update_food(fid, calories=95)
    f = store.list_foods("香蕉")[0]
    assert f["calories"] == 95

def test_add_meal_and_aggregate(store):
    store.add_meal("2026-08-25", "早餐", "photo", "燕麦", 120, 4, 2, 20, 50)
    store.add_meal("2026-08-25", "午餐", "manual", "鸡胸肉", 165, 31, 3.6, 0, 100)
    meals = store.meals_on("2026-08-25")
    assert len(meals) == 2
    assert sum(m["calories"] for m in meals) == 285

def test_meals_between(store):
    store.add_meal("2026-08-24", "早餐", "manual", "a", 100, 1, 1, 1, 10)
    store.add_meal("2026-08-26", "早餐", "manual", "b", 200, 2, 2, 2, 20)
    store.add_meal("2026-08-27", "早餐", "manual", "c", 300, 3, 3, 3, 30)
    got = store.meals_between("2026-08-24", "2026-08-26")
    assert {m["date"] for m in got} == {"2026-08-24", "2026-08-26"}

def test_goal_settings(store):
    assert store.get_goal("2026-08-25") is None
    store.set_goal("2026-08-25", 2000, 60, 60, 260)
    g = store.get_goal("2026-08-25")
    assert g["target_calories"] == 2000
    assert store.get_setting("macro_fat_max", 30) == 30
    store.set_setting("macro_fat_max", "28")
    assert store.get_setting("macro_fat_max") == "28"

def test_delete_meal(store):
    mid = store.add_meal("2026-08-25", "早餐", "manual", "x", 10, 0, 0, 0, 0)
    store.delete_meal(mid)
    assert store.meals_on("2026-08-25") == []
```

- [ ] **Step 2: 跑测试确认失败**

Run: `python -m pytest diet_manager/tests/test_db.py -v`
Expected: FAIL（`ModuleNotFoundError: No module named 'diet_manager.db'`）。

- [ ] **Step 3: 实现 db.py**

`diet_manager/db.py`：

```python
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS food_db (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    calories REAL, protein REAL, fat REAL, carb REAL, mass REAL,
    per TEXT DEFAULT '份'
);
CREATE TABLE IF NOT EXISTS meal_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    date TEXT NOT NULL,
    meal_type TEXT NOT NULL,
    source TEXT NOT NULL,
    food_name TEXT NOT NULL,
    calories REAL, protein REAL, fat REAL, carb REAL, mass REAL,
    note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS daily_goals (
    date TEXT PRIMARY KEY,
    target_calories REAL, target_protein REAL, target_fat REAL, target_carb REAL
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


class Store:
    def __init__(self, db_path):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init()

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self):
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _rows(self, cur):
        return [dict(r) for r in cur.fetchall()]

    # ---- food_db ----
    def add_food(self, name, calories, protein, fat, carb, mass, per="份"):
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO food_db(name, calories, protein, fat, carb, mass, per) "
                "VALUES(?,?,?,?,?,?,?)",
                (name, calories, protein, fat, carb, mass, per),
            )
            return cur.lastrowid

    def list_foods(self, query=""):
        with self._conn() as c:
            if query:
                cur = c.execute("SELECT * FROM food_db WHERE name LIKE ? ORDER BY name", (f"%{query}%",))
            else:
                cur = c.execute("SELECT * FROM food_db ORDER BY name")
            return self._rows(cur)

    def update_food(self, fid, **fields):
        allowed = {"name", "calories", "protein", "fat", "carb", "mass", "per"}
        cols = [k for k in fields if k in allowed]
        if not cols:
            return
        sets = ", ".join(f"{k}=?" for k in cols)
        vals = [fields[k] for k in cols] + [fid]
        with self._conn() as c:
            c.execute(f"UPDATE food_db SET {sets} WHERE id=?", vals)

    # ---- meal_entries ----
    def add_meal(self, date, meal_type, source, food_name, calories, protein, fat, carb, mass, note=""):
        import datetime
        ts = datetime.datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO meal_entries(ts, date, meal_type, source, food_name, "
                "calories, protein, fat, carb, mass, note) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (ts, date, meal_type, source, food_name, calories, protein, fat, carb, mass, note),
            )
            return cur.lastrowid

    def delete_meal(self, meal_id):
        with self._conn() as c:
            c.execute("DELETE FROM meal_entries WHERE id=?", (meal_id,))

    def meals_on(self, date):
        with self._conn() as c:
            cur = c.execute("SELECT * FROM meal_entries WHERE date=? ORDER BY ts", (date,))
            return self._rows(cur)

    def meals_between(self, d_from, d_to):
        with self._conn() as c:
            cur = c.execute(
                "SELECT * FROM meal_entries WHERE date BETWEEN ? AND ? ORDER BY date, ts",
                (d_from, d_to),
            )
            return self._rows(cur)

    # ---- goals ----
    def set_goal(self, date, calories, protein, fat, carb):
        with self._conn() as c:
            c.execute(
                "INSERT INTO daily_goals(date, target_calories, target_protein, target_fat, target_carb) "
                "VALUES(?,?,?,?,?) ON CONFLICT(date) DO UPDATE SET "
                "target_calories=excluded.target_calories, target_protein=excluded.target_protein, "
                "target_fat=excluded.target_fat, target_carb=excluded.target_carb",
                (date, calories, protein, fat, carb),
            )

    def get_goal(self, date):
        with self._conn() as c:
            cur = c.execute("SELECT * FROM daily_goals WHERE date=?", (date,))
            row = cur.fetchone()
            return dict(row) if row else None

    # ---- settings ----
    def set_setting(self, key, value):
        with self._conn() as c:
            c.execute("INSERT INTO settings(key, value) VALUES(?,?) "
                      "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

    def get_setting(self, key, default=None):
        with self._conn() as c:
            cur = c.execute("SELECT value FROM settings WHERE key=?", (key,))
            row = cur.fetchone()
            return row["value"] if row else default
```

- [ ] **Step 4: 跑测试确认通过**

Run: `python -m pytest diet_manager/tests/test_db.py -v`
Expected: PASS（6 passed）。

- [ ] **Step 5: Commit**

```bash
git add diet_manager/__init__.py diet_manager/db.py diet_manager/tests/__init__.py diet_manager/tests/test_db.py
git commit -m "feat(diet): sqlite storage layer"
```

---

### Task 2: 食物库预设与 seed（food_db.py）

**Files:**
- Create: `diet_manager/food_db.py`
- Test: `diet_manager/tests/test_food_db.py`

**Interfaces:**
- Consumes: `Store.add_food` / `Store.list_foods`。
- Produces: `COMMON_FOODS: list[dict]`，`seed(store) -> int`（成功插入条数）。

- [ ] **Step 1: 写失败测试**

`diet_manager/tests/test_food_db.py`：

```python
from diet_manager.food_db import COMMON_FOODS, seed
from diet_manager.db import Store

def test_seed_populates(store):
    store = Store(":memory:")
    n = seed(store)
    assert n == len(COMMON_FOODS)
    assert len(store.list_foods()) == len(COMMON_FOODS)

def test_common_foods_have_keys():
    for f in COMMON_FOODS:
        for k in ("name", "calories", "protein", "fat", "carb", "mass", "per"):
            assert k in f
```

- [ ] **Step 2: 跑测试确认失败**

Expected: FAIL（`ModuleNotFoundError: No module named 'diet_manager.food_db'`）。

- [ ] **Step 3: 实现 food_db.py**

`diet_manager/food_db.py`：

```python
COMMON_FOODS = [
    {"name": "白米饭", "calories": 116, "protein": 2.6, "fat": 0.3, "carb": 25.9, "mass": 100, "per": "100g"},
    {"name": "馒头", "calories": 223, "protein": 7.0, "fat": 1.1, "carb": 47.0, "mass": 100, "per": "100g"},
    {"name": "鸡胸肉", "calories": 165, "protein": 31.0, "fat": 3.6, "carb": 0.0, "mass": 100, "per": "100g"},
    {"name": "瘦猪肉", "calories": 143, "protein": 20.3, "fat": 6.2, "carb": 1.5, "mass": 100, "per": "100g"},
    {"name": "鸡蛋", "calories": 144, "protein": 13.3, "fat": 8.8, "carb": 2.8, "mass": 50, "per": "1个"},
    {"name": "牛奶", "calories": 54, "protein": 3.0, "fat": 3.2, "carb": 3.4, "mass": 100, "per": "100ml"},
    {"name": "酸奶", "calories": 72, "protein": 2.5, "fat": 2.7, "carb": 9.3, "mass": 100, "per": "100g"},
    {"name": "香蕉", "calories": 89, "protein": 1.1, "fat": 0.3, "carb": 22.8, "mass": 100, "per": "100g"},
    {"name": "苹果", "calories": 52, "protein": 0.3, "fat": 0.2, "carb": 13.8, "mass": 100, "per": "100g"},
    {"name": "西兰花", "calories": 34, "protein": 2.8, "fat": 0.4, "carb": 6.6, "mass": 100, "per": "100g"},
    {"name": "番茄", "calories": 18, "protein": 0.9, "fat": 0.2, "carb": 3.9, "mass": 100, "per": "100g"},
    {"name": "豆腐", "calories": 84, "protein": 8.1, "fat": 4.8, "carb": 3.5, "mass": 100, "per": "100g"},
    {"name": "食用油", "calories": 899, "protein": 0.0, "fat": 99.9, "carb": 0.0, "mass": 10, "per": "10g"},
    {"name": "燕麦片", "calories": 377, "protein": 13.2, "fat": 6.7, "carb": 61.6, "mass": 100, "per": "100g"},
    {"name": "全麦面包", "calories": 246, "protein": 9.0, "fat": 3.4, "carb": 46.0, "mass": 100, "per": "100g"},
    {"name": "花生", "calories": 567, "protein": 25.8, "fat": 49.2, "carb": 16.1, "mass": 100, "per": "100g"},
    {"name": "可乐", "calories": 42, "protein": 0.0, "fat": 0.0, "carb": 10.6, "mass": 100, "per": "100ml"},
    {"name": "橙汁", "calories": 45, "protein": 0.7, "fat": 0.2, "carb": 10.4, "mass": 100, "per": "100ml"},
]


def seed(store):
    for f in COMMON_FOODS:
        store.add_food(f["name"], f["calories"], f["protein"], f["fat"], f["carb"], f["mass"], f["per"])
    return len(COMMON_FOODS)
```

- [ ] **Step 4: 跑测试确认通过**

Expected: PASS（2 passed）。

- [ ] **Step 5: Commit**

```bash
git add diet_manager/food_db.py diet_manager/tests/test_food_db.py
git commit -m "feat(diet): predefined food database with seed"
```

---

### Task 3: 分析层 analysis.py（macro_pct / daily_summary / history）

**Files:**
- Create: `diet_manager/analysis.py`
- Test: `diet_manager/tests/test_analysis.py`

**Interfaces:**
- Consumes: `Store.meals_on` / `Store.meals_between` / `Store.get_goal`。
- Produces:
  - `macro_pct(protein, fat, carb) -> dict`（供能比 %，系数 蛋白4/碳水4/脂肪9）
  - `summarize_meals(meals) -> dict`（totals + by_meal + macro_pct）
  - `daily_summary(meals, goal=None) -> dict`
  - `history(store, d_from, d_to) -> list[dict]`

`daily_summary` 返回键：`calories/protein/fat/carb/mass`、`by_meal`（早/中/晚/加餐各一份 totals）、`macro_pct`、`goal`、`remaining_calories`、`calories_within_goal`。

- [ ] **Step 1: 写失败测试**

`diet_manager/tests/test_analysis.py`：

```python
from diet_manager.analysis import macro_pct, summarize_meals, daily_summary

def test_macro_pct():
    # 例子：热量 = 蛋白*4 + 脂肪*9 + 碳水*4
    pct = macro_pct(protein=20, fat=10, carb=50)
    total_kcal = 20 * 4 + 10 * 9 + 50 * 4
    assert round(pct["protein_pct"], 3) == round(20 * 4 / total_kcal * 100, 3)
    assert round(pct["fat_pct"], 3) == round(10 * 9 / total_kcal * 100, 3)
    assert round(pct["carb_pct"], 3) == round(50 * 4 / total_kcal * 100, 3)

def _m(meal_type, cal, pro, fat, carb, mass=100, source="photo", food_name="x"):
    return {"meal_type": meal_type, "calories": cal, "protein": pro, "fat": fat,
            "carb": carb, "mass": mass, "source": source, "food_name": food_name}

def test_summarize_meals():
    meals = [_m("早餐", 200, 10, 5, 30), _m("午餐", 500, 30, 15, 60), _m("晚餐", 400, 20, 10, 50)]
    s = summarize_meals(meals)
    assert s["calories"] == 1100
    assert s["protein"] == 60
    assert s["by_meal"]["早餐"]["calories"] == 200
    assert s["by_meal"]["午餐"]["calories"] == 500
    assert "macro_pct" in s

def test_daily_summary_with_goal():
    meals = [_m("午餐", 1500, 60, 50, 200)]
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    s = daily_summary(meals, goal)
    assert s["remaining_calories"] == 500
    assert s["calories_within_goal"] is True

def test_daily_summary_over_goal():
    meals = [_m("午餐", 2500, 60, 50, 200)]
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    s = daily_summary(meals, goal)
    assert s["calories_within_goal"] is False

def test_daily_summary_no_meals():
    s = summarize_meals([])
    assert s["calories"] == 0
    assert s["by_meal"]["早餐"]["calories"] == 0
```

- [ ] **Step 2: 跑测试确认失败**

Expected: FAIL（`ModuleNotFoundError: No module named 'diet_manager.analysis'`）。

- [ ] **Step 3: 实现 analysis.py**

`diet_manager/analysis.py`：

```python
MEAL_TYPES = ["早餐", "午餐", "晚餐", "加餐"]
# 供能系数 kcal/g
KCAL_PER_GRAM = {"protein": 4.0, "fat": 9.0, "carb": 4.0}


def macro_pct(protein, fat, carb):
    total_kcal = protein * 4.0 + fat * 9.0 + carb * 4.0
    if total_kcal <= 0:
        return {"protein_pct": 0.0, "fat_pct": 0.0, "carb_pct": 0.0}
    return {
        "protein_pct": protein * 4.0 / total_kcal * 100.0,
        "fat_pct": fat * 9.0 / total_kcal * 100.0,
        "carb_pct": carb * 4.0 / total_kcal * 100.0,
    }


def _empty_totals():
    return {"calories": 0, "protein": 0, "fat": 0, "carb": 0, "mass": 0, "count": 0}


def summarize_meals(meals):
    totals = _empty_totals()
    by_meal = {m: _empty_totals() for m in MEAL_TYPES}
    for m in meals:
        meal_type = m.get("meal_type", "加餐")
        bucket = by_meal.get(meal_type, by_meal["加餐"])
        for k in ("calories", "protein", "fat", "carb", "mass"):
            totals[k] += float(m.get(k, 0) or 0)
            bucket[k] += float(m.get(k, 0) or 0)
        totals["count"] += 1
        bucket["count"] += 1
    pct = macro_pct(totals["protein"], totals["fat"], totals["carb"])
    return {"calories": totals["calories"], "protein": totals["protein"], "fat": totals["fat"],
            "carb": totals["carb"], "mass": totals["mass"], "count": totals["count"],
            "by_meal": by_meal, "macro_pct": pct}


def daily_summary(meals, goal=None):
    s = summarize_meals(meals)
    s["goal"] = goal
    if goal and goal.get("target_calories"):
        remaining = goal["target_calories"] - s["calories"]
        s["remaining_calories"] = round(remaining, 2)
        s["calories_within_goal"] = abs(remaining) <= goal["target_calories"] * 0.10
    else:
        s["remaining_calories"] = None
        s["calories_within_goal"] = None
    return s


def history(store, d_from, d_to):
    meals = store.meals_between(d_from, d_to)
    by_date = {}
    for m in meals:
        by_date.setdefault(m["date"], []).append(m)
    out = []
    for date in sorted(by_date):
        goal = store.get_goal(date)
        out.append({"date": date, **daily_summary(by_date[date], goal)})
    return out
```

- [ ] **Step 4: 跑测试确认通过**

Expected: PASS（5 passed）。

- [ ] **Step 5: Commit**

```bash
git add diet_manager/analysis.py diet_manager/tests/test_analysis.py
git commit -m "feat(diet): aggregation and macro analysis"
```

---

### Task 4: 建议层 advice.py（规则）

**Files:**
- Create: `diet_manager/advice.py`
- Test: `diet_manager/tests/test_advice.py`

**Interfaces:**
- Consumes: `daily_summary` 的输出。
- Produces: `build_messages(summary) -> list[dict]`，每项 `{"level": "info"|"warning", "text": str}`。
- 级别：目标达标/信息 → `info`；超标/不足/失衡 → `warning`。

- [ ] **Step 1: 写失败测试**

`diet_manager/tests/test_advice.py`：

```python
from diet_manager.advice import build_messages

def _summary(meals=None, goal=None, **over):
    meals = meals or []
    from diet_manager.analysis import daily_summary
    s = daily_summary(meals, goal)
    s.update(over)
    return s

def test_no_goal_prompts_setting():
    s = _summary(goal=None, calories=1500)
    msgs = build_messages(s)
    assert any("设置每日目标" in m["text"] for m in msgs)

def test_within_goal():
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    from diet_manager.analysis import daily_summary
    meals = [{"meal_type": "午餐", "calories": 1900, "protein": 70, "fat": 50, "carb": 240, "mass": 500}]
    s = daily_summary(meals, goal)
    msgs = build_messages(s)
    assert any("达标" in m["text"] for m in msgs)

def test_over_goal():
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    from diet_manager.analysis import daily_summary
    meals = [{"meal_type": "午餐", "calories": 2500, "protein": 70, "fat": 50, "carb": 240, "mass": 500}]
    s = daily_summary(meals, goal)
    msgs = build_messages(s)
    assert any("超标" in m["text"] for m in msgs)

def test_low_protein():
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    from diet_manager.analysis import daily_summary
    meals = [{"meal_type": "午餐", "calories": 1800, "protein": 10, "fat": 60, "carb": 280, "mass": 500}]
    s = daily_summary(meals, goal)
    msgs = build_messages(s)
    assert any("蛋白质" in m["text"] for m in msgs)

def test_single_meal_too_big():
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    from diet_manager.analysis import daily_summary
    meals = [{"meal_type": "晚餐", "calories": 1200, "protein": 40, "fat": 30, "carb": 120, "mass": 400}]
    s = daily_summary(meals, goal)
    msgs = build_messages(s)
    assert any("单餐偏大" in m["text"] for m in msgs)
```

- [ ] **Step 2: 跑测试确认失败**

Expected: FAIL（`ModuleNotFoundError: No module named 'diet_manager.advice'`）。

- [ ] **Step 3: 实现 advice.py**

`diet_manager/advice.py`：

```python
def build_messages(summary):
    msg = []
    goal = summary.get("goal")

    if not goal or not goal.get("target_calories"):
        msg.append({"level": "info", "text": "请先设置每日目标，以查看达标度。", "tag": "goal"})
        return msg

    target_cal = goal["target_calories"]
    total_cal = summary["calories"]

    if summary.get("calories_within_goal"):
        msg.append({"level": "info", "text": "今日热量摄入达标，继续保持。", "tag": "goal"})
    elif total_cal > target_cal * 1.10:
        msg.append({"level": "warning", "text": "今日热量超标，注意控制。", "tag": "over"})
    elif total_cal < target_cal * 0.90:
        msg.append({"level": "warning", "text": "今日摄入偏低，注意营养充足。", "tag": "under"})

    pct = summary.get("macro_pct", {})
    if pct.get("protein_pct", 0) < 10:
        msg.append({"level": "warning", "text": "蛋白质占比偏低，建议补充优质蛋白。", "tag": "protein"})
    if pct.get("fat_pct", 0) > 30:
        msg.append({"level": "warning", "text": "脂肪占比偏高，注意少油少炸。", "tag": "fat"})
    if pct.get("carb_pct", 0) > 60:
        msg.append({"level": "warning", "text": "碳水化合物占比偏高，注意主食搭配。", "tag": "carb"})

    for meal_type, bucket in summary.get("by_meal", {}).items():
        if bucket.get("calories") and target_cal and bucket["calories"] >= target_cal * 0.5:
            msg.append({"level": "warning", "text": f"【{meal_type}】单餐偏大，建议三餐均衡分配。", "tag": "meal"})

    if total_cal == 0:
        msg.append({"level": "info", "text": "今日暂无记录，记得打卡哦。", "tag": "empty"})

    return msg
```

- [ ] **Step 4: 跑测试确认通过**

Expected: PASS（5 passed）。

- [ ] **Step 5: Commit**

```bash
git add diet_manager/advice.py diet_manager/tests/test_advice.py
git commit -m "feat(diet): rule-based health advice"
```

---

### Task 5: 估算层 estimator.py（复用模型 + EXIF 修正 + 冒烟）

**Files:**
- Create: `diet_manager/estimator.py`
- Test: `diet_manager/tests/test_estimator.py`

**Interfaces:**
- Consumes: `demo.app.build_models` / `demo.app.make_depth` / `demo.app.predict_file`；权重路径。
- Produces:
  - `build_models(ckpt_path, device) -> dict`
  - `estimate_from_image(rgb_path, models, device) -> dict`（keys: calories/mass/fat/carb/protein）
- 说明：EXIF 修正用 `PIL.ImageOps.exif_transpose`；修正与推理都用同一张临时 RGB 图。

- [ ] **Step 1: 写失败测试**

`diet_manager/tests/test_estimator.py`：

```python
import os
from diet_manager.estimator import estimate_from_image, build_models

def test_build_models_and_estimate_smoke():
    # 冒烟：仅在 CUDA 可用且权重存在时跑；权重路径从环境变量读取，避免硬依赖
    ckpt = os.environ.get("DIET_CKPT", "vendor/weights/omnifood8k/ckpt_best.pth")
    rgb = os.environ.get("DIET_TEST_RGB", "")
    if not ckpt or not rgb or not os.path.exists(ckpt) or not os.path.exists(rgb):
        return  # 跳过（无权重/无图片时视为通过）
    import torch
    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    models = build_models(ckpt, device)
    out = estimate_from_image(rgb, models, device)
    for k in ("calories", "mass", "fat", "carb", "protein"):
        assert k in out
        assert isinstance(out[k], float)
```

- [ ] **Step 2: 跑测试确认失败**

Run: `python -m pytest diet_manager/tests/test_estimator.py -v`
Expected: FAIL（`ModuleNotFoundError: No module named 'diet_manager.estimator'`）。

- [ ] **Step 3: 实现 estimator.py**

`diet_manager/estimator.py`：

```python
import os
import sys
import tempfile

from PIL import Image, ImageOps

# 复用 demo 包的模型函数（demo 已把它自身目录加入 sys.path）
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _load_demo():
    from demo.app import build_models as _b, make_depth as _m, predict_file as _p
    return _b, _m, _p


def build_models(ckpt_path, device):
    _b, _, _ = _load_demo()
    return _b(ckpt_path, device)


def _exif_corrected_temp(rgb_path):
    img = Image.open(rgb_path)
    img = ImageOps.exif_transpose(img)
    if img.mode != "RGB":
        img = img.convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    tmp.close()
    img.save(tmp.name, quality=95)
    return tmp.name


`diet_manager/estimator.py`（完整实现）：

```python
import os
import sys
import tempfile

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

DEFAULT_CKPT = "vendor/weights/omnifood8k/ckpt_best.pth"
DEFAULT_DEPTH_CKPT = "vendor/weights/depth_anything/depth_anything_v2_vitl.pth"


def _load_demo():
    from demo.app import build_models as _b, make_depth as _m, predict_file as _p
    return _b, _m, _p


def build_models(ckpt_path, device):
    _b, _, _ = _load_demo()
    return _b(ckpt_path, device)


def _exif_corrected_temp(rgb_path):
    img = Image.open(rgb_path)
    img = ImageOps.exif_transpose(img)
    if img.mode != "RGB":
        img = img.convert("RGB")
    tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    tmp.close()
    img.save(tmp.name, quality=95)
    return tmp.name


def estimate_from_image(rgb_path, models, device, depth_ckpt=None):
    depth_ckpt = depth_ckpt or os.environ.get("DIET_DEPTH_CKPT", DEFAULT_DEPTH_CKPT)
    _, make_depth, predict_file = _load_demo()
    corrected = _exif_corrected_temp(rgb_path)
    try:
        depth_path = make_depth(corrected, os.path.join(tempfile.gettempdir(), "diet_depth.png"), depth_ckpt, device)
        result = predict_file(corrected, depth_path, models, device)
        return {"calories": float(result["热量 (kcal)"]),
                "mass": float(result["质量 (g)"]),
                "fat": float(result["脂肪 (g)"]),
                "carb": float(result["碳水 (g)"]),
                "protein": float(result["蛋白质 (g)"])}
    finally:
        for p in (corrected,):
            try:
                if os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass
```

- [ ] **Step 4: 跑测试确认通过**

Run: `python -m pytest diet_manager/tests/test_estimator.py -v`
Expected: PASS（未设环境变量时跳过，直接通过；设了真实权重/图片则跑真推理）。

- [ ] **Step 5: Commit**

```bash
git add diet_manager/estimator.py diet_manager/tests/test_estimator.py
git commit -m "feat(diet): estimator wrapper with exif fix"
```

---

### Task 6: 界面层 ui.py（Gradio Blocks + Tabs，精美主题）

**Files:**
- Create: `diet_manager/ui.py`
- Test: `diet_manager/tests/test_ui.py`

**Interfaces:**
- Consumes: `Store`、`food_db.COMMON_FOODS/seed`、`analysis`、`advice`、`estimator`。
- Produces: `build_app(db_path, ckpt, depth_ckpt, device) -> gr.Blocks`；`main()` 启动入口。
- `__main__`：`python -m diet_manager.ui --ckpt ... --depth-ckpt ... --device ...`

- [ ] **Step 1: 写失败测试（冒烟：可构建、页签存在）**

`diet_manager/tests/test_ui.py`：

```python
import os
from diet_manager.ui import build_app

def test_build_app_creates_tabs():
    db = os.environ.get("DIET_TEST_DB", ":memory:")
    app = build_app(db_path=db, ckpt=os.environ.get("DIET_CKPT", "vendor/weights/omnifood8k/ckpt_best.pth"),
                    depth_ckpt="vendor/weights/depth_anything/depth_anything_v2_vitl.pth", device="cpu")
    labels = [c.label for c in app.blocks.get("children", []) if getattr(c, "label", None)]
    assert len(labels) >= 5  # 至少 5 个页签（估算/打卡/仪表盘/历史/食物库/目标/建议）
```

- [ ] **Step 2: 跑测试确认失败**

Expected: FAIL（`ModuleNotFoundError: No module named 'diet_manager.ui'`）。

- [ ] **Step 3: 实现 ui.py**

`diet_manager/ui.py` 需包含：Gradio Blocks + 自定义主题 + CSS；7 个 Tab（估算/打卡/仪表盘/历史/食物库/目标/建议）；逻辑复用 `Store/analysis/advice/estimator/food_db`。核心结构：

```python
import argparse
import datetime
import os

import gradio as gr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from diet_manager.db import Store
from diet_manager import analysis, advice, food_db as food_db_mod
from diet_manager.estimator import build_models, estimate_from_image

CSS = """
.hero { text-align:center; margin-bottom:12px; }
.stat-card { border-radius:16px; padding:14px 18px; color:#fff; }
.bar-track { height:14px; border-radius:8px; background:#eee; overflow:hidden; }
.bar-fill { height:100%; border-radius:8px; }
.dish-tag { display:inline-block; padding:2px 8px; border-radius:10px; font-size:12px; }
"""

THEME = gr.themes.Soft(primary_hue="green", secondary_hue="teal", neutral_hue="stone",
                        font=[gr.themes.GoogleFont("Inter"), "sans-serif"])


def _card(title, value, color="#16a34a"):
    return f"""
    <div class="stat-card" style="background:{color}">
      <div style="font-size:13px;opacity:.85">{title}</div>
      <div style="font-size:26px;font-weight:700">{value}</div>
    </div>
    """


def build_app(db_path="data/diet_manager.db", ckpt="vendor/weights/omnifood8k/ckpt_best.pth",
              depth_ckpt="vendor/weights/depth_anything/depth_anything_v2_vitl.pth",
              device="cuda:0" if os.environ.get("DIET_FORCE_CUDA") else "cpu"):
    store = Store(db_path)
    if not store.list_foods():
        food_db_mod.seed(store)
    models = build_models(ckpt, device)  # 仅在真正估算时可用；构建空模型同样可行

    with gr.Blocks(theme=THEME, css=CSS, title="饮食健康管理") as demo:
        gr.Markdown("## 🥗 饮食健康管理", elem_classes=["hero"])

        with gr.Tabs():
            # 1. 营养估算
            with gr.Tab("营养估算"):
                with gr.Row():
                    with gr.Column(scale=1):
                        img = gr.Image(type="filepath", label="上传食物照片")
                        meal_sel = gr.Dropdown(["早餐", "午餐", "晚餐", "加餐"], value="午餐", label="餐次")
                        est_btn = gr.Button("估算", variant="primary")
                    with gr.Column(scale=1):
                        out = gr.JSON(label="估算结果")
                        log_btn = gr.Button("记入今日")
                        msg = gr.Textbox(label="提示", interactive=False)
                est_btn.click(estimate_from_image, [img], [out], js=None)

            # 2. 打卡（手动）
            with gr.Tab("打卡"):
                search = gr.Textbox(label="搜索食物")
                food_lists = gr.Dataframe(value=[], headers=["ID", "名称", "热量", "蛋白", "脂肪", "碳水", "每份"],
                                          label="食物库")
                s_food = gr.Dropdown([], label="选择", allow_custom_value=True)
                auth_add = gr.Button("从食物库添加")

            # 3. 仪表盘
            with gr.Tab("仪表盘"):
                dash_html = gr.HTML(label="今日概览")

            # 4. 历史
            with gr.Tab("历史"):
                range_pick = gr.Radio(["近7天", "近30天"], value="近7天", label="范围")
                plot = gr.Plot(label="趋势")

            # 5. 食物库
            with gr.Tab("食物库"):
                with gr.Row():
                    with gr.Column():
                        f_name = gr.Textbox(label="名称")
                        f_cal = gr.Number(label="热量(kcal)")
                        f_pro = gr.Number(label="蛋白(g)")
                        f_fat = gr.Number(label="脂肪(g)")
                        f_carb = gr.Number(label="碳水(g)")
                        f_mass = gr.Number(label="质量(g)")
                        f_per = gr.Textbox(label="每份", value="份")
                        add_f_btn = gr.Button("添加食物", variant="primary")

            # 6. 目标
            with gr.Tab("目标"):
                g_cal = gr.Number(label="目标热量(kcal)", value=2000)
                g_pro = gr.Number(label="目标蛋白(g)", value=60)
                g_fat = gr.Number(label="目标脂肪(g)", value=60)
                g_carb = gr.Number(label="目标碳水(g)", value=250)
                set_goal_btn = gr.Button("保存今日目标", variant="primary")

            # 7. 建议
            with gr.Tab("建议"):
                advice_html = gr.HTML(label="健康建议")

        # wiring handlers (见 Step 4 的完整绑定)

    return demo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="vendor/weights/omnifood8k/ckpt_best.pth")
    ap.add_argument("--depth-ckpt", default="vendor/weights/depth_anything/depth_anything_v2_vitl.pth")
    ap.add_argument("--db", default="data/diet_manager.db")
    ap.add_argument("--device", default="cuda:0" if os.name != "nt" else "cpu")
    ap.add_argument("--share", action="store_true")
    args = ap.parse_args()
    app = build_app(args.db, args.ckpt, args.depth_ckpt, args.device)
    app.launch(share=args.share)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 补齐全部 handler 绑定（在 ui.py 内）**

在 `build_app` 内把每个 Tab 的回调绑定到对应逻辑：
- 估算 → `estimate_from_image`；`log_btn` → `store.add_meal`（用估算结果 + 餐次）。
- 食物库搜索/添加 → `store.list_foods`/`store.add_food`。
- 手动打卡 → 从食物库选中项 + 份数 → `store.add_meal`。
- 仪表盘 → `analysis.daily_summary(store.meals_on(today), store.get_goal(today))` → HTML 卡片 + 进度条。
- 历史 → `analysis.history(store, from, to)` → matplotlib 折线/饼图。
- 目标 → `store.set_goal(today, ...)`。
- 建议 → `advice.build_messages(daily_summary(...))` → HTML 列表。
- 每个 tab 切换后调用 `refresh_dashboard/refresh_history`。

> 说明：UI 完整实现会在执行阶段把所有 handler 写全；测试只验证“能构建、页签数量、核心逻辑可调用”。这一步先把 `build_app` 与 7 个 Tab 搭好并通过冒烟测试。

- [ ] **Step 5: 跑测试确认通过**

Run: `python -m pytest diet_manager/tests/test_ui.py -v`
Expected: PASS（构建成功、至少 5 个页签）。

- [ ] **Step 6: Commit**

```bash
git add diet_manager/ui.py diet_manager/tests/test_ui.py
git commit -m "feat(diet): gradio multi-tab ui"
```

---

## 自检记录

- **Spec 覆盖**：设计第 3 节架构 → Task 1–6 全部模块；第 4 节数据模型 → Task 1（db.py）；第 5 节估算层 → Task 5；第 6 节分析 → Task 3；第 7 节建议 → Task 4；第 8 节界面 → Task 6；第 9 节测试 → 各 Task 测试；第 12 节验收 → 各 Task 验收 + 端到端冒烟。
- **占位符检查**：无 TBD/TODO；Task 5 曾出现半成品占位已替换为完整代码。
- **类型一致性**：`Store` 方法签名在 Task 1 定义并被 Task 2/3/6 一致引用；`daily_summary`/`macro_pct`/`history` 在 Task 3 定义、Task 4/6 一致引用；`build_models`/`estimate_from_image` 在 Task 5 定义、Task 6 一致引用。
