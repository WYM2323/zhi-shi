from diet_manager.goals import PRESETS, get_preset, meal_target, day_target, from_custom, DEFAULT_PRESET


def test_presets_present():
    for name in ("增肌", "减脂", "均衡"):
        assert name in PRESETS


def test_meal_target_scales_daily():
    p = get_preset("均衡")
    mt = meal_target(p["daily"], p["split"], "午餐")
    assert mt["calories"] == p["daily"]["calories"] * 0.40
    assert mt["protein"] == p["daily"]["protein"] * 0.40


def test_day_target_equals_daily():
    p = get_preset("增肌")
    assert day_target(p["daily"]) == p["daily"]


def test_custom_target():
    d = from_custom(1800, 80, 50, 200)
    assert d["calories"] == 1800
    assert d["protein"] == 80


def test_unknown_preset_falls_back():
    assert get_preset("不存在") is PRESETS[DEFAULT_PRESET]
