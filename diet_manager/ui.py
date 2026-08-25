"""界面层：Gradio Blocks + Tabs 的饮食健康管理应用。模型懒加载（首次估算时才加载）。"""

import argparse
import datetime
import os
import sys

import gradio as gr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from diet_manager.db import Store
from diet_manager import analysis, advice
from diet_manager import food_db as food_db_mod
from diet_manager.estimator import build_models, estimate_from_image

DEFAULT_CKPT = "vendor/weights/omnifood8k/ckpt_best.pth"
DEFAULT_DEPTH_CKPT = "vendor/weights/depth_anything/depth_anything_v2_vitl.pth"
DEFAULT_DB = "data/diet_manager.db"

CSS = """
.gr-button-primary{background:#16a34a !important;}
.hero{text-align:center;margin-bottom:6px;}
.hero .sub{color:#6b7280;font-size:14px;margin-top:-6px;}
.stat-card{border-radius:16px;padding:14px 18px;color:#fff;margin:6px;}
.stat-card .t{font-size:13px;opacity:.9;}
.stat-card .v{font-size:26px;font-weight:700;}
.bar-track{height:12px;border-radius:8px;background:#e5e7eb;overflow:hidden;margin:4px 0;}
.bar-fill{height:100%;border-radius:8px;}
.macro-row{display:flex;align-items:center;gap:10px;margin:6px 0;font-size:13px;}
.macro-row .lbl{width:48px;color:#374151;}
.macro-row .bar-track{flex:1;height:10px;}
.macro-row .pct{width:44px;text-align:right;color:#374151;}
.advice-item{padding:10px 14px;border-radius:12px;margin:6px 0;font-size:14px;}
.advice-info{background:#ecfdf5;color:#065f46;border:1px solid #a7f3d0;}
.advice-warning{background:#fff7ed;color:#9a3412;border:1px solid #fed7aa;}
.today-title{color:#111827;font-weight:600;margin-bottom:6px;}
"""

THEME = gr.themes.Soft(
    primary_hue="green",
    secondary_hue="teal",
    neutral_hue="stone",
    font=[gr.themes.GoogleFont("Inter"), "sans-serif"],
)


def _today():
    return datetime.date.today().isoformat()


def _macro_bar_row(label, pct, color):
    pct = max(0.0, min(100.0, float(pct)))
    return (
        f'<div class="macro-row"><span class="lbl">{label}</span>'
        f'<div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%;background:{color}"></div></div>'
        f'<span class="pct">{pct:.1f}%</span></div>'
    )


def _card(title, value, color):
    return f'<div class="stat-card" style="background:{color}"><div class="t">{title}</div><div class="v">{value}</div></div>'


def _dashboard_html(store, date):
    meals = store.meals_on(date)
    goal = store.get_goal(date)
    s = analysis.daily_summary(meals, goal)
    cards = []
    cal_color = "#16a34a" if s.get("calories_within_goal") else "#d97706"
    cards.append(_card("今日热量 (kcal)", f"{s['calories']:.0f}", cal_color))
    cards.append(_card("目标热量 (kcal)", f"{goal['target_calories']:.0f}" if goal else "未设置", "#334155"))
    remaining = s["remaining_calories"]
    rem_text = "未设目标" if remaining is None else f"{remaining:+.0f}"
    cards.append(_card("剩余额度 (kcal)", rem_text, "#0ea5e9"))
    cards.append(_card("蛋白/脂肪/碳水 (g)", f"{s['protein']:.0f}/{s['fat']:.0f}/{s['carb']:.0f}", "#7c3aed"))

    pct = s["macro_pct"]
    macro = (
        _macro_bar_row("蛋白", pct["protein_pct"], "#2563eb")
        + _macro_bar_row("脂肪", pct["fat_pct"], "#f59e0b")
        + _macro_bar_row("碳水", pct["carb_pct"], "#10b981")
    )

    by_meal = s["by_meal"]
    meal_rows = "".join(
        f"<div style='display:flex;justify-content:space-between;padding:6px 12px;'>"
        f"<span>{k}</span><span>{v['calories']:.0f} kcal</span></div>"
        for k, v in by_meal.items()
    )
    return (
        f'<div class="today-title">{date} 当日概览</div>'
        f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;">{"".join(cards)}</div>'
        f'<div style="margin-top:14px;background:#fff;border-radius:14px;padding:16px;">'
        f'<div style="font-weight:600;margin-bottom:8px;">三大营养素供能占比</div>{macro}</div>'
        f'<div style="margin-top:12px;background:#fff;border-radius:14px;padding:16px;">'
        f'<div style="font-weight:600;margin-bottom:8px;">按餐次拆分</div>{meal_rows}</div>'
    )


def _advice_html(messages):
    items = []
    for m in messages:
        cls = "advice-info" if m["level"] == "info" else "advice-warning"
        items.append(f'<div class="advice-item {cls}">{m["text"]}</div>')
    return "<div>" + "".join(items) + "</div>" if items else "今日暂无建议。"


def _history_fig(store, days):
    end = datetime.date.today()
    start = end - datetime.timedelta(days=days - 1)
    hist = analysis.history(store, start.isoformat(), end.isoformat())
    dates = [h["date"] for h in hist]
    cals = [h["calories"] for h in hist]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    if dates:
        axes[0].plot(dates, cals, marker="o", color="#16a34a")
        axes[0].set_title("每日热量趋势 (kcal)")
        axes[0].set_ylabel("kcal")
        axes[0].tick_params(axis="x", rotation=45)
        # 宏量占比（取平均值）
        p_p = sum(h["macro_pct"]["protein_pct"] for h in hist) / len(hist)
        p_f = sum(h["macro_pct"]["fat_pct"] for h in hist) / len(hist)
        p_c = sum(h["macro_pct"]["carb_pct"] for h in hist) / len(hist)
        axes[1].pie([p_p, p_f, p_c], labels=["蛋白", "脂肪", "碳水"], autopct="%1.0f%%",
                    colors=["#2563eb", "#f59e0b", "#10b981"])
        axes[1].set_title("宏量营养素占比")
    else:
        axes[0].text(0.5, 0.5, "暂无数据", ha="center", va="center")
        axes[0].axis("off")
        axes[1].axis("off")
    fig.tight_layout()
    return fig


def build_app(db_path=DEFAULT_DB, ckpt=DEFAULT_CKPT, depth_ckpt=DEFAULT_DEPTH_CKPT,
              device="cpu"):
    store = Store(db_path)
    if not store.list_foods():
        food_db_mod.seed(store)

    # 懒加载模型：首次估算时才构建，避免启动/测试时加载 3GB 权重
    _models = {}

    def get_models():
        if "models" not in _models:
            _models["models"] = build_models(ckpt, device)
        return _models["models"]

    _last = {}

    def on_estimate(img):
        if not img:
            return None
        models = get_models()
        est = estimate_from_image(img, models, device, depth_ckpt)
        _last["est"] = est
        return est

    def on_log_estimate(meal_sel):
        est = _last.get("est")
        if not est:
            return "请先估算"
        store.add_meal(_today(), meal_sel, "photo", "照片估算", est["calories"],
                       est["protein"], est["fat"], est["carb"], est["mass"], note="AI 估算")
        return "已记入 " + meal_sel

    def on_food_add(name, cal, pro, fat, carb, mass, per):
        if not name:
            return "请填写名称"
        store.add_food(name, cal or 0, pro or 0, fat or 0, carb or 0, mass or 0, per or "份")
        return f"已添加：{name}"

    def on_manual_add(name, servings, meal_sel):
        foods = store.list_foods(name)
        if not foods:
            return "未找到食物"
        f = foods[0]
        s = float(servings or 1)
        store.add_meal(_today(), meal_sel, "manual", f["name"],
                       f["calories"] * s, f["protein"] * s, f["fat"] * s, f["carb"] * s,
                       f["mass"] * s, note=f"{s}x")
        return f"已记入 {name} x{s}"

    def on_add_food_db():
        return store.list_foods()

    def on_today_table():
        rows = [[m["id"], m["meal_type"], m["food_name"],
                 round(m["calories"]), round(m["protein"]), round(m["fat"]), round(m["carb"])]
                for m in store.meals_on(_today())]
        return rows

    def on_delete_meal(mid):
        if mid:
            store.delete_meal(int(mid))
        return on_today_table()

    def on_dashboard():
        return _dashboard_html(store, _today())

    def on_advice():
        meals = store.meals_on(_today())
        goal = store.get_goal(_today())
        s = analysis.daily_summary(meals, goal)
        return _advice_html(advice.build_messages(s))

    def on_history(days):
        days = 7 if days == "近7天" else 30
        return _history_fig(store, days)

    def on_set_goal(cal, pro, fat, carb):
        store.set_goal(_today(), cal or 0, pro or 0, fat or 0, carb or 0)
        return "已保存今日目标"

    def food_choices():
        return [f["name"] for f in store.list_foods()]

    with gr.Blocks(title="饮食健康管理") as demo:
        gr.Markdown("<div class='hero'><h1>🥗 饮食健康管理</h1>"
                    "<div class='sub'>单图营养估算 · 每日打卡 · 目标达标 · 趋势与建议</div></div>")

        with gr.Tabs():
            # 1. 营养估算
            with gr.Tab("营养估算"):
                with gr.Row():
                    with gr.Column(scale=1):
                        img = gr.Image(type="filepath", label="上传食物照片")
                        meal_sel = gr.Dropdown(["早餐", "午餐", "晚餐", "加餐"], value="午餐", label="餐次")
                        est_btn = gr.Button("估算", variant="primary")
                    with gr.Column(scale=1):
                        est_out = gr.JSON(label="估算结果")
                        log_btn = gr.Button("记入今日")
                        est_msg = gr.Textbox(label="提示", interactive=False)
                est_btn.click(on_estimate, [img], [est_out])
                log_btn.click(on_log_estimate, [meal_sel], [est_msg])

            # 2. 打卡（手动）
            with gr.Tab("打卡"):
                with gr.Row():
                    with gr.Column(scale=1):
                        man_food = gr.Dropdown(choices=food_choices(), label="食物（从库选择）", allow_custom_value=True)
                        servings = gr.Number(value=1, label="份数")
                        man_meal = gr.Dropdown(["早餐", "午餐", "晚餐", "加餐"], value="午餐", label="餐次")
                        man_add = gr.Button("添加", variant="primary")
                        man_msg = gr.Textbox(label="提示", interactive=False)
                    with gr.Column(scale=2):
                        man_table = gr.Dataframe(headers=["ID", "餐次", "食物", "热量", "蛋白", "脂肪", "碳水"],
                                                 label="今日记录")
                        man_refresh = gr.Button("刷新")
                        del_id = gr.Number(label="删除记录 ID", value=None)
                        del_btn = gr.Button("删除")
                man_add.click(on_manual_add, [man_food, servings, man_meal], [man_msg])
                man_refresh.click(on_today_table, [], [man_table])
                del_btn.click(on_delete_meal, [del_id], [man_table])

            # 3. 仪表盘
            with gr.Tab("仪表盘"):
                dash_html = gr.HTML()
                dash_btn = gr.Button("刷新今日概览", variant="primary")
                dash_btn.click(on_dashboard, [], [dash_html])
                demo.load(on_dashboard, [], [dash_html])

            # 4. 历史
            with gr.Tab("历史"):
                with gr.Row():
                    with gr.Column(scale=1):
                        range_pick = gr.Radio(["近7天", "近30天"], value="近7天", label="统计范围")
                        hist_btn = gr.Button("查看", variant="primary")
                    with gr.Column(scale=4):
                        hist_plot = gr.Plot(label="历史趋势")
                hist_btn.click(on_history, [range_pick], [hist_plot])
                demo.load(on_history, [range_pick], [hist_plot])

            # 5. 食物库
            with gr.Tab("食物库"):
                with gr.Row():
                    with gr.Column(scale=1):
                        f_name = gr.Textbox(label="名称")
                        f_cal = gr.Number(label="热量(kcal)")
                        f_pro = gr.Number(label="蛋白(g)")
                        f_fat = gr.Number(label="脂肪(g)")
                        f_carb = gr.Number(label="碳水(g)")
                        f_mass = gr.Number(label="质量(g)")
                        f_per = gr.Textbox(label="每份", value="份")
                        f_add = gr.Button("添加食物", variant="primary")
                        f_msg = gr.Textbox(label="提示", interactive=False)
                    with gr.Column(scale=2):
                        food_table = gr.Dataframe(headers=["ID", "名称", "热量", "蛋白", "脂肪", "碳水", "每份"],
                                                  label="食物库")
                        food_refresh = gr.Button("刷新")
                f_add.click(on_food_add, [f_name, f_cal, f_pro, f_fat, f_carb, f_mass, f_per], [f_msg])
                food_refresh.click(on_add_food_db, [], [food_table])

            # 6. 目标
            with gr.Tab("目标"):
                with gr.Row():
                    with gr.Column(scale=1):
                        g_cal = gr.Number(label="目标热量(kcal)", value=2000)
                        g_pro = gr.Number(label="目标蛋白(g)", value=60)
                        g_fat = gr.Number(label="目标脂肪(g)", value=60)
                        g_carb = gr.Number(label="目标碳水(g)", value=250)
                        g_save = gr.Button("保存今日目标", variant="primary")
                        g_msg = gr.Textbox(label="提示", interactive=False)
                g_save.click(on_set_goal, [g_cal, g_pro, g_fat, g_carb], [g_msg])

            # 7. 建议
            with gr.Tab("建议"):
                advice_html = gr.HTML()
                advice_btn = gr.Button("刷新建议", variant="primary")
                advice_btn.click(on_advice, [], [advice_html])
                demo.load(on_advice, [], [advice_html])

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
