"""成长档案：把每次复盘结果存到本地 JSON，支持读取与清空。
与界面、模型逻辑解耦。云端部署时文件可能是临时的，但本地演示足够。
"""
import json
import os
from datetime import datetime

DATA_DIR = "data"
HISTORY_PATH = os.path.join(DATA_DIR, "history.json")

# 复盘的四个固定维度（与 core.REVIEW_SYSTEM 保持一致）
DIMENSIONS = ["内容深度", "结构逻辑", "表达感染力", "岗位匹配度"]


def load_history() -> list:
    """读取全部历史记录，按时间从旧到新。文件不存在或损坏时返回空列表。"""
    if not os.path.exists(HISTORY_PATH):
        return []
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def add_record(position: str, question: str, overall: int,
               scores: dict, verdict: str) -> None:
    """追加一条复盘记录。"""
    os.makedirs(DATA_DIR, exist_ok=True)
    history = load_history()
    history.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "position": (position or "").strip() or "未指定岗位",
        "question": (question or "").strip()[:60],
        "overall": int(overall),
        "scores": {d: int(scores.get(d, 0)) for d in DIMENSIONS},
        "verdict": (verdict or "").strip(),
    })
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def clear_history() -> None:
    """清空历史记录。"""
    if os.path.exists(HISTORY_PATH):
        os.remove(HISTORY_PATH)


def summarize(history: list) -> dict:
    """汇总：总次数、平均分、各维度均值、最弱维度、最近一次相比首次的提升。"""
    if not history:
        return {}
    n = len(history)
    overalls = [h["overall"] for h in history]
    dim_avg = {
        d: round(sum(h["scores"].get(d, 0) for h in history) / n, 1)
        for d in DIMENSIONS
    }
    weakest = min(dim_avg, key=dim_avg.get)
    delta = overalls[-1] - overalls[0] if n >= 2 else 0
    return {
        "count": n,
        "avg_overall": round(sum(overalls) / n, 1),
        "dim_avg": dim_avg,
        "weakest": weakest,
        "delta": delta,
    }
