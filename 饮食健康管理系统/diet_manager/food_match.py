"""照片估算 → 食物库候选匹配 + 低置信度判定。

思路：单食材/单份食物照片的**宏量供能比**（蛋白/脂肪/碳水占比）常与食物库对应条目一致
（即使热量头估偏）；但不同食物配比可能接近（如白米饭 vs 香蕉），故：
- **候选**：给配比距离小于阈值的 1~3 个条目（按分数排序）；
- **回退**：默认用第一名（“单食材按食物库计”更贴近实际），用户可点选正确食材；
- **低置信度**：与所有条目配比都差异大 → 提示域外照片。
"""

import statistics

from diet_manager.analysis import macro_pct

MATCH_TOL = 0.22
LOW_CONF_TOL = 0.45
NUTRI_KEYS = ("calories", "protein", "fat", "carb", "mass")
MAX_TOP = 3


def food_score(est, food):
    """宏量供能比距离（0~2，0 表示完全一致）。"""
    ep = macro_pct(est.get("protein", 0), est.get("fat", 0), est.get("carb", 0))
    fp = macro_pct(food.get("protein", 0), food.get("fat", 0), food.get("carb", 0))
    return (abs(ep["protein_pct"] - fp["protein_pct"])
            + abs(ep["fat_pct"] - fp["fat_pct"])
            + abs(ep["carb_pct"] - fp["carb_pct"])) / 100.0


def _candidate(f, est, d):
    ratios = []
    for key in ("calories", "protein", "fat", "carb"):
        base = float(f.get(key, 0) or 0)
        val = float(est.get(key, 0) or 0)
        if base > 0 and val > 0:
            ratios.append(val / base)
    servings = statistics.median(ratios)
    return {
        "name": f["name"],
        "servings": round(servings, 1),
        "score": round(d + 0.05 * abs(servings - round(servings)), 3),
        "per": f.get("per", "份"),
        "values": {k: round(float(f.get(k, 0) or 0) * servings, 1) for k in NUTRI_KEYS},
    }


def match_candidates(est, foods, tol=MATCH_TOL, max_top=MAX_TOP):
    """返回按分数升序的候选列表（最多 max_top 个），无匹配返回 []。"""
    out = []
    for f in foods:
        if not f.get("calories") or not f.get("protein"):
            continue
        d = food_score(est, f)
        if d > tol:
            continue
        cand = _candidate(f, est, d)
        if not (0.2 <= cand["servings"] <= 20):
            continue
        out.append(cand)
    out.sort(key=lambda c: c["score"])
    return out[:max_top]


def low_confidence(est, foods, tol=LOW_CONF_TOL):
    if not foods:
        return False
    return all(food_score(est, f) > tol for f in foods)
