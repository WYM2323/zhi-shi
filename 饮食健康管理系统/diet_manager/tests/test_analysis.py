from diet_manager.analysis import macro_pct, summarize_meals, daily_summary, history
from diet_manager.db import Store


def test_macro_pct():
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
    meals = [_m("午餐", 1900, 60, 50, 200)]
    goal = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}
    s = daily_summary(meals, goal)
    assert s["remaining_calories"] == 100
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


def test_history_leverages_store():
    store = Store(":memory:")
    store.add_meal("2026-08-24", "早餐", "manual", "a", 200, 10, 5, 30, 100)
    store.add_meal("2026-08-25", "午餐", "photo", "b", 500, 30, 15, 60, 200)
    store.set_goal("2026-08-25", 2000, 60, 60, 250)
    h = history(store, "2026-08-24", "2026-08-26")
    assert len(h) == 2
    assert h[0]["date"] == "2026-08-24"
    assert h[1]["date"] == "2026-08-25"
    assert h[1]["calories"] == 500
    assert h[1]["remaining_calories"] == 1500
