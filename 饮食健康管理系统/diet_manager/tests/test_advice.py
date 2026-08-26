from diet_manager.analysis import daily_summary
from diet_manager.advice import build_messages


def _m(meal_type, cal, pro, fat, carb, mass=100):
    return {"meal_type": meal_type, "calories": cal, "protein": pro, "fat": fat,
            "carb": carb, "mass": mass, "source": "manual", "food_name": "x"}


def _summary(meals=None, goal=None):
    return daily_summary(meals or [], goal)


GOAL = {"target_calories": 2000, "target_protein": 70, "target_fat": 60, "target_carb": 250}


def test_no_goal_prompts_setting():
    s = _summary(goal=None, meals=[_m("午餐", 1500, 60, 50, 200)])
    msgs = build_messages(s)
    assert any("设置每日目标" in m["text"] for m in msgs)


def test_within_goal():
    s = _summary(goal=GOAL, meals=[_m("午餐", 1900, 70, 50, 200)])
    msgs = build_messages(s)
    assert any("达标" in m["text"] for m in msgs)


def test_over_goal():
    s = _summary(goal=GOAL, meals=[_m("午餐", 2500, 70, 50, 200)])
    msgs = build_messages(s)
    assert any("超标" in m["text"] for m in msgs)


def test_low_protein():
    s = _summary(goal=GOAL, meals=[_m("午餐", 1800, 10, 60, 280)])
    msgs = build_messages(s)
    assert any("蛋白质" in m["text"] for m in msgs)


def test_single_meal_too_big():
    s = _summary(goal=GOAL, meals=[_m("晚餐", 1200, 40, 30, 120)])
    msgs = build_messages(s)
    assert any("单餐偏大" in m["text"] for m in msgs)


def test_empty_day():
    s = _summary(goal=GOAL, meals=[])
    msgs = build_messages(s)
    assert any("暂无记录" in m["text"] for m in msgs)
