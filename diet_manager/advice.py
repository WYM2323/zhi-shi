"""建议层：基于 `daily_summary` 输出的规则驱动健康提示。仅供参考，非医学建议。"""

# 阈值（可后续通过 settings 覆盖）
CAL_GOAL_MARGIN = 0.10       # 达标判定：|剩余| <= 目标热量 × 0.10
PROTEIN_PCT_MIN = 10.0       # 蛋白供能比下限
FAT_PCT_MAX = 30.0           # 脂肪供能比上限
CARB_PCT_MAX = 60.0          # 碳水供能比上限
SINGLE_MEAL_RATIO = 0.5      # 单餐热量 >= 目标 × 0.5 → 偏大

# ---- 逐项对比（新版核心） ----
NUTRITION_LABELS = [("calories", "热量(kcal)"), ("protein", "蛋白质(g)"),
                    ("fat", "脂肪(g)"), ("carb", "碳水(g)")]
TOLERANCE = 0.10
ADVICE = {
    "calories": {"high": "热量偏高：控制份量，少加餐、少甜饮。", "low": "热量偏低：注意吃饱吃够。", "normal": "热量比例合适。"},
    "protein": {"high": "蛋白质偏高：适量即可，注意来源均衡。", "low": "蛋白质不足：可加蛋/奶/瘦肉/豆制品。", "normal": "蛋白质充足。"},
    "fat": {"high": "脂肪偏高：减少油炸、肥肉、坚果过量。", "low": "脂肪偏低：适量补充健康脂肪。", "normal": "脂肪适量。"},
    "carb": {"high": "碳水偏高：减少精制主食与含糖食品。", "low": "碳水偏低：补充主食保证供能。", "normal": "碳水适量。"},
}


def compare_metrics(actual, target):
    """逐项对比实际摄入 vs 目标，返回每一项的状态与建议。仅供参考。"""
    items = []
    for key, label in NUTRITION_LABELS:
        a = float(actual.get(key, 0) or 0)
        t = float(target.get(key, 0) or 0)
        if t <= 0:
            status, advice_msg = "无标准", "请先设置目标。"
        elif a > t * (1 + TOLERANCE):
            status, advice_msg = "偏高 ↑", ADVICE[key]["high"]
        elif a < t * (1 - TOLERANCE):
            status, advice_msg = "偏低 ↓", ADVICE[key]["low"]
        else:
            status, advice_msg = "达标 ✓", ADVICE[key]["normal"]
        items.append({"name": label, "target": round(t, 1), "actual": round(a, 1),
                      "status": status, "advice": advice_msg})
    return items


def has_over(items):
    return any(it["status"] == "偏高 ↑" for it in items)


def overall_verdict(items):
    """给一个总体结论。"""
    if has_over(items):
        return "有食物摄入偏高，建议针对标红的指标调整。"
    if all(it["status"] == "达标 ✓" for it in items):
        return "各项均在目标范围内，很棒！"
    return "整体没有超标，但部分指标偏低，注意营养均衡。"



def build_messages(summary):
    """返回 list[dict]，每项 {"level": "info"|"warning", "text": str, "tag": str}。"""
    msg = []
    goal = summary.get("goal")

    if not goal or not goal.get("target_calories"):
        msg.append({"level": "info", "text": "请先设置每日目标，以查看达标度。", "tag": "goal"})
        return msg

    target_cal = goal["target_calories"]
    total_cal = summary["calories"]

    if summary.get("calories_within_goal"):
        msg.append({"level": "info", "text": "今日热量摄入达标，继续保持。", "tag": "goal"})
    elif total_cal > target_cal * (1 + CAL_GOAL_MARGIN):
        msg.append({"level": "warning", "text": "今日热量超标，注意控制。", "tag": "over"})
    elif total_cal < target_cal * (1 - CAL_GOAL_MARGIN):
        msg.append({"level": "warning", "text": "今日摄入偏低，注意营养充足。", "tag": "under"})

    pct = summary.get("macro_pct", {})
    if pct.get("protein_pct", 0) < PROTEIN_PCT_MIN:
        msg.append({"level": "warning", "text": "蛋白质占比偏低，建议补充优质蛋白。", "tag": "protein"})
    if pct.get("fat_pct", 0) > FAT_PCT_MAX:
        msg.append({"level": "warning", "text": "脂肪占比偏高，注意少油少炸。", "tag": "fat"})
    if pct.get("carb_pct", 0) > CARB_PCT_MAX:
        msg.append({"level": "warning", "text": "碳水化合物占比偏高，注意主食搭配。", "tag": "carb"})

    for meal_type, bucket in summary.get("by_meal", {}).items():
        if bucket.get("calories") and bucket["calories"] >= target_cal * SINGLE_MEAL_RATIO:
            msg.append({"level": "warning", "text": f"【{meal_type}】单餐偏大，建议三餐均衡分配。", "tag": "meal"})

    if total_cal == 0:
        msg.append({"level": "info", "text": "今日暂无记录，记得打卡哦。", "tag": "empty"})

    return msg
