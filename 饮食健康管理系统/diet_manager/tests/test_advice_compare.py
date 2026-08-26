from diet_manager.advice import compare_metrics, has_over, overall_verdict

TARGET = {"calories": 800, "protein": 28, "fat": 24, "carb": 100}


def _items(actual):
    return compare_metrics(actual, TARGET)


def test_high_calorie_flag():
    items = _items({"calories": 1000, "protein": 28, "fat": 24, "carb": 100})
    cal = next(i for i in items if i["name"] == "热量(kcal)")
    assert cal["status"] == "偏高 ↑"
    assert "热量偏高" in cal["advice"]
    assert has_over(items)


def test_within_goal():
    items = _items({"calories": 800, "protein": 28, "fat": 24, "carb": 100})
    assert all(i["status"] == "达标 ✓" for i in items)
    assert not has_over(items)
    assert overall_verdict(items).startswith("各项")

def test_low_protein():
    items = _items({"calories": 800, "protein": 10, "fat": 24, "carb": 100})
    p = next(i for i in items if i["name"] == "蛋白质(g)")
    assert p["status"] == "偏低 ↓"
    assert "蛋白质不足" in p["advice"]


def test_overall_verdict_high():
    items = _items({"calories": 1000, "protein": 28, "fat": 24, "carb": 100})
    assert "偏高" in overall_verdict(items)


def test_no_target():
    items = compare_metrics({"calories": 500}, {"calories": 0, "protein": 0, "fat": 0, "carb": 0})
    assert all(i["status"] == "无标准" for i in items)
