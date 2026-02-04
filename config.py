"""
Configuration settings for LINE Task Reminder Bot
"""
import os

# =============================================
# LINE Messaging API Configuration
# =============================================
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "YOUR_CHANNEL_ACCESS_TOKEN")
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "YOUR_CHANNEL_SECRET")

# =============================================
# Database Configuration
# =============================================
DATABASE_PATH = os.environ.get("DATABASE_PATH", "tasks.db")

# =============================================
# Server Configuration
# =============================================
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", 5000))
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

# =============================================
# Timezone
# =============================================
TIMEZONE = "Asia/Bangkok"

# =============================================
# Notification Levels & Intervals (in minutes)
# =============================================
NOTIFICATION_LEVELS = {
    "critical": {
        "label": "🔴 ด่วนมาก",
        "emoji": "🔴",
        "threshold_minutes": 60,          # ภายใน 1 ชั่วโมง
        "color": "#FF0000",
    },
    "urgent": {
        "label": "🟠 ด่วน",
        "emoji": "🟠",
        "threshold_minutes": 180,         # ภายใน 3 ชั่วโมง
        "color": "#FF8C00",
    },
    "warning": {
        "label": "🟡 ใกล้ถึงกำหนด",
        "emoji": "🟡",
        "threshold_minutes": 1440,        # ภายใน 1 วัน (24 ชม.)
        "color": "#FFD700",
    },
    "normal": {
        "label": "🟢 ปกติ",
        "emoji": "🟢",
        "threshold_minutes": float("inf"),  # มากกว่า 1 วัน
        "color": "#32CD32",
    },
}

# Reminder intervals: send notifications at these times before deadline
REMINDER_INTERVALS_MINUTES = [
    1440,   # 1 วัน (24 ชม.)
    180,    # 3 ชั่วโมง
    60,     # 1 ชั่วโมง
    30,     # 30 นาที
    15,     # 15 นาที
]

# Scheduler check interval (in seconds)
SCHEDULER_CHECK_INTERVAL = 60  # ตรวจสอบทุก 1 นาที
