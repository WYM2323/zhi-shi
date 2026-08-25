import threading

import pytest

from diet_manager.db import Store


@pytest.fixture
def store():
    return Store(":memory:")


def test_store_thread_safe():
    """回归测试：Gradio/FastAPI 会在工作线程调用 handler，
    Store 必须支持“主线程创建、其他线程读写”。"""
    s = Store(":memory:")
    errors = []

    def worker():
        try:
            s.add_food("测试食物", 100, 1, 1, 1, 10)
            fid = s.list_foods("测试食物")[0]["id"]
            s.add_meal("2026-08-26", "午餐", "manual", "x", 100, 1, 1, 1, 10)
            assert len(s.meals_on("2026-08-26")) == 1
            s.set_goal("2026-08-26", 2000, 70, 60, 250)
            assert s.get_goal("2026-08-26")["target_calories"] == 2000
            s.update_food(fid, calories=90)
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert not errors, errors


def test_snapshot_save_and_latest():
    s = Store(":memory:")
    assert s.get_latest_snapshot() is None
    s.save_snapshot("2026-08-25", 1500, 60, 50, 200, 100, saved_ts="2026-08-25T12:00:00")
    snap = s.get_latest_snapshot()
    assert snap["date"] == "2026-08-25"
    assert snap["calories"] == 1500
    # 更新同一天 + 新增一天：应取最新一天
    s.save_snapshot("2026-08-25", 1600, 60, 50, 200, 100, saved_ts="2026-08-25T13:00:00")
    s.save_snapshot("2026-08-26", 1700, 70, 50, 200, 100, saved_ts="2026-08-26T13:00:00")
    snap2 = s.get_latest_snapshot()
    assert snap2["date"] == "2026-08-26"
    assert snap2["calories"] == 1700


def test_clear_meals_keeps_others():
    s = Store(":memory:")
    s.add_meal("2026-08-26", "早餐", "manual", "a", 100, 1, 1, 1, 10)
    s.add_meal("2026-08-26", "午餐", "manual", "b", 200, 2, 2, 2, 20)
    s.add_meal("2026-08-26", "晚餐", "manual", "c", 300, 3, 3, 3, 30)
    s.add_meal("2026-08-26", "加餐", "manual", "d", 50, 0, 0, 0, 5)
    s.clear_meals("2026-08-26", ["早餐", "午餐", "晚餐"])
    left = s.meals_on("2026-08-26")
    assert len(left) == 1
    assert left[0]["meal_type"] == "加餐"



def test_add_and_list_food(store):
    fid = store.add_food("米饭", 116, 2.6, 0.3, 25.9, 100, per="100g")
    assert fid > 0
    foods = store.list_foods("饭")
    assert len(foods) == 1
    assert foods[0]["name"] == "米饭"


def test_update_food(store):
    fid = store.add_food("香蕉", 89, 1.1, 0.3, 22.8, 100, per="100g")
    store.update_food(fid, calories=95)
    f = store.list_foods("香蕉")[0]
    assert f["calories"] == 95


def test_add_meal_and_aggregate(store):
    store.add_meal("2026-08-25", "早餐", "photo", "燕麦", 120, 4, 2, 20, 50)
    store.add_meal("2026-08-25", "午餐", "manual", "鸡胸肉", 165, 31, 3.6, 0, 100)
    meals = store.meals_on("2026-08-25")
    assert len(meals) == 2
    assert sum(m["calories"] for m in meals) == 285


def test_meals_between(store):
    store.add_meal("2026-08-24", "早餐", "manual", "a", 100, 1, 1, 1, 10)
    store.add_meal("2026-08-26", "早餐", "manual", "b", 200, 2, 2, 2, 20)
    store.add_meal("2026-08-27", "早餐", "manual", "c", 300, 3, 3, 3, 30)
    got = store.meals_between("2026-08-24", "2026-08-26")
    assert {m["date"] for m in got} == {"2026-08-24", "2026-08-26"}


def test_goal_settings(store):
    assert store.get_goal("2026-08-25") is None
    store.set_goal("2026-08-25", 2000, 60, 60, 260)
    g = store.get_goal("2026-08-25")
    assert g["target_calories"] == 2000
    assert store.get_setting("macro_fat_max", 30) == 30
    store.set_setting("macro_fat_max", "28")
    assert store.get_setting("macro_fat_max") == "28"


def test_delete_meal(store):
    mid = store.add_meal("2026-08-25", "早餐", "manual", "x", 10, 0, 0, 0, 0)
    store.delete_meal(mid)
    assert store.meals_on("2026-08-25") == []


def test_in_memory_store():
    s = Store(":memory:")
    s.add_food("苹果", 52, 0.3, 0.2, 13.8, 100, per="100g")
    assert len(s.list_foods()) == 1
