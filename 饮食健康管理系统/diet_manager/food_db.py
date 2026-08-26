"""常见食物营养库（每份）与 seed 函数。"""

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
