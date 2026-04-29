"""配置管理"""
import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

DEFAULT_CONFIG = {
    "interval_minutes": 60,  # 喝水间隔（分钟）
    "reminder_message": "该喝水了！保持健康，记得补充水分 💧",
    "cup_capacity_ml": 500,  # 水杯容量（毫升）
    "default_drink_amount_ml": 250,  # 默认每次喝水量（毫升）
    "daily_goal_ml": 2000,  # 每日目标喝水量（毫升）
    "stats_display_hours": 24,  # 统计显示的时间间隔（小时）
}


def load_config() -> dict:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {**DEFAULT_CONFIG, **data}
    return DEFAULT_CONFIG.copy()


def save_config(config: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
