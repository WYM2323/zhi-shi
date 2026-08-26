"""饮食健康管理 · 后端服务（FastAPI）。

- 前端：webapp/static/（自写 HTML/CSS/JS，无外部 CDN，离线可用）
- 逻辑：复用 diet_manager 各模块（db/analysis/advice/estimator/goals）
- 说明：不再使用 Gradio；食物库功能已按需求去掉（模块保留，后续需要再启用）
"""

import argparse
import datetime
import os
import re
import sys
import tempfile
import threading

import uvicorn
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from diet_manager.db import Store
from diet_manager import goals, advice, food_match
from diet_manager import food_db as food_db_mod
from diet_manager.estimator import build_models, estimate_from_image

DEFAULT_CKPT = "vendor/weights/omnifood8k/ckpt_best.pth"
DEFAULT_DEPTH_CKPT = "vendor/weights/depth_anything/depth_anything_v2_vitl.pth"
DEFAULT_DB = "data/diet_manager.db"


class ReportReq(BaseModel):
    mode: str                      # 单餐 / 三餐
    preset: str                    # 增肌 / 减脂 / 均衡 / 自定义
    custom_calories: float = 2000
    custom_protein: float = 70
    custom_fat: float = 60
    custom_carb: float = 250
    meal_type: str = "午餐"
    actual: dict | None = None
    date: str | None = None        # YYYY-MM-DD，缺省当天


class RecordReq(BaseModel):
    meal_type: str
    actual: dict
    date: str | None = None


class DeleteReq(BaseModel):
    meal_id: int


class ClearReq(BaseModel):
    date: str | None = None


class SnapshotReq(BaseModel):
    date: str | None = None


def _today():
    return datetime.date.today().isoformat()


def _parse_date(s):
    """校验 YYYY-MM-DD；非法或缺失时回退当天。"""
    if isinstance(s, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    return _today()


def _standard(mode, preset, req, meal_type):
    if preset == "自定义":
        daily = goals.from_custom(req.custom_calories, req.custom_protein,
                                  req.custom_fat, req.custom_carb)
        if mode == "单餐":
            return goals.meal_target(daily, goals.PRESETS["均衡"]["split"], meal_type)
        return goals.day_target(daily)
    p = goals.get_preset(preset)
    if mode == "单餐":
        return goals.meal_target(p["daily"], p["split"], meal_type)
    return goals.day_target(p["daily"])


def create_app(db_path=None, ckpt=None, depth_ckpt=None, device=None):
    db_path = db_path or os.environ.get("DIET_DB", DEFAULT_DB)
    ckpt = ckpt or os.environ.get("DIET_CKPT", DEFAULT_CKPT)
    depth_ckpt = depth_ckpt or os.environ.get("DIET_DEPTH_CKPT", DEFAULT_DEPTH_CKPT)
    device = device or os.environ.get("DIET_DEVICE", "cuda:0")

    store = Store(db_path)
    if not store.list_foods():
        food_db_mod.seed(store)   # 首次启动播种常见食物库（供匹配回退使用）
    _models = {}
    _infer_lock = threading.Lock()

    def get_models():
        if "models" not in _models:
            _models["models"] = build_models(ckpt, device)
        return _models["models"]

    app = FastAPI(title="饮食健康管理")
    app.state.store = store

    static_dir = os.path.join(HERE, "static")

    @app.get("/")
    def index():
        return FileResponse(os.path.join(static_dir, "index.html"))

    @app.get("/api/presets")
    def presets():
        return {
            "presets": [
                {"name": name, "daily": p["daily"], "split": p["split"]}
                for name, p in goals.PRESETS.items()
            ],
            "default": goals.DEFAULT_PRESET,
            "split_for_custom": goals.PRESETS["均衡"]["split"],
        }

    @app.post("/api/estimate")
    def estimate(file: UploadFile = File(...)):
        suffix = os.path.splitext(file.filename or "img.jpg")[1] or ".jpg"
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(file.file.read())
                tmp_path = tmp.name
        except Exception:
            tmp_path = None
        if not tmp_path:
            raise HTTPException(status_code=500, detail="保存上传图片失败")
        try:
            with _infer_lock:
                models = get_models()
                est = estimate_from_image(tmp_path, models, device, depth_ckpt)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"估算失败：{e}")
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

        # 食物库候选匹配 + 低置信度提示（域外照片/单食材）。默认保留模型结果，
        # 候选以“可点选 chips”形式返回，用户点选后才按食物库计。
        foods = store.list_foods()
        matches = food_match.match_candidates(est, foods)
        hint = None
        if matches:
            names = " / ".join(f"{m['name']}×{m['servings']}份" for m in matches)
            hint = (f"模型估算约 {est['calories']:.0f} kcal；这张图与以下食物相近：{names} —— "
                    "若是其中之一，点选将按食物库计（更准）；不选则保留模型值。")
        elif food_match.low_confidence(est, foods):
            hint = ("该照片与训练数据差异较大，数值仅供参考；若是单种食材，"
                    "建议改用食物库录入。")
        return {"ok": True, "result": est, "model_result": est, "matches": matches, "hint": hint}

    @app.post("/api/report")
    def report(req: ReportReq):
        d = _parse_date(req.date)
        if req.mode == "单餐":
            if not req.actual or not req.actual.get("calories"):
                return {"ok": False, "message": "请先估算这一餐。"}
            target = _standard("单餐", req.preset, req, req.meal_type)
            items = advice.compare_metrics(req.actual, target)
            return {"ok": True, "items": items, "verdict": advice.overall_verdict(items), "note": "", "date": d}

        meals = store.meals_on(d)
        totals = {k: 0.0 for k in ("calories", "protein", "fat", "carb")}
        present = set()
        for m in meals:
            if m["meal_type"] in ("早餐", "午餐", "晚餐"):
                present.add(m["meal_type"])
                for k in totals:
                    totals[k] += float(m.get(k, 0) or 0)
        if not present:
            return {"ok": False, "message": f"{d} 还没有三餐记录，请先在单餐模式录入并记录。"}
        target = _standard("三餐", req.preset, req, req.meal_type)
        items = advice.compare_metrics(totals, target)
        return {"ok": True, "items": items,
                "verdict": advice.overall_verdict(items),
                "note": f"{d} 已汇总：" + "、".join(sorted(present)), "date": d}

    @app.post("/api/record")
    def record(req: RecordReq):
        if not req.actual or not req.actual.get("calories"):
            return {"ok": False, "message": "请先估算再记录。"}
        d = _parse_date(req.date)
        store.add_meal(d, req.meal_type, "photo", "AI估算", req.actual["calories"],
                       req.actual["protein"], req.actual["fat"], req.actual["carb"],
                       req.actual.get("mass", 0))
        return {"ok": True, "message": f"已记录到 {d} {req.meal_type}。"}

    @app.post("/api/meal/delete")
    def meal_delete(req: DeleteReq):
        store.delete_meal(req.meal_id)
        return {"ok": True, "message": "已删除该记录"}

    @app.post("/api/record/clear")
    def record_clear(req: ClearReq):
        d = _parse_date(req.date)
        store.clear_meals(d, ["早餐", "午餐", "晚餐"])
        return {"ok": True, "message": f"已清除 {d} 的三餐记录"}

    @app.post("/api/snapshot/save")
    def snapshot_save(req: SnapshotReq):
        d = _parse_date(req.date)
        meals = store.meals_on(d)
        keys = ("calories", "protein", "fat", "carb")
        totals = {k: 0.0 for k in keys}
        mass = 0.0
        for m in meals:
            if m["meal_type"] in ("早餐", "午餐", "晚餐"):
                for k in keys:
                    totals[k] += float(m.get(k, 0) or 0)
                mass += float(m.get("mass", 0) or 0)
        store.save_snapshot(d, totals["calories"], totals["protein"],
                            totals["fat"], totals["carb"], mass)
        snap = store.get_snapshot(d)
        return {"ok": True, "message": f"已保存 {d} 的三餐记录", "snapshot": snap}

    @app.get("/api/snapshot/get")
    def snapshot_get(date: str | None = Query(None)):
        d = _parse_date(date)
        return {"ok": True, "snapshot": store.get_snapshot(d)}

    @app.get("/api/today")
    def today(date: str | None = Query(None)):
        d = _parse_date(date)
        meals = store.meals_on(d)
        keys = ("calories", "protein", "fat", "carb")
        totals = {k: 0.0 for k in keys}
        by_meal = {}
        for m in meals:
            t = by_meal.setdefault(m["meal_type"], {k: 0.0 for k in keys})
            for k in keys:
                v = float(m.get(k, 0) or 0)
                t[k] += v
                totals[k] += v
        return {"ok": True, "date": d, "meals": meals,
                "totals": totals, "by_meal": by_meal}

    app.mount("/static", StaticFiles(directory=static_dir), name="static")
    return app


app = create_app()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--ckpt", default=DEFAULT_CKPT)
    ap.add_argument("--depth-ckpt", default=DEFAULT_DEPTH_CKPT)
    ap.add_argument("--device", default="cuda:0")
    args = ap.parse_args()
    uvicorn.run("webapp.server:app", host=args.host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
