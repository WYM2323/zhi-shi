"""标准目标：预置（增肌/减脂/均衡）+ 三餐拆分比例。

- daily：每日总目标（热量/蛋白/脂肪/碳水）
- split：每个餐次占每日目标的比例（不同餐次独立，无需合计为 1）
单餐标准 = daily × split[餐次]；三餐标准 = daily。
"""

NUTRITION_KEYS = ("calories", "protein", "fat", "carb")

PRESETS = {
    "均衡": {
        "daily": {"calories": 2000, "protein": 70, "fat": 60, "carb": 250},
        "split": {"早餐": 0.30, "午餐": 0.40, "晚餐": 0.30, "加餐": 0.15},
    },
    "增肌": {
        "daily": {"calories": 2600, "protein": 130, "fat": 70, "carb": 340},
        "split": {"早餐": 0.30, "午餐": 0.40, "晚餐": 0.30, "加餐": 0.15},
    },
    "减脂": {
        "daily": {"calories": 1500, "protein": 90, "fat": 45, "carb": 160},
        "split": {"早餐": 0.30, "午餐": 0.40, "晚餐": 0.30, "加餐": 0.15},
    },
}

DEFAULT_PRESET = "均衡"


def get_preset(name):
    return PRESETS.get(name, PRESETS[DEFAULT_PRESET])


def meal_target(daily, split, meal_type):
    """单餐标准：daily × split[餐次]。"""
    ratio = split.get(meal_type, 0.15)
    return {k: daily[k] * ratio for k in NUTRITION_KEYS}


def day_target(daily):
    """三餐模式标准：即每日总目标。"""
    return {k: daily[k] for k in NUTRITION_KEYS}


def from_custom(calories, protein, fat, carb):
    """自定义目标 → daily 字典。"""
    return {"calories": float(calories or 0), "protein": float(protein or 0),
            "fat": float(fat or 0), "carb": float(carb or 0)}
