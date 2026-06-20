import json
import os
import time

COST_STATS_FILE = "./.sdlc_flow/cost_stats.json"


def log_token_usage(task_name, model_name, input_tokens, output_tokens, cost):
    os.makedirs(os.path.dirname(COST_STATS_FILE), exist_ok=True)
    stats = {"total_input_tokens": 0, "total_output_tokens": 0, "total_cost_usd": 0.0, "calls": []}
    if os.path.exists(COST_STATS_FILE):
        try:
            with open(COST_STATS_FILE, "r", encoding="utf-8") as file:
                stats = json.load(file)
        except Exception:
            pass

    stats["total_input_tokens"] += input_tokens
    stats["total_output_tokens"] += output_tokens
    stats["total_cost_usd"] += cost
    stats["calls"].append(
        {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "task_name": task_name,
            "model": model_name,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": round(cost, 6),
        }
    )
    with open(COST_STATS_FILE, "w", encoding="utf-8") as file:
        json.dump(stats, file, indent=2, ensure_ascii=False)
