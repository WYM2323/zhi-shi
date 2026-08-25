"""建议层：基于 `daily_summary` 输出的规则驱动健康提示。仅供参考，非医学建议。"""

# 阈值（可后续通过 settings 覆盖）
CAL_GOAL_MARGIN = 0.10       # 达标判定：|剩余| <= 目标热量 × 0.10
PROTEIN_PCT_MIN = 10.0       # 蛋白供能比下限
FAT_PCT_MAX = 30.0           # 脂肪供能比上限
CARB_PCT_MAX = 60.0          # 碳水供能比上限
SINGLE_MEAL_RATIO = 0.5      # 单餐热量 >= 目标 × 0.5 → 偏大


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
