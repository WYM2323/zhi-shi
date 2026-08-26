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


def _record(c, meal, cal, date=None):
    body = {"meal_type": meal,
            "actual": {"calories": cal, "protein": 15, "fat": 10, "carb": 50, "mass": 200}}
    if date:
        body["date"] = date
    r = c.post("/api/record", json=body)
    assert r.json()["ok"]


def test_record_and_query_specific_date():
    c = _client()
    _record(c, "午餐", 600, date="2026-08-01")
    got = c.get("/api/today?date=2026-08-01").json()
    assert len(got["meals"]) == 1
    assert got["date"] == "2026-08-01"
    assert c.get("/api/today").json()["meals"] == []


def test_report_three_meal_on_date():
    c = _client()
    for meal, cal in (("早餐", 400), ("午餐", 500), ("晚餐", 400)):
        _record(c, meal, cal, date="2026-08-02")
    r = c.post("/api/report", json={"mode": "三餐", "preset": "均衡", "meal_type": "午餐",
                                    "actual": None, "custom_calories": 0, "custom_protein": 0,
                                    "custom_fat": 0, "custom_carb": 0, "date": "2026-08-02"})
    j = r.json()
    assert j["ok"]
    assert j["date"] == "2026-08-02"
    assert "2026-08-02" in j["note"]


def test_snapshot_per_date():
    c = _client()
    _record(c, "早餐", 400, date="2026-08-03")
    _record(c, "午餐", 500, date="2026-08-03")
    r = c.post("/api/snapshot/save", json={"date": "2026-08-03"})
    assert r.json()["ok"]
    snap = c.get("/api/snapshot/get?date=2026-08-03").json()["snapshot"]
    assert snap and snap["calories"] == 900
    assert c.get("/api/snapshot/get?date=2026-08-01").json()["snapshot"] is None


def test_delete_meal_endpoint():
    c = _client()
    _record(c, "午餐", 600)
    meals = c.get("/api/today").json()["meals"]
    assert len(meals) == 1
    r = c.post("/api/meal/delete", json={"meal_id": meals[0]["id"]})
    assert r.json()["ok"]
    assert c.get("/api/today").json()["meals"] == []


def test_clear_three_meals():
    c = _client()
    _record(c, "早餐", 400)
    _record(c, "午餐", 500)
    _record(c, "晚餐", 400)
    _record(c, "加餐", 100)
    r = c.post("/api/record/clear", json={})
    assert r.json()["ok"]
    meals = c.get("/api/today").json()["meals"]
    assert len(meals) == 1
    assert meals[0]["meal_type"] == "加餐"


def test_snapshot_save_and_latest():
    c = _client()
    _record(c, "早餐", 400)
    _record(c, "午餐", 500)
    r = c.post("/api/snapshot/save", json={})
    assert r.json()["ok"]
    snap = c.get("/api/snapshot/get").json()["snapshot"]
    assert snap is not None
    assert snap["calories"] == 900
    assert snap["protein"] == 30
