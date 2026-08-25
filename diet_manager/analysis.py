"""分析层：按天汇总、宏量供能比、历史查询。纯逻辑，不依赖界面。"""

MEAL_TYPES = ["早餐", "午餐", "晚餐", "加餐"]
# 供能系数 kcal/g
KCAL_PER_GRAM = {"protein": 4.0, "fat": 9.0, "carb": 4.0}


def macro_pct(protein, fat, carb):
    """三大营养素供能占比（%）。"""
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
    """输入 meal_entries 列表，返回总量、按餐拆分、宏量占比。"""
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
    """每日汇总 + 与目标对比（达标/剩余）。"""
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
    """返回按日期排序的每日汇总列表。"""
    meals = store.meals_between(d_from, d_to)
    by_date = {}
    for m in meals:
        by_date.setdefault(m["date"], []).append(m)
    out = []
    for date in sorted(by_date):
        goal = store.get_goal(date)
        out.append({"date": date, **daily_summary(by_date[date], goal)})
    return out
