import json
import os


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_PATH = os.path.join(BASE_DIR, "saves", "highscores.json")


def load_stats():
    default = {"best_score": 0, "best_stage": 1, "total_kills": 0, "runs": 0}
    if not os.path.exists(SAVE_PATH):
        return default
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in default.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return default


def record_run(score, stage_reached, kills, victory=False):
    stats = load_stats()
    stats["best_score"] = max(stats["best_score"], int(score))
    effective_stage = 4 if victory else int(stage_reached)
    stats["best_stage"] = max(stats["best_stage"], effective_stage)
    stats["total_kills"] += int(kills)
    stats["runs"] += 1

    os.makedirs(os.path.dirname(SAVE_PATH), exist_ok=True)
    with open(SAVE_PATH, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    return stats