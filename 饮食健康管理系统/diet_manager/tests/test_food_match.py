from diet_manager.food_match import match_candidates, low_confidence

BANANA = {"name": "香蕉", "calories": 89, "protein": 1.1, "fat": 0.3,
          "carb": 22.8, "mass": 100, "per": "100g"}
RICE = {"name": "白米饭", "calories": 116, "protein": 2.6, "fat": 0.3,
        "carb": 25.9, "mass": 100, "per": "100g"}
CHICKEN = {"name": "鸡胸肉", "calories": 165, "protein": 31.0, "fat": 3.6,
           "carb": 0.0, "mass": 100, "per": "100g"}
FOODS = [BANANA, RICE, CHICKEN]

# 香蕉照片的模型估算（实测：热量头偏高，但宏量组成高碳水）
BANANA_EST = {"calories": 990.2, "protein": 3.6, "fat": 0.9, "carb": 45.5, "mass": 299.7}


def test_banana_candidates_and_fallback():
    ms = match_candidates(BANANA_EST, FOODS)
    assert len(ms) >= 2                  # 香蕉/白米饭都属于高碳水候选
    names = {m["name"] for m in ms}
    assert "香蕉" in names
    assert ms[0]["values"]["calories"] < 700   # 回退值远低于模型离谱的 990


def test_dish_like_est_no_match():
    est = {"calories": 1500, "protein": 90, "fat": 60, "carb": 150, "mass": 500}
    assert match_candidates(est, FOODS) == []
    assert low_confidence(est, FOODS) is True


def test_banana_not_low_confidence():
    assert low_confidence(BANANA_EST, FOODS) is False
