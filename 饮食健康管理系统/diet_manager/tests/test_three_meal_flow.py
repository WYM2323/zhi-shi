"""集成测试：记录三餐 → 汇总 → 与每日目标对比（对应“三餐模式”与“写入记录”路径）。"""

from diet_manager.db import Store
from diet_manager import goals, advice


def _add(store, meal, cal, pro, fat, carb):
    store.add_meal("2026-08-25", meal, "manual", meal, cal, pro, fat, carb, 100)


def test_three_meal_sum_and_compare():
    store = Store(":memory:")
    _add(store, "早餐", 400, 15, 10, 50)
    _add(store, "午餐", 500, 20, 15, 60)
    _add(store, "晚餐", 400, 18, 12, 50)
    _add(store, "加餐", 200, 5, 5, 30)  # 加餐不计入三餐

    totals = {k: 0.0 for k in ("calories", "protein", "fat", "carb")}
    present = set()
    for m in store.meals_on("2026-08-25"):
        if m["meal_type"] in ("早餐", "午餐", "晚餐"):
            present.add(m["meal_type"])
            for k in totals:
                totals[k] += float(m.get(k, 0) or 0)

    assert present == {"早餐", "午餐", "晚餐"}
    assert totals["calories"] == 1300
    assert "加餐" not in present

    p = goals.get_preset("均衡")
    target = goals.day_target(p["daily"])
    items = advice.compare_metrics(totals, target)
    assert len(items) == 4
    cal = next(i for i in items if i["name"] == "热量(kcal)")
    assert cal["status"] == "偏低 ↓"  # 1300 < 2000*0.9


def test_record_then_query():
    store = Store(":memory:")
    store.add_meal("2026-08-25", "午餐", "manual", "录入/估算", 600, 30, 20, 60, 200)
    meals = store.meals_on("2026-08-25")
    assert len(meals) == 1
    assert meals[0]["meal_type"] == "午餐"
    assert meals[0]["calories"] == 600
