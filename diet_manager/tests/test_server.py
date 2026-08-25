import datetime

from fastapi.testclient import TestClient

from webapp.server import create_app


def _client():
    return TestClient(create_app(db_path=":memory:", device="cpu"))


def test_index_served():
    c = _client()
    r = c.get("/")
    assert r.status_code == 200
    assert "饮食健康管理" in r.text


def test_presets():
    c = _client()
    r = c.get("/api/presets")
    assert r.status_code == 200
    j = r.json()
    names = {p["name"] for p in j["presets"]}
    assert {"增肌", "减脂", "均衡"} <= names
    assert j["default"] == "均衡"


def test_report_single_meal_over():
    c = _client()
    actual = {"calories": 1000, "protein": 35, "fat": 24, "carb": 100, "mass": 300}
    r = c.post("/api/report", json={"mode": "单餐", "preset": "均衡", "meal_type": "午餐",
                                    "actual": actual, "custom_calories": 0, "custom_protein": 0,
                                    "custom_fat": 0, "custom_carb": 0})
    assert r.status_code == 200
    j = r.json()
    assert j["ok"]
    cal = next(i for i in j["items"] if i["name"] == "热量(kcal)")
    assert cal["status"] == "偏高 ↑"
    assert "热量偏高" in cal["advice"]


def test_record_then_three_meal_report():
    c = _client()
    today = datetime.date.today().isoformat()
    for meal, cal in (("早餐", 400), ("午餐", 500), ("晚餐", 400)):
        r = c.post("/api/record", json={
            "meal_type": meal,
            "actual": {"calories": cal, "protein": 15, "fat": 10, "carb": 50, "mass": 200},
        })
        assert r.status_code == 200
        assert r.json()["ok"]

    r = c.get("/api/today")
    assert r.status_code == 200
    today_j = r.json()
    assert today_j["date"] == today
    assert today_j["totals"]["calories"] == 1300

    r = c.post("/api/report", json={"mode": "三餐", "preset": "均衡", "meal_type": "午餐",
                                    "actual": None, "custom_calories": 0, "custom_protein": 0,
                                    "custom_fat": 0, "custom_carb": 0})
    assert r.status_code == 200
    j = r.json()
    assert j["ok"]
    assert "早餐" in j["note"]


def test_report_without_input_message():
    c = _client()
    r = c.post("/api/report", json={"mode": "单餐", "preset": "均衡", "meal_type": "午餐",
                                    "actual": None, "custom_calories": 0, "custom_protein": 0,
                                    "custom_fat": 0, "custom_carb": 0})
    assert r.json()["ok"] is False
