"""
Notification Scheduler Module
Periodically checks for tasks approaching their deadline and sends
multi-level LINE notifications to users.

Notification Levels:
  🔴 ด่วนมาก   - ภายใน 1 ชั่วโมง
  🟠 ด่วน      - ภายใน 3 ชั่วโมง
  🟡 ใกล้ถึงกำหนด - ภายใน 1 วัน
  🟢 ปกติ      - มากกว่า 1 วัน
"""
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler

import pytz
from linebot.v3.messaging import (
    ApiClient,
    MessagingApi,
    PushMessageRequest,
    FlexMessage,
    FlexContainer,
)

from config import (
    TIMEZONE, NOTIFICATION_LEVELS, REMINDER_INTERVALS_MINUTES,
    SCHEDULER_CHECK_INTERVAL, LINE_CHANNEL_ACCESS_TOKEN,
)
from database import get_tasks_needing_notification, update_notified_level, now_th
from message_formatter import build_reminder_flex

logger = logging.getLogger(__name__)
TZ = pytz.timezone(TIMEZONE)


def get_urgency_level(minutes_remaining: float) -> str:
    """Determine the urgency level based on minutes remaining."""
    if minutes_remaining <= NOTIFICATION_LEVELS["critical"]["threshold_minutes"]:
        return "critical"
    elif minutes_remaining <= NOTIFICATION_LEVELS["urgent"]["threshold_minutes"]:
        return "urgent"
    elif minutes_remaining <= NOTIFICATION_LEVELS["warning"]["threshold_minutes"]:
        return "warning"
    else:
        return "normal"


def format_time_remaining(minutes: float) -> str:
    """Format minutes remaining into a human-readable Thai string."""
    if minutes < 1:
        return "ไม่ถึง 1 นาที"
    elif minutes < 60:
        return f"{int(minutes)} นาที"
    elif minutes < 1440:
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        if mins > 0:
            return f"{hours} ชั่วโมง {mins} นาที"
        return f"{hours} ชั่วโมง"
    else:
        days = int(minutes // 1440)
        hours = int((minutes % 1440) // 60)
        if hours > 0:
            return f"{days} วัน {hours} ชั่วโมง"
        return f"{days} วัน"


def check_and_notify(configuration=None):
    """
    Main scheduler job: check all pending tasks and send reminders
    for those approaching their deadline.
    """
    try:
        tasks = get_tasks_needing_notification()
        now = now_th()

        for task in tasks:
            deadline = TZ.localize(
                datetime.strptime(task["deadline"], "%Y-%m-%d %H:%M:%S")
            )
            diff = deadline - now
            minutes_remaining = diff.total_seconds() / 60

            if minutes_remaining <= 0:
                continue

            # Check which reminder intervals apply
            notified = set(
                task.get("notified_levels", "").split(",")
            ) if task.get("notified_levels") else set()

            for interval in REMINDER_INTERVALS_MINUTES:
                interval_key = str(interval)

                # Should we send this notification?
                if (interval_key not in notified and
                        minutes_remaining <= interval):

                    level = get_urgency_level(minutes_remaining)
                    _send_reminder(
                        user_id=task["user_id"],
                        task=task,
                        level=level,
                        minutes_remaining=minutes_remaining,
                    )
                    update_notified_level(task["id"], interval_key)
                    break  # Only send one notification per check cycle

    except Exception as e:
        logger.error(f"Error in scheduler check_and_notify: {e}", exc_info=True)


def _send_reminder(user_id: str, task: dict, level: str, minutes_remaining: float):
    """Send a push notification to the user via LINE."""
    try:
        level_info = NOTIFICATION_LEVELS[level]
        time_remaining_text = format_time_remaining(minutes_remaining)

        flex_content = build_reminder_flex(
            task_name=task["task_name"],
            task_id=task["id"],
            deadline=task["deadline"],
            level=level,
            level_info=level_info,
            time_remaining_text=time_remaining_text,
        )

        from linebot.v3.messaging import Configuration
        config = Configuration(access_token=LINE_CHANNEL_ACCESS_TOKEN)

        with ApiClient(config) as api_client:
            messaging_api = MessagingApi(api_client)
            messaging_api.push_message(
                PushMessageRequest(
                    to=user_id,
                    messages=[
                        FlexMessage(
                            alt_text=f"{level_info['emoji']} แจ้งเตือน: อีก {time_remaining_text} จะถึงเวลา {task['task_name']}",
                            contents=FlexContainer.from_dict(flex_content),
                        )
                    ]
                )
            )

        logger.info(
            f"Sent {level} reminder to {user_id} for task '{task['task_name']}' "
            f"({time_remaining_text} remaining)"
        )

    except Exception as e:
        logger.error(f"Failed to send reminder: {e}", exc_info=True)


def start_scheduler():
    """Start the background scheduler."""
    scheduler = BackgroundScheduler(timezone=TZ)
    scheduler.add_job(
        check_and_notify,
        "interval",
        seconds=SCHEDULER_CHECK_INTERVAL,
        id="task_reminder_checker",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        f"Scheduler started. Checking every {SCHEDULER_CHECK_INTERVAL} seconds."
    )
    return scheduler
