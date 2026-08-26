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
    {"name": "牛肉", "calories": 125, "protein": 20.0, "fat": 4.2, "carb": 0.0, "mass": 100, "per": "100g"},
    {"name": "猪排骨", "calories": 278, "protein": 16.7, "fat": 23.1, "carb": 0.7, "mass": 100, "per": "100g"},
    {"name": "鸡腿", "calories": 181, "protein": 16.0, "fat": 13.0, "carb": 0.0, "mass": 100, "per": "100g"},
    {"name": "虾", "calories": 93, "protein": 18.6, "fat": 0.8, "carb": 2.8, "mass": 100, "per": "100g"},
    {"name": "三文鱼", "calories": 208, "protein": 20.4, "fat": 13.4, "carb": 0.0, "mass": 100, "per": "100g"},
    {"name": "土豆", "calories": 77, "protein": 2.0, "fat": 0.1, "carb": 17.5, "mass": 100, "per": "100g"},
    {"name": "红薯", "calories": 86, "protein": 1.6, "fat": 0.1, "carb": 20.1, "mass": 100, "per": "100g"},
    {"name": "玉米", "calories": 112, "protein": 4.0, "fat": 1.2, "carb": 22.8, "mass": 100, "per": "100g"},
    {"name": "面条", "calories": 110, "protein": 3.6, "fat": 0.3, "carb": 24.3, "mass": 100, "per": "100g"},
    {"name": "饺子", "calories": 240, "protein": 8.5, "fat": 10.0, "carb": 28.0, "mass": 100, "per": "100g"},
    {"name": "包子", "calories": 227, "protein": 7.6, "fat": 8.0, "carb": 31.5, "mass": 100, "per": "100g"},
    {"name": "油条", "calories": 386, "protein": 6.9, "fat": 17.6, "carb": 50.1, "mass": 100, "per": "100g"},
    {"name": "豆浆", "calories": 31, "protein": 3.0, "fat": 1.6, "carb": 1.2, "mass": 100, "per": "100ml"},
    {"name": "蜂蜜", "calories": 321, "protein": 0.3, "fat": 0.0, "carb": 79.5, "mass": 100, "per": "100g"},
    {"name": "薯片", "calories": 547, "protein": 6.6, "fat": 37.6, "carb": 47.4, "mass": 100, "per": "100g"},
    {"name": "葡萄", "calories": 69, "protein": 0.7, "fat": 0.2, "carb": 18.1, "mass": 100, "per": "100g"},
    {"name": "西瓜", "calories": 30, "protein": 0.6, "fat": 0.2, "carb": 7.6, "mass": 100, "per": "100g"},
    {"name": "橙子", "calories": 47, "protein": 0.9, "fat": 0.1, "carb": 11.8, "mass": 100, "per": "100g"},
    {"name": "黄瓜", "calories": 15, "protein": 0.7, "fat": 0.1, "carb": 3.6, "mass": 100, "per": "100g"},
    {"name": "胡萝卜", "calories": 41, "protein": 0.9, "fat": 0.2, "carb": 9.6, "mass": 100, "per": "100g"},
]


def seed(store):
    for f in COMMON_FOODS:
        store.add_food(f["name"], f["calories"], f["protein"], f["fat"], f["carb"], f["mass"], f["per"])
    return len(COMMON_FOODS)
