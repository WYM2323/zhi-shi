"""界面层（极简单页版）：单餐/三餐对比 + 建议，含新手引导。模型懒加载。"""

import argparse
import datetime
import os
import sys

import gradio as gr
import matplotlib
matplotlib.use("Agg")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from diet_manager.db import Store
from diet_manager import goals, advice
from diet_manager import food_db as food_db_mod
from diet_manager.estimator import build_models, estimate_from_image

DEFAULT_CKPT = "vendor/weights/omnifood8k/ckpt_best.pth"
DEFAULT_DEPTH_CKPT = "vendor/weights/depth_anything/depth_anything_v2_vitl.pth"
DEFAULT_DB = "data/diet_manager.db"

CSS = """
.gr-button-primary{background:#16a34a !important;}
.hero{text-align:center;margin-bottom:10px;}
.hero .sub{color:#6b7280;font-size:14px;margin-top:-6px;}
.panel{background:#fff;border:1px solid #e5e7eb;border-radius:16px;padding:16px;margin:8px 0;}
.panel .ptitle{font-weight:700;color:#111827;margin-bottom:8px;}
table.cmp{width:100%;border-collapse:collapse;margin-top:6px;}
table.cmp td,th{border-bottom:1px solid #f3f4f6;padding:8px 10px;text-align:left;font-size:14px;}
.high{color:#dc2626;font-weight:700;}
.low{color:#2563eb;font-weight:700;}
.ok{color:#16a34a;font-weight:700;}
.guide{background:#ecfdf5;border:1px solid #a7f3d0;border-radius:16px;padding:16px;margin:8px 0;}
.guide b{color:#065f46;}
.guide ol{margin:8px 0 0 18px;}
.verdict{margin-top:10px;padding:10px 14px;border-radius:12px;background:#fffbeb;color:#92400e;font-size:14px;}
.help-inline{color:#6b7280;font-size:12px;}
"""

THEME = gr.themes.Soft(primary_hue="green", secondary_hue="teal", neutral_hue="stone",
                        font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"])

MEALTYPES = ["早餐", "午餐", "晚餐", "加餐"]
DEFAULT_SPLIT = {"早餐": 0.30, "午餐": 0.40, "晚餐": 0.30, "加餐": 0.15}


def _today():
    return datetime.date.today().isoformat()


def _report_html(items, verdict):
    rows = []
    for it in items:
        cls = {"偏高 ↑": "high", "偏低 ↓": "low", "达标 ✓": "ok"}.get(it["status"], "")
        rows.append(
            f'<tr><td>{it["name"]}</td><td>{it["target"]}</td><td>{it["actual"]}</td>'
            f'<td class="{cls}">{it["status"]}</td><td>{it["advice"]}</td></tr>'
        )
    return (
        f'<div class="panel"><div class="ptitle">对比报告</div>'
        f'<table class="cmp"><tr><th>指标</th><th>标准</th><th>实际</th><th>状态</th><th>建议</th></tr>'
        f'{"".join(rows)}</table></div>'
        f'<div class="verdict">{verdict}</div>'
    )


def _guide_html():
    return (
        '<div class="guide"><b>🥗 怎么用（新手引导）</b><ol>'
        '<li><b>选模式与目标</b>：<b>单餐</b>看这一餐、<b>三餐</b>看今日三餐合计；目标用 增肌/减脂/均衡 或自定义。</li>'
        '<li><b>录入</b>：单餐可用“📷 拍照估算”或“🍚 从食物库选择”。</li>'
        '<li><b>看报告</b>：点“生成报告”，逐项比较，<span class="high">偏高的标红</span>，并给具体建议。</li>'
        '<li><b>记录</b>：点“记录”保存到今日三餐，方便三餐模式汇总。</li>'
        '</ol></div>'
    )


def build_app(db_path=DEFAULT_DB, ckpt=DEFAULT_CKPT, depth_ckpt=DEFAULT_DEPTH_CKPT, device="cpu"):
    store = Store(db_path)
    if not store.list_foods():
        food_db_mod.seed(store)

    _models = {}

    def get_models():
        if "models" not in _models:
            _models["models"] = build_models(ckpt, device)
        return _models["models"]

    _last = {}

    def on_photo(img):
        if not img:
            return {}, "请先上传图片"
        models = get_models()
        est = estimate_from_image(img, models, device, depth_ckpt)
        _last["est"] = est
        return est, f"已估算：热量 {est['calories']:.0f} kcal"

    def on_food(name, servings):
        foods = store.list_foods(name)
        if not foods:
            return {}, "未找到该食物"
        f = foods[0]
        s = float(servings or 1)
        est = {"calories": f["calories"] * s, "protein": f["protein"] * s,
               "fat": f["fat"] * s, "carb": f["carb"] * s, "mass": f["mass"] * s}
        _last["est"] = est
        return est, f"已选：{f['name']} x{s}"

    def _standard(mode, preset, custom, meal_type):
        if preset == "自定义":
            daily = goals.from_custom(custom.get("calories"), custom.get("protein"),
                                      custom.get("fat"), custom.get("carb"))
            return goals.meal_target(daily, DEFAULT_SPLIT, meal_type) if mode == "单餐" else goals.day_target(daily)
        p = goals.get_preset(preset)
        if mode == "单餐":
            return goals.meal_target(p["daily"], p["split"], meal_type)
        return goals.day_target(p["daily"])

    def on_report(mode, preset, c_cal, c_pro, c_fat, c_carb, meal_type, actual):
        custom = {"calories": c_cal or 0, "protein": c_pro or 0,
                  "fat": c_fat or 0, "carb": c_carb or 0}
        if mode == "单餐":
            if not actual or not actual.get("calories"):
                return "", "请先录入这一餐（拍照或选食物库）。"
            target = _standard(mode, preset, custom, meal_type)
            items = advice.compare_metrics(actual, target)
            return _report_html(items, advice.overall_verdict(items)), ""

        meals = store.meals_on(_today())
        totals = {k: 0.0 for k in ("calories", "protein", "fat", "carb")}
        present = set()
        for m in meals:
            if m["meal_type"] in ("早餐", "午餐", "晚餐"):
                present.add(m["meal_type"])
                for k in totals:
                    totals[k] += float(m.get(k, 0) or 0)
        if not present:
            return "", "今日还没有三餐记录，请先在单餐模式录入并记录。"
        target = _standard(mode, preset, custom, meal_type)
        items = advice.compare_metrics(totals, target)
        note = "已汇总：" + "、".join(sorted(present))
        return _report_html(items, advice.overall_verdict(items)) + f'<div class="help-inline">{note}</div>', ""

    def on_record(meal_type, actual):
        if not actual or not actual.get("calories"):
            return "请先录入内容再记录。"
        store.add_meal(_today(), meal_type, "manual", "录入/估算", actual["calories"],
                       actual["protein"], actual["fat"], actual["carb"], actual.get("mass", 0))
        return f"已记录到今日{meal_type}。"

    def on_dismiss():
        return "", False

    with gr.Blocks(title="饮食健康管理") as demo:
        gr.Markdown("<div class='hero'><h1>🥗 饮食健康管理</h1>"
                    "<div class='sub'>拍照/选食物 → 选标准 → 看哪项偏高、给建议</div></div>")

        guide_html = gr.HTML(_guide_html())
        with gr.Row():
            help_btn = gr.Button("📖 新手引导", size="sm")
            start_btn = gr.Button("知道了，开始使用", variant="primary", size="sm")

        with gr.Row():
            mode = gr.Radio(["单餐", "三餐"], value="单餐", label="模式", info="看这一餐，还是看今日三餐合计")
            preset = gr.Dropdown(["增肌", "减脂", "均衡", "自定义"], value="均衡", label="目标")
            meal_type = gr.Dropdown(MEALTYPES, value="午餐", label="餐次")

        with gr.Row():
            c_cal = gr.Number(label="目标热量(kcal)", value=2000)
            c_pro = gr.Number(label="蛋白(g)", value=70)
            c_fat = gr.Number(label="脂肪(g)", value=60)
            c_carb = gr.Number(label="碳水(g)", value=250)

        with gr.Row():
            with gr.Column(scale=1):
                img = gr.Image(type="filepath", label="📷 拍照估算")
                photo_btn = gr.Button("估算", variant="primary")
                photo_msg = gr.Textbox(label="提示", interactive=False)
            with gr.Column(scale=1):
                food_name = gr.Dropdown([f["name"] for f in store.list_foods()], label="🍚 从食物库选择")
                servings = gr.Number(value=1, label="份数")
                food_btn = gr.Button("加入", variant="primary")
                food_msg = gr.Textbox(label="提示", interactive=False)

        actual_state = gr.State({})
        report_btn = gr.Button("生成报告", variant="primary")
        report_html = gr.HTML()
        record_btn = gr.Button("记录")
        record_msg = gr.Textbox(label="提示", interactive=False)

        help_btn.click(lambda: _guide_html(), [], [guide_html])
        start_btn.click(on_dismiss, [], [guide_html])

        photo_btn.click(on_photo, [img], [actual_state, photo_msg])
        food_btn.click(on_food, [food_name, servings], [actual_state, food_msg])
        report_btn.click(on_report, [mode, preset, c_cal, c_pro, c_fat, c_carb, meal_type, actual_state],
                         [report_html, record_msg])
        record_btn.click(on_record, [meal_type, actual_state], [record_msg])

    return demo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=DEFAULT_CKPT)
    ap.add_argument("--depth-ckpt", default=DEFAULT_DEPTH_CKPT)
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--share", action="store_true")
    args = ap.parse_args()
    app = build_app(args.db, args.ckpt, args.depth_ckpt, args.device)
    app.launch(theme=THEME, css=CSS, share=args.share)


if __name__ == "__main__":
    main()
