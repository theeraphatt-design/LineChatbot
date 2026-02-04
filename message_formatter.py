"""
Message Formatter Module
Creates beautiful LINE Flex Messages for task notifications and responses.
"""
from datetime import datetime
from config import NOTIFICATION_LEVELS, TIMEZONE
import pytz

TZ = pytz.timezone(TIMEZONE)

# =============================================
# Thai day/month names for display
# =============================================
THAI_DAYS_DISPLAY = ["จันทร์", "อังคาร", "พุธ", "พฤหัสบดี", "ศุกร์", "เสาร์", "อาทิตย์"]
THAI_MONTHS = [
    "", "ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
    "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."
]


def format_thai_datetime(dt_str: str) -> str:
    """Format a datetime string into Thai-readable format."""
    dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
    day_name = THAI_DAYS_DISPLAY[dt.weekday()]
    month_name = THAI_MONTHS[dt.month]
    return f"วัน{day_name} {dt.day} {month_name} {dt.year + 543} เวลา {dt.strftime('%H:%M')} น."


def format_thai_date_short(dt_str: str) -> str:
    """Short Thai date format."""
    dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
    month_name = THAI_MONTHS[dt.month]
    return f"{dt.day} {month_name} {dt.strftime('%H:%M')}"


def get_urgency_for_task(deadline_str: str) -> str:
    """Determine urgency level for a task based on its deadline."""
    now = datetime.now(TZ)
    deadline = TZ.localize(datetime.strptime(deadline_str, "%Y-%m-%d %H:%M:%S"))
    diff = (deadline - now).total_seconds() / 60

    if diff <= 0:
        return "overdue"
    elif diff <= NOTIFICATION_LEVELS["critical"]["threshold_minutes"]:
        return "critical"
    elif diff <= NOTIFICATION_LEVELS["urgent"]["threshold_minutes"]:
        return "urgent"
    elif diff <= NOTIFICATION_LEVELS["warning"]["threshold_minutes"]:
        return "warning"
    return "normal"


def get_urgency_emoji(level: str) -> str:
    """Get emoji for urgency level."""
    mapping = {
        "overdue": "⚫",
        "critical": "🔴",
        "urgent": "🟠",
        "warning": "🟡",
        "normal": "🟢",
    }
    return mapping.get(level, "⚪")


def get_urgency_color(level: str) -> str:
    """Get color for urgency level."""
    mapping = {
        "overdue": "#666666",
        "critical": "#FF0000",
        "urgent": "#FF8C00",
        "warning": "#FFD700",
        "normal": "#32CD32",
    }
    return mapping.get(level, "#888888")


# =============================================
# Flex Message Builders
# =============================================

def build_help_flex() -> dict:
    """Build the help/menu Flex Message."""
    return {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "📋 คู่มือการใช้งาน",
                    "weight": "bold",
                    "size": "xl",
                    "color": "#FFFFFF",
                }
            ],
            "backgroundColor": "#4A90D9",
            "paddingAll": "20px",
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                _help_section("➕ เพิ่มงาน", [
                    "เพิ่ม <ชื่องาน> <วัน> <เวลา>",
                    "เพิ่ม ส่งรายงาน พรุ่งนี้ 18:00",
                    "เพิ่ม ประชุม วันศุกร์ 10:00",
                    "เพิ่ม ส่งงาน 25/12/2025 14:30",
                ]),
                {"type": "separator", "margin": "lg"},
                _help_section("📌 ดูงาน", [
                    "ดู → งานวันนี้",
                    "ทั้งหมด → งานทั้งหมด",
                ]),
                {"type": "separator", "margin": "lg"},
                _help_section("✏️ แก้ไข / ลบ / เสร็จ", [
                    "แก้ <เลข> ชื่อ <ชื่อใหม่>",
                    "แก้ <เลข> เวลา <วัน> <เวลาใหม่>",
                    "ลบ <เลข>",
                    "เสร็จ <เลข>",
                ]),
                {"type": "separator", "margin": "lg"},
                _help_section("🔔 ระดับการแจ้งเตือน", [
                    "🔴 ด่วนมาก — ภายใน 1 ชม.",
                    "🟠 ด่วน — ภายใน 3 ชม.",
                    "🟡 ใกล้ถึงกำหนด — ภายใน 1 วัน",
                    "🟢 ปกติ — มากกว่า 1 วัน",
                ]),
            ],
            "spacing": "md",
            "paddingAll": "20px",
        },
    }


def _help_section(title: str, items: list) -> dict:
    """Build a help section."""
    contents = [
        {
            "type": "text",
            "text": title,
            "weight": "bold",
            "size": "md",
            "color": "#333333",
            "margin": "md",
        }
    ]
    for item in items:
        contents.append({
            "type": "text",
            "text": f"  {item}",
            "size": "sm",
            "color": "#666666",
            "wrap": True,
            "margin": "sm",
        })
    return {
        "type": "box",
        "layout": "vertical",
        "contents": contents,
    }


def build_task_added_flex(task_name: str, task_id: int, deadline_str: str) -> dict:
    """Build Flex Message for task added confirmation."""
    urgency = get_urgency_for_task(deadline_str)
    emoji = get_urgency_emoji(urgency)
    color = get_urgency_color(urgency)

    return {
        "type": "bubble",
        "size": "kilo",
        "header": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "✅ เพิ่มงานสำเร็จ",
                    "weight": "bold",
                    "size": "lg",
                    "color": "#FFFFFF",
                }
            ],
            "backgroundColor": "#27AE60",
            "paddingAll": "15px",
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {"type": "text", "text": "งาน:", "size": "sm", "color": "#999999", "flex": 2},
                        {"type": "text", "text": task_name, "size": "sm", "weight": "bold", "flex": 5, "wrap": True},
                    ],
                },
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {"type": "text", "text": "หมายเลข:", "size": "sm", "color": "#999999", "flex": 2},
                        {"type": "text", "text": f"#{task_id}", "size": "sm", "flex": 5},
                    ],
                    "margin": "md",
                },
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {"type": "text", "text": "กำหนด:", "size": "sm", "color": "#999999", "flex": 2},
                        {"type": "text", "text": format_thai_datetime(deadline_str), "size": "sm", "flex": 5, "wrap": True},
                    ],
                    "margin": "md",
                },
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {"type": "text", "text": "สถานะ:", "size": "sm", "color": "#999999", "flex": 2},
                        {"type": "text", "text": f"{emoji} {urgency.upper()}", "size": "sm", "color": color, "flex": 5},
                    ],
                    "margin": "md",
                },
            ],
            "paddingAll": "15px",
        },
    }


def build_task_list_flex(tasks: list, title: str = "📋 งานวันนี้") -> dict:
    """Build Flex Message for task list."""
    if not tasks:
        return {
            "type": "bubble",
            "size": "kilo",
            "body": {
                "type": "box",
                "layout": "vertical",
                "contents": [
                    {
                        "type": "text",
                        "text": title,
                        "weight": "bold",
                        "size": "lg",
                        "margin": "md",
                    },
                    {
                        "type": "text",
                        "text": "🎉 ไม่มีงานค้าง สบายใจได้!",
                        "size": "md",
                        "color": "#888888",
                        "margin": "xl",
                        "wrap": True,
                    },
                ],
                "paddingAll": "20px",
            },
        }

    task_items = []
    for i, task in enumerate(tasks):
        urgency = get_urgency_for_task(task["deadline"])
        emoji = get_urgency_emoji(urgency)
        color = get_urgency_color(urgency)
        time_str = format_thai_date_short(task["deadline"])

        if i > 0:
            task_items.append({"type": "separator", "margin": "md"})

        task_items.append({
            "type": "box",
            "layout": "horizontal",
            "contents": [
                {
                    "type": "text",
                    "text": emoji,
                    "size": "md",
                    "flex": 1,
                    "gravity": "center",
                },
                {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {
                            "type": "text",
                            "text": f"#{task['id']} {task['task_name']}",
                            "size": "sm",
                            "weight": "bold",
                            "wrap": True,
                        },
                        {
                            "type": "text",
                            "text": f"⏰ {time_str}",
                            "size": "xs",
                            "color": color,
                            "margin": "sm",
                        },
                    ],
                    "flex": 8,
                    "margin": "md",
                },
            ],
            "margin": "lg",
        })

    return {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "horizontal",
            "contents": [
                {
                    "type": "text",
                    "text": title,
                    "weight": "bold",
                    "size": "lg",
                    "color": "#FFFFFF",
                    "flex": 6,
                },
                {
                    "type": "text",
                    "text": f"{len(tasks)} รายการ",
                    "size": "sm",
                    "color": "#FFFFFF",
                    "align": "end",
                    "flex": 4,
                    "gravity": "center",
                },
            ],
            "backgroundColor": "#4A90D9",
            "paddingAll": "15px",
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": task_items,
            "paddingAll": "15px",
        },
    }


def build_reminder_flex(
    task_name: str,
    task_id: int,
    deadline: str,
    level: str,
    level_info: dict,
    time_remaining_text: str,
) -> dict:
    """Build Flex Message for a reminder notification."""
    bg_colors = {
        "critical": "#FF0000",
        "urgent": "#FF8C00",
        "warning": "#F39C12",
        "normal": "#27AE60",
    }
    bg = bg_colors.get(level, "#4A90D9")

    return {
        "type": "bubble",
        "size": "mega",
        "header": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": f"🔔 แจ้งเตือนงาน",
                    "weight": "bold",
                    "size": "lg",
                    "color": "#FFFFFF",
                },
                {
                    "type": "text",
                    "text": level_info["label"],
                    "size": "sm",
                    "color": "#FFFFFF",
                    "margin": "sm",
                },
            ],
            "backgroundColor": bg,
            "paddingAll": "20px",
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": f"⏳ อีก {time_remaining_text}",
                    "size": "xl",
                    "weight": "bold",
                    "color": bg,
                    "margin": "md",
                },
                {
                    "type": "text",
                    "text": f"จะถึงเวลา {task_name}",
                    "size": "md",
                    "wrap": True,
                    "margin": "md",
                },
                {"type": "separator", "margin": "xl"},
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {"type": "text", "text": "หมายเลข:", "size": "sm", "color": "#999999", "flex": 3},
                        {"type": "text", "text": f"#{task_id}", "size": "sm", "flex": 5},
                    ],
                    "margin": "xl",
                },
                {
                    "type": "box",
                    "layout": "horizontal",
                    "contents": [
                        {"type": "text", "text": "กำหนด:", "size": "sm", "color": "#999999", "flex": 3},
                        {"type": "text", "text": format_thai_datetime(deadline), "size": "sm", "flex": 5, "wrap": True},
                    ],
                    "margin": "md",
                },
            ],
            "paddingAll": "20px",
        },
        "footer": {
            "type": "box",
            "layout": "horizontal",
            "contents": [
                {
                    "type": "button",
                    "action": {
                        "type": "message",
                        "label": "✅ เสร็จแล้ว",
                        "text": f"เสร็จ {task_id}",
                    },
                    "style": "primary",
                    "color": "#27AE60",
                    "height": "sm",
                    "flex": 1,
                },
                {
                    "type": "button",
                    "action": {
                        "type": "message",
                        "label": "📋 ดูงานทั้งหมด",
                        "text": "ทั้งหมด",
                    },
                    "style": "secondary",
                    "height": "sm",
                    "flex": 1,
                    "margin": "md",
                },
            ],
            "paddingAll": "15px",
        },
    }


def build_task_deleted_flex(task_id: int, task_name: str) -> dict:
    """Build Flex Message for task deleted confirmation."""
    return {
        "type": "bubble",
        "size": "kilo",
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "🗑️ ลบงานสำเร็จ",
                    "weight": "bold",
                    "size": "lg",
                    "color": "#E74C3C",
                },
                {
                    "type": "text",
                    "text": f"#{task_id} {task_name}",
                    "size": "sm",
                    "color": "#888888",
                    "margin": "md",
                    "decoration": "line-through",
                    "wrap": True,
                },
            ],
            "paddingAll": "20px",
        },
    }


def build_task_done_flex(task_id: int, task_name: str) -> dict:
    """Build Flex Message for task completed confirmation."""
    return {
        "type": "bubble",
        "size": "kilo",
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "🎉 ทำงานเสร็จแล้ว!",
                    "weight": "bold",
                    "size": "lg",
                    "color": "#27AE60",
                },
                {
                    "type": "text",
                    "text": f"#{task_id} {task_name}",
                    "size": "sm",
                    "color": "#888888",
                    "margin": "md",
                    "wrap": True,
                },
            ],
            "paddingAll": "20px",
        },
    }


def build_task_edited_flex(task_id: int, task_name: str, deadline_str: str = None) -> dict:
    """Build Flex Message for task edited confirmation."""
    contents = [
        {
            "type": "text",
            "text": "✏️ แก้ไขงานสำเร็จ",
            "weight": "bold",
            "size": "lg",
            "color": "#F39C12",
        },
        {
            "type": "box",
            "layout": "horizontal",
            "contents": [
                {"type": "text", "text": "หมายเลข:", "size": "sm", "color": "#999999", "flex": 3},
                {"type": "text", "text": f"#{task_id}", "size": "sm", "flex": 5},
            ],
            "margin": "lg",
        },
        {
            "type": "box",
            "layout": "horizontal",
            "contents": [
                {"type": "text", "text": "ชื่องาน:", "size": "sm", "color": "#999999", "flex": 3},
                {"type": "text", "text": task_name, "size": "sm", "flex": 5, "wrap": True},
            ],
            "margin": "md",
        },
    ]

    if deadline_str:
        contents.append({
            "type": "box",
            "layout": "horizontal",
            "contents": [
                {"type": "text", "text": "กำหนด:", "size": "sm", "color": "#999999", "flex": 3},
                {"type": "text", "text": format_thai_datetime(deadline_str), "size": "sm", "flex": 5, "wrap": True},
            ],
            "margin": "md",
        })

    return {
        "type": "bubble",
        "size": "kilo",
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": contents,
            "paddingAll": "20px",
        },
    }


def build_error_flex(message: str) -> dict:
    """Build Flex Message for error responses."""
    return {
        "type": "bubble",
        "size": "kilo",
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": "⚠️ ข้อผิดพลาด",
                    "weight": "bold",
                    "size": "lg",
                    "color": "#E74C3C",
                },
                {
                    "type": "text",
                    "text": message,
                    "size": "sm",
                    "color": "#666666",
                    "margin": "md",
                    "wrap": True,
                },
            ],
            "paddingAll": "20px",
        },
    }
